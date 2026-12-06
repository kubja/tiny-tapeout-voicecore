# I²S Monitor

A GF180 digital interface prototype occupying one Tiny Tapeout tile. At a 16 MHz core clock it accepts a 16 kHz Philips I²S stream, gates serial data using a debounced input and publishes a 16-byte measurement packet over mode-0 SPI every 320 selected samples.

- [Pinout and bench test](docs/info.md)
- [Packet format](docs/protocol.md)
- [Fixed-point implementation](docs/implementation.md)
- [Regression commands](test/README.md)

Final layout verification is in progress. This repository includes the Apache-2.0 license from the Tiny Tapeout template and the MIT license from the original repository.
