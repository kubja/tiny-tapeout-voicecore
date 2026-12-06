#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
for block in "${@:-acoustic_dsp feature_spi acquisition}"; do
  for top in $block; do
    extra=""
    case "$top" in
      feature_spi) extra="-Pfeature_spi.BYTES=16";;
      acquisition) extra="-Pacquisition.DEBOUNCE=8 -Pacquisition.WARMUP=12";;
    esac
    make -B TOPLEVEL="$top" COCOTB_TEST_MODULES="unit_$top" \
      SIM_BUILD="sim_build/$top" COCOTB_RESULTS_FILE="sim_build/$top/results.xml" \
      VERILOG_SOURCES="$PWD/../src/$top.v $PWD/../src/capture_bank.v" COMPILE_ARGS="$extra -f sim_build/$top/cmds.f" \
      COCOTB_HDL_TIMEUNIT=1ns COCOTB_HDL_TIMEPRECISION=1ps
  done
done
