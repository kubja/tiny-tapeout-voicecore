#!/usr/bin/env bash
# Requires tt/precheck Python requirements, KLayout >=0.30.8, Magic and pmap.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
run=$(realpath "${1:-$root/runs/wokwi}")
top=tt_um_i2s_monitor
stage="$root/runs/precheck-input"
mkdir -p "$stage"
cp "$run/final/gds/$top.gds" "$run/final/lef/$top.lef" "$stage/"
cp "$run/final/pnl/$top.pnl.v" "$stage/$top.v"
cd "$root/tt/precheck"
python precheck.py --gds "$stage/$top.gds" --tech gf180mcuD
