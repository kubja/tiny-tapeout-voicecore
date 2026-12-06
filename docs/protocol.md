# Monitor packet format 4

Read 16 bytes, MSB first within a byte, little-endian within each unsigned 16-bit field.

| Byte | Field | Units or interpretation |
|---:|---|---|
| 0 | frame_id | Completed windows since reset, modulo 65536. Drops advance it. |
| 2 | status | Bits 15–12 equal 4. Bit 3 marks the first complete window after a session or acquisition restart. Bit 1 marks acquisition error since the previous publication. Bit 0 marks a dropped publication. Other bits are zero. |
| 4 | sample_count | 320 selected-channel samples |
| 6 | peak_raw | Maximum unsigned magnitude of raw PCM16, including 32768 |
| 8 | clipping_count | Samples whose raw magnitude is at least 32512 |
| 10 | zero_crossings | Sign changes of nonzero DC-blocked quantized samples |
| 12 | B1 | Low-band absolute-magnitude sum, scaled as below |
| 14 | B2 | High-band absolute-magnitude sum, same units |

Multiply a band field by 4096 / 320 to obtain approximate mean absolute band amplitude in PCM16 counts. The final right shift discards less than 12.8 mean-amplitude PCM counts per band. Input quantization adds a separate, amplitude-dependent error. These fields are L1 magnitudes. The energy/RMS formula for full and compact profiles does not apply. Raw audio is available separately on GATED_SD.

Use SPI mode 0 at up to 1 MHz. Observe FRAME_READY, assert CS low for at least 1 µs before the first rising clock, clock 16 bytes, finish the falling edge, then deassert CS. Allow at least 1 µs CS high before the next read. The host controller may send zeros on MOSI. MISO is driven low outside a transaction. Hold CS asserted during a host stall. While waiting, continue sampling I²S independently.

```python
# MicroPython-style example. Configure Pin and SPI objects for the chosen host controller board.
from time import sleep_us
if ready.value():
    cs.value(0)
    sleep_us(1)
    data = spi.read(16, 0)
    cs.value(1)
    sleep_us(1)
    # On the reference host: frame = decode(data)
```

A short read leaves the snapshot ready and the next transaction restarts at byte zero. Extra clocks return zeros. An empty read cannot acquire a packet published during the transaction. Release preserves a completed packet. Reset/deselection clears the pending snapshot, fault and ID. MOSI has no internal connection.

A new completion with an occupied snapshot drops the new packet. The first later publication carries the gap bit. If a complete read's synchronized CS deassertion coincides with completion, consumption happens first and the new packet replaces the old one. FAULT stays high until reset/deselection. An ordinary enable release discards its partial window without advancing the ID or raising FAULT. The next complete window carries the session-start bit.
