## How it works

Hold the active-high enable button for 5 ms. The ASIC asserts the wake request and optional source power enable even if BCLK is stopped. It opens the serial data gate on a detected WS transition. The LED indicates permission. Releasing the enable input, resetting or deselecting the tile closes the external gate asynchronously. Re-pressing requires another continuous debounce and a new I²S boundary.

The host controller drives Philips I²S at 16 kHz with two 32-bit slots, left MSB first. A strap selects one slot for analysis. Both slots pass through unchanged during stable permission. The DSP captures the upper 16 of 24 PCM bits and publishes one packet per 320 selected samples. A packet completed before release remains readable until consumed. Reset and deselection revoke it.

| Bits | Dedicated inputs | Dedicated outputs |
|---|---|---|
| 0 | I²S BCLK | Gated SD to host controller |
| 1 | I²S WS | SPI MISO, dedicated push-pull |
| 2 | Source SD | Frame ready, level |
| 3 | Physical enable, external pull-down | Source load-switch enable |
| 4 | SPI SCLK | Gate-open indicator |
| 5 | SPI CS, active low | Debounced enable wake level |
| 6 | SPI MOSI, ignored | Sticky acquisition or overrun fault |
| 7 | Channel strap, left 0 / right 1 | Zero |

All bidirectional pins have output data and enables tied low. The harness supplies the 16 MHz core clock, active-low reset and tile selection. Assert reset during power-up before selecting the tile. Keep the channel strap stable throughout a press.

## How to test

1. Select the tile and apply reset. Start with a digital pattern generator in place of the source. Pull SD high with enable released and confirm the host controller audio input and LED remain low.
2. Hold enable with BCLK stopped. Confirm the wake output rises after 5 ms and the LED stays off. Start BCLK and WS and observe the first valid boundary. Ignore the transition slot at the host controller.
3. Send known 24-bit patterns and synthetic tones. Capture both SD paths at the host controller sampling edge. Test release mid-word, a quick re-press, stopped core clock, reset and deselection with a scope. Measure release latency, external pull-down behavior and timing margin across the actual harness.
4. Read 16 bytes when frame ready rises, then compare every field with the integer model. Try silence, alternating full scale and 7.9 kHz. An interrupted read should restart at byte zero. Delaying the host beyond the next frame should preserve the older packet and set FAULT.
5. Connect the source only after verifying voltage, clock phase, slot strap and pin directions. Compare packets with measurements derived from host controller-captured authorized PCM. Measure combined power and audio onset on hardware.


Use a pull-down on the external enable input. Verify pad voltage, propagation delay and clock/data setup and hold on the actual board.
