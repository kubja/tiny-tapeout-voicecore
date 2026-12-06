# Monitor tests

Install Icarus Verilog 12 or later, then install the Python dependencies with `python -m pip install -r test/requirements.txt`. The workshop checkout also provides `source .local/env.sh`. The testbench uses 1 ps precision. Input generators seed their own PRNGs.

| Workload | Command from root |
|---|---|
| Fast DSP, SPI and acquisition units | `test/run_unit.sh` |
| One block | `test/run_unit.sh acquisition` |
| All pin-level tests using production debounce | `(cd test && make -B)` |
| One directed pin-level case | `(cd test && COCOTB_TEST_FILTER=gate_invariants make -B)` |
| Trace a short failing case | `(cd test && COCOTB_TEST_FILTER=gate_invariants make -B COCOTB_PLUSARGS=+trace)` |
| Functional netlist | Copy final powered netlist as described in the project README and run `(cd test && make -B GATES=yes COCOTB_TEST_FILTER=interrupted_frame)` |
| Nominal SDF characterization | `test/run_sdf.sh` |
| Bounded gate check | In `test/formal`, run `sby -f -d ../../.local/formal gate_invariants.sby` |
| Response characterization | `python model/analyze_response.py` |

The DSP unit bench compares every field with the integer model, including explicit impulses on either side of the frame boundary. The receiver unit monitors rising sample strobes and compares their sequence, varies phase/duty/jitter, injects malformed slots and tests the watchdog. Its short debounce and nonzero warm-up are unit-only parameter overrides. Production tests drive only package pins. The SPI unit pulses frame completions directly to exercise overflow, exact consume/publish arbitration and ID rollover. Run the longer host-lag and aborted-window cases with the top-level suite. Optional FST output is disabled by default.
