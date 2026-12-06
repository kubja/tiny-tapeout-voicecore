# Verification

The GF180MCU-D layout uses one 346.64 × 160.72 µm digital tile at a 62.5 ns core period. The final standard-cell area is 48,683 µm² and utilization is 93.68%. The reported routed wire length is 68,050 µm. Nine extracted RC and standard-cell corner combinations passed setup and hold. The worst setup slack is +21.976 ns and worst hold slack is +0.0348 ns. Slew, capacitance and fanout have zero violations. Detailed routing, antenna checks, Magic DRC and Netgen LVS reported zero errors. [Full metrics](../physical/metrics.json) and [signoff summary](../reports/signoff.txt).

| Corner | Setup slack (ns) | Hold slack (ns) |
|---|---:|---:|
| max_ff_n40C_3v60 | 34.05403 | 0.04256 |
| max_ss_125C_3v00 | 21.97556 | 0.89219 |
| max_tt_025C_3v30 | 31.87678 | 0.30081 |
| min_ff_n40C_3v60 | 34.30463 | 0.03484 |
| min_ss_125C_3v00 | 23.71164 | 0.86688 |
| min_tt_025C_3v30 | 32.28944 | 0.28725 |
| nom_ff_n40C_3v60 | 34.18988 | 0.03859 |
| nom_ss_125C_3v00 | 22.91040 | 0.87889 |
| nom_tt_025C_3v30 | 32.09999 | 0.29385 |

## Method

LibreLane 3.0.14, Yosys 0.62, OpenROAD dcf36133 and the GF180 7-track 3.3 V library were used. The build PDK revision is recorded in [pdk.json](../physical/pdk.json). Post-route changes include a buffer on a short hold path and driver-strength changes. The functional connectivity check matched 1,254 non-buffer instances and all 24 top-level output bits after transparent buffers were normalized.

The release GDS was compared record by record with the verified layout after a reversible cell-name substitution. All coordinates, layers, geometry, cell references and pin connectivity are preserved under that mapping. The LEF and powered netlist passed the same reversible text check.

## Functional coverage

Six RTL pin-level tests and five unit tests passed. The DSP unit covered 83 complete windows across 40 deterministic sequences, including 7.5 kHz, 7.9 kHz and alternating samples at Nyquist. Receiver tests varied clock phase, duty, jitter and selected channel. SPI checks covered short reads, retry, extra clocks, stable snapshots, dropped publications, rollover and concurrent consume/publish. The acquisition block also passed bounded model checking to 96 steps with shortened unit-test delays. [Regression commands](../test/README.md) and [filter measurements](../reports/response.csv).

The external board, pad delays, metastability and electrical behavior on fabricated silicon still require measurement.

The exact public GDS passed all 13 independent Tiny Tapeout prechecks, including KLayout GF180 DRC. A gate-level test on the packaged powered netlist exercised serial input, an interrupted acquisition interval, a fresh interval and complete SPI readout. The modeled outputs matched the reference packet. [Precheck](../reports/precheck.md).

Icarus reports unsupported or unmatched SDF paths for some GF180 cell models. Functional gate simulation and multi-corner extracted STA provide separate evidence. Full timing-annotation coverage and silicon measurements remain unverified.
