#!/usr/bin/env bash
# The simulator log must be reviewed for unannotated arcs and unsupported checks.
set -eu
cd "$(dirname "$0")"
run=$(realpath "${1:-../runs/wokwi}")
top=tt_um_i2s_monitor
lib="$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/verilog"
sdf="$run/final/sdf/nom_tt_025C_3v30/${top}__nom_tt_025C_3v30.sdf"
export COCOTB_TEST_FILTER=interrupted_frame
make -B GATES=yes SIM_BUILD=sim_build/sdf COCOTB_RESULTS_FILE=sim_build/sdf/results.xml \
    COMPILE_ARGS="-gspecify -DGL_TEST -DUSE_POWER_PINS -DANNOTATE_SDF -f sim_build/sdf/cmds.f" \
    VERILOG_SOURCES="$lib/primitives.v $lib/gf180mcu_fd_sc_mcu7t5v0.v $run/final/pnl/$top.pnl.v $PWD/tb.v" \
    COCOTB_PLUSARGS="+sdf=$sdf"
