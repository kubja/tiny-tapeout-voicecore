# Generate repair candidates with headroom. Final signoff uses the original SDC.
set t tt_um_i2s_monitor
set final $::env(FINAL_DIR)
read_liberty $::env(PDK_ROOT)/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__ss_125C_3v00.lib
read_verilog $final/nl/$t.nl.v
link_design $t
read_sdc $final/sdc/$t.sdc
read_spef [lindex [glob $final/spef/max/*.spef] 0]
set_max_transition 2.4 [current_design]
report_check_types -max_slew -violators -digits 6
exit
