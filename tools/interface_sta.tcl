# Run with OpenSTA, env FINAL_DIR and PDK_ROOT set. Report max-RC slow corner.
set t tt_um_i2s_monitor
set final $::env(FINAL_DIR)
read_liberty $::env(PDK_ROOT)/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__ss_125C_3v00.lib
read_verilog $final/nl/$t.nl.v
link_design $t
read_sdc $final/sdc/$t.sdc
read_spef [lindex [glob $final/spef/max/*.spef] 0]
foreach {source destination} {{ui_in[2]} {uo_out[0]} {ui_in[3]} {uo_out[0]} {ui_in[3]} {uo_out[4]} ena {uo_out[0]} rst_n {uo_out[0]}} {
    puts "PAD PATH $source to $destination"
    report_checks -from [get_ports $source] -to [get_ports $destination] -path_delay max -digits 3
}
check_setup -verbose
exit
