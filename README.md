# I²S Monitor

A GF180 digital interface prototype occupying one Tiny Tapeout tile. At a 16 MHz core clock it accepts a 16 kHz Philips I²S stream, gates serial data using a debounced input and publishes a 16-byte measurement packet over mode-0 SPI every 320 selected samples.

- [Pinout and bench test](docs/info.md)
- [Packet format](docs/protocol.md)
- [Fixed-point implementation](docs/implementation.md)
- [Regression commands](test/README.md)

The routed macro occupies one GF180 tile. [Physical verification](docs/verification.md) records the timing corners and test coverage. [Open the interactive layout locally](reports/layout-3d/monitor.html) or [view the layout image](reports/layout-3d/monitor.png). This repository includes the Apache-2.0 license from the Tiny Tapeout template and the MIT license from the original repository.


## Reproducing the checks

Run `python3 tools/check_layout.py physical/metrics.json` and `sha256sum -c physical/SHA256SUMS` from the root. To inspect the routed macro, open `physical/tt_um_i2s_monitor.gds` in KLayout with the GF180MCU-D layer properties. To simulate the packaged netlist, set `PDK_ROOT` to the installation containing `gf180mcuD`, copy `physical/tt_um_i2s_monitor.pnl.v` to `test/gate_level_netlist.v`, and run `(cd test && make -B GATES=yes)`.

The GDS workflow checks the input and layout hashes, packages the checked-in GDS, LEF and powered netlist with the Tiny Tapeout custom-GDS action, then runs independent precheck and gate-level jobs. For a fresh implementation from RTL, use `tools/harden_monitor.sh` in a clean GF180 checkout with tt-support-tools and LibreLane available. A fresh place-and-route run can produce a different physical layout and must pass its own checks.
