#!/usr/bin/env bash
# Run from a fresh checkout with tt-support-tools, LibreLane and the GF180 PDK.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${PDK_ROOT:?Set PDK_ROOT to the GF180 PDK installation}"
build=runs/monitor
mkdir "$build"  # Keep prior results intact.
./tt/tt_tool.py --pdk gf180mcuD --create-user-config
# Preserve an existing reference flow rather than implicitly deleting it.
if [[ -e runs/wokwi ]]; then
    echo "The template hardener replaces runs/wokwi. Use a fresh checkout." >&2
    exit 1
fi
./tt/tt_tool.py --pdk gf180mcuD --harden
python tools/close_layout.py runs/wokwi "$build/eco1"
export MONITOR_LOCAL_PLACE=1
python tools/close_layout.py "$build/eco1/physical" "$build/local1"
# An exploratory pass may report negative hold. Continue only from a completed
# extraction with the original design-rule, LVS and routing checks intact.
repair() {
    local source=$1 destination=$2
    shift 2
    if ! python tools/close_layout.py "$@" "$source" "$destination"; then
        python - "$destination/physical/final/metrics.json" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
if m['timing__hold__ws'] >= 0 or any(m[k] for k in (
        'route__drc_errors', 'magic__drc_error__count', 'design__lvs_error__count',
        'route__antenna_violation__count')):
    sys.exit('Repair stopped before a usable routed candidate')
PY
    fi
}
repair "$build/local1/physical" "$build/local2"
run="$build/local2/physical"
for pass in $(seq 1 20); do
    if python tools/check_layout.py "$run"; then break; fi
    repair "$run" "$build/pass$pass" --targeted
    run="$build/pass$pass/physical"
done
python tools/check_layout.py "$run"
python tools/compare_netlists.py runs/wokwi/final/nl/*.nl.v "$run"/final/nl/*.nl.v
echo "Signed-off physical views in $run/final"
