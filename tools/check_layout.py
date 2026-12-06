"""Exit unsuccessfully when a routed candidate misses a local delivery criterion."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("run", type=Path, help="Completed flow directory or its metrics.json file")
args = parser.parse_args()
metrics_file = args.run if args.run.is_file() else args.run / "final/metrics.json"
metrics = json.loads(metrics_file.read_text())
checks = {
    "timing__setup__ws": lambda value: value >= 0,
    "timing__hold__ws": lambda value: value >= 0,
}
for name in (
    "design__lint_error__count", "design__lint_warning__count",
    "design__max_slew_violation__count", "design__max_fanout_violation__count",
    "design__max_cap_violation__count", "route__drc_errors",
    "route__antenna_violation__count", "magic__drc_error__count",
    "design__lvs_error__count", "synthesis__check_error__count",
    "design__critical_disconnected_pin__count", "magic__illegal_overlap__count",
    "timing__unannotated_net_filtered__count", "design__power_grid_violation__count",
):
    checks[name] = lambda value: value == 0
failed = []
for name, accepts in checks.items():
    value = metrics.get(name)
    print(f"{name} = {value}")
    if value is None or not accepts(value):
        failed.append(name)
if failed:
    raise SystemExit("Unmet criteria: " + ", ".join(failed))
