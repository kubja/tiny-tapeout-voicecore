# Implementation and operating envelope

## Acquisition

All input processing is referenced to the 16 MHz core clock. BCLK, WS and serial data have independent two-register synchronizers. A third sampled BCLK state detects its rising edge. This receiver depends on the source holding each bit across that edge, including the relative uncertainty of the independent synchronizers. It cannot sample an arbitrary multibit asynchronous bus coherently. The host controller should generate 50% duty BCLK and change WS on the falling edge. The source may change SD up to 75 ns after that edge.

At 1.024 MHz the half-period is 488.28 ns. At 40% minimum low time it is 390.63 ns. Subtracting 75 ns leaves 315.63 ns before the rising edge for the ASIC pass-through, board and harness, host controller setup, clock skew and margin. The other half-cycle supplies the hold budget. The DSP sampler has 15.625 core cycles per bit. A late synchronized edge can be a whole core period later than a separately synchronized data transition. Leave at least two core periods of stable data on each side of the rising edge at the ASIC pins. The serial bypass has no DSP or core-clock latency. Its propagation is finite and requires board measurement.

The debouncer asynchronously clears its two recovery flops on raw release, reset or deselection. Recovery shifts a one through both flops. A fresh 80,000 clocks then asserts IRQ and power enable, independently of BCLK. The production warm-up parameter is zero. Seeing a WS change between two sampled BCLK rising edges arms forwarding after the old slot's last sampled bit. The following rising edge captures the new MSB. Exactly 32 bit periods later another transition validates the slot. Capture uses the first 16 bits and ignores the low payload byte and padding. Both slots pass through at the serial data gate. Opening and release may truncate a word.

The watchdog waits 64 core clocks (4 µs) without a recognized BCLK rising edge. It abandons lock and closes the gate. Subsequent clocks must present a new transition. A late or early WS transition discards partial acquisition and resets filter history. A malformed slot can still be audible as authorized data on the bypass. A DSP busy collision also aborts the window. Output qualification is asynchronous even when the core clock stops. A stopped clock with enable continuously held pauses DSP and watchdog operation. The external gate continues to reflect the previously granted permission until a physical release, reset or deselection.

At the slow 125 °C/3.0 V library corner, the reset pin low pulse requirement on the resettable DFF is up to 1.017 ns. This is a cell-pin value. Board input conditioning, pad delay, wiring, fanout and supply conditions determine the minimum detectable pulse at the button. Use a defined, monotonic input with an external pull-down. Short-release regression uses a 20 ns digital pulse with a stopped clock. Silicon glitch tolerance, synchronizer MTBF and board propagation remain unmeasured.

## Fixed-point format 4

For accepted PCM16 sample **r**, compute **x = min(127, floor((r + 128) / 256))**. Store the DC estimate **D** in a signed 16-bit register with eight fractional bits in units of x. In this order:

```text
h = x - floor(D / 256)
D = D + h
low = h + previous_h
high = h - previous_h
previous_h = h
sum_low += abs(low)
sum_high += abs(high)
```

The DC update moves monotonically toward the current input bin. Starting from zero, D stays between −32768 and 32767. The signed 9-bit h is between −255 and +255, and each signed 10-bit branch lies between −510 and +510. Each unsigned 18-bit sum is bounded by 320 × 510 = 163200. The two sums rotate through one 18-bit adder. Frame publication discards the low five bits of each sum. Equivalently, the two-tap filters average and difference adjacent DC-blocked samples with a factor of one half, and each transmitted count represents 4096 PCM16 sample-magnitude units. Peak and near-clipping use the full raw 16-bit sample before input quantization. Zero-crossing history skips zeros and continues across windows within a press.

Working state advances at most once per accepted sample. Frame 0 includes accepted samples 0–319. The final sample updates both sums before publication. Old sums, peak and counts are logically cleared by selecting zero on the first sample of a new window. DC, previous sample and previous nonzero sign continue across consecutive windows. Reset, release, watchdog or framing error abandons that history. No sample RAM is present.

For z on the unit circle, the independent floating model uses the DC transfer (1−z⁻¹)/(1−255z⁻¹/256), followed by (1+z⁻¹)/2 and (1−z⁻¹)/2. The FIR magnitudes cross at 4 kHz and overlap throughout the spectrum. The low branch has a Nyquist null. Mean absolute response to a short coherent tone depends on phase, including at 4 kHz. The analytical sinusoidal gain and the finite-window L1 ratio are therefore reported separately. At Nyquist the stimulus is an alternating sequence.

The analysis sweeps eight amplitudes and two phases, drops the first 1920 samples (7.5 DC time constants) and compares four subsequent windows per point. The CSV contains analytical gain, floating finite-window gain, integer gain, absolute errors in PCM counts and input RMS. The deployed ASIC has no total-energy or RMS field. Sub-256-count variations within the same quantization bin are invisible to the bands. The zero bin spans −128 through +127 PCM counts. A signal centered at any other quantizer threshold can still toggle between adjacent bins at small amplitude. Low-level descriptors therefore have a pronounced quantization floor; raw PCM and raw peak preserve finer amplitude information. [CSV](../reports/response.csv) · [Response plot](../reports/response.png)


Centering the input quantizer changed the worst measured error for a one-count stimulus from 255 PCM counts to 1 count. At amplitude 24,000 the worst band error over the phase/frequency sweep fell from 195.38 to 77.36 PCM counts. At 7.9 kHz and 0.71 radians the final low/high magnitude ratios were 0.01927 and 0.99952. The reference report normalizes against the absolute amplitude of the sampled input. Values at exact coherent frequencies can differ from infinite-sinusoid gain.

## Physical register enables

The serial receiver, debounce and external permission gate use the core clock directly. Two wide data banks share characterized GF180 integrated clock-gating cells. Each uses a low-level latch on enable and the primary clock as its sole clock source. The test-enable pin is tied low. One bank rotates the two magnitude sums. The second tracks candidate packet data while vacant and freezes on publication. A completed read permits replacement on the same edge. READY controls visibility. Reset can invalidate the bank without erasing its flip-flops. Clock tree synthesis traces both gated branches, and STA must check the gating enables and downstream flip-flops. External BCLK, WS and SPI clocks never drive register clocks.

## Physical configuration decisions

The core clock constraint is 62.5 ns throughout. The implementation resizer sees slow/max-RC and fast/min-RC corners. The signoff flow extracts three RC corners and analyzes three cell corners for each. CTS clusters up to 24 sinks within 120 µm, uses drive-4 branch buffers and a drive-8 root. Post-global-route timing and design repair are enabled. Excluding the general-purpose delay-cell family from automatic cell selection, while preserving characterized clock buffers and resizer hold margins, limited placement pressure. A stricter experimental placement constraint stalled during post-global-route repair and was abandoned. Final driver-repair experiments use the original signoff limits and re-extract the routed wires after every sizing pass.
