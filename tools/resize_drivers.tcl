# Apply an extracted STA repair list to the pre-detailed-route database.
# Output pins and input pins in the same report can describe the same net.
read_liberty $::env(PDK_ROOT)/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__tt_025C_3v30.lib
read_db $::env(INPUT_ODB)
set db [ord::get_db]
set block [ord::get_db_block]
set actions [open $::env(REPAIR_LIST)]
set fanout {}
set slew {}
while {[gets $actions line]>=0} {
    lassign $line category path ratio
    set split_at [string last / $path]
    if {$split_at < 0} {continue}
    set inst [$block findInst [string range $path 0 [expr {$split_at-1}]]]
    if {$inst eq "NULL"} {error "Missing instance in input ODB: $path"}
    set term [$inst findITerm [string range $path [expr {$split_at+1}] end]]
    set net [$term getNet]
    if {$category eq "hold"} {
        if {[$term getIoType] ne "INPUT" || [$term getMTerm] eq "NULL"} {error "Invalid hold endpoint: $path"}
        set master [$db findMaster gf180mcu_fd_sc_mcu7t5v0__buf_1]
        set name hold_delay_[string map {/ _} $path]
        while {[$block findInst $name] ne "NULL"} {append name _}
        set delay [odb::dbInst_create $block $master $name]
        set branch [odb::dbNet_create $block ${name}_net]
        $term disconnect
        $term connect $branch
        [$delay findITerm I] connect $net
        [$delay findITerm Z] connect $branch
        lassign [$inst getLocation] x y
        $delay setOrient [$inst getOrient]
        $delay setLocation $x $y
        $delay setPlacementStatus PLACED
        puts "Buffered hold endpoint $path"
        continue
    }
    foreach pin [$net getITerms] {
        if {[$pin getIoType] eq "OUTPUT"} {
            set driver [[$pin getInst] getName]
            if {$category eq "fanout"} {
                dict set fanout $driver [$net getName]
            } elseif {![dict exists $slew $driver] || $ratio>[dict get $slew $driver]} {
                dict set slew $driver $ratio
            }
        }
    }
}
close $actions
# Duplicate a clock buffer in parallel to keep the original tree depth. Sort
# sinks for deterministic placement. Both buffers see the same input signal.
dict for {name net_name} $fanout {
    set source [$block findInst $name]
    set master [$source getMaster]
    if {![string match "*__clkbuf_*" [$master getName]] && ![string match "*__buf_*" [$master getName]]} {
        error "Automatic fanout repair requires a buffer: $name"
    }
    set net [$block findNet $net_name]
    set loads {}
    foreach term [$net getITerms] {
        if {[$term getIoType] eq "INPUT"} {lappend loads [list [[$term getInst] getName] $term]}
    }
    set loads [lsort -index 0 $loads]
    set clone [odb::dbInst_create $block $master eco_copy_$name]
    set branch [odb::dbNet_create $block eco_net_$name]
    $branch setSigType [$net getSigType]
    [$clone findITerm I] connect [[$source findITerm I] getNet]
    [$clone findITerm Z] connect $branch
    lassign [$source getLocation] x y
    $clone setLocation $x $y
    $clone setPlacementStatus PLACED
    foreach pair [lrange $loads [expr {[llength $loads]/2}] end] {
        set term [lindex $pair 1]
        $term disconnect
        $term connect $branch
    }
    puts "Duplicated $name for [llength $loads] loads"
}
dict for {name ratio} $slew {
    set inst [$block findInst $name]
    set master [$inst getMaster]
    set original [$master getName]
    if {![regexp {^(.*)_([0-9]+)$} $original -> family strength]} {error "Unknown cell: $original"}
    set replacement NULL
    for {set i [expr {$strength+1}]} {$i<=20} {incr i} {
        set option [$db findMaster ${family}_$i]
        if {$option ne "NULL"} {
            set replacement $option
            if {$i >= $strength * $ratio * 1.35} {break}
        }
    }
    if {$replacement eq "NULL"} {
        # Isolate a fully sized gate from the routed load with a short input
        # stub. Existing top-level ports remain on the original net.
        set outputs {}
        foreach pin [$inst getITerms] {
            if {[$pin getIoType] eq "OUTPUT"} {lappend outputs $pin}
        }
        if {[llength $outputs] != 1} {error "Ambiguous output on $name"}
        set net [[lindex $outputs 0] getNet]
        set sinks {}
        foreach pin [$net getITerms] {
            if {[$pin getIoType] eq "INPUT"} {lappend sinks $pin}
        }
        if {![llength $sinks]} {error "No movable load on $name"}
        set tag slew_buffer_$name
        while {[$block findInst $tag] ne "NULL"} {append tag _}
        set buf [odb::dbInst_create $block [$db findMaster gf180mcu_fd_sc_mcu7t5v0__buf_4] $tag]
        set branch [odb::dbNet_create $block ${tag}_net]
        [$buf findITerm I] connect $net
        [$buf findITerm Z] connect $branch
        foreach pin $sinks {
            $pin disconnect
            $pin connect $branch
        }
        lassign [$inst getLocation] x y
        $buf setOrient [$inst getOrient]
        $buf setLocation $x $y
        $buf setPlacementStatus PLACED
        puts "Buffered maximum-drive output $name"
        continue
    }
    if {![$inst swapMaster $replacement]} {error "Cell swap failed: $name"}
    puts "Resized $name: $original -> [$replacement getName]"
}
global_connect
if {[info exists ::env(MONITOR_LOCAL_PLACE)] && $::env(MONITOR_LOCAL_PLACE) eq "1"} {
    set input "$::env(OUTPUT_ODB).cells"
    set output "$::env(OUTPUT_ODB).locations"
    set f [open $input w]
    foreach inst [$block getInsts] {
        lassign [$inst getLocation] x y
        puts $f "[$inst getName] $x $y [[$inst getMaster] getWidth] [$inst getOrient] [$inst isFixed]"
    }
    close $f
    exec python3 tools/legalize_rows.py $input $output
    set f [open $output r]
    while {[gets $f line]>=0} {
        lassign $line name x y orient
        set inst [$block findInst $name]
        $inst setOrient $orient
        $inst setLocation $x $y
    }
    close $f
} else {
    detailed_placement -max_displacement {500 100}
}
check_placement -verbose
write_db $::env(OUTPUT_ODB)
exit
