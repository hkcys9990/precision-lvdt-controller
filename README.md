# Precision LVDT Signal Conditioning System

Independent mixed-signal electronics project for linear displacement measurement and real-time control. The design combines a programmable sinusoidal excitation driver, a precision analogue receiver, differential ADC acquisition and digital synchronous demodulation on an STM32G474 microcontroller.

**Development status:** Schematic, initial PCB layout and circuit simulations are available. A preliminary noise budget and Python DSP behavioural simulation have been developed. Embedded firmware is in development; custom PCB bring-up and hardware characterisation are pending.

**Performance objective:** ≥12-bit noise-limited electrical resolution with a 1 kHz measurement bandwidth. The preliminary receiver model predicts approximately 12.9 noise-equivalent bits under the stated assumptions; full-system performance has not yet been verified.

**Project files**

- **Hardware:** [Full schematic (PDF)](Documents/LVDT.pdf) · [Altium project](Hardware/LVDT.PrjPCB) · [Hardware source files](Hardware/)
- **PCB layout:** [Layer 1](Documents/Layout_L1.png) · [Layer 2](Documents/Layout_L2.png) · [Layer 3](Documents/Layout_L3.png) · [Layer 4](Documents/Layout_L4.png) · [3D view 1](Documents/PCB_3D1.png) · [3D view 2](Documents/PCB_3D2.png)
- **Simulation:** [Excitation LTspice](Simulation/LVDT_excitation/) · [Receiver LTspice](Simulation/LVDT_receiver/) · [Python DSP simulation](Simulation/Digital_Demodulation/)

## 1. Design objectives

- Generate a low-distortion 10 kHz excitation for an LVDT primary winding.
- Preserve amplitude and phase information across the analogue receiver.
- Recover signed displacement using synchronous I/Q demodulation.
- Achieve ≥12-bit noise-limited electrical resolution at a target measurement bandwidth of 1 kHz, while minimising latency.
- Support industrial control interfaces and future calibration.

## 2. Target specifications

| Parameter | Design target |
|---|---|
| Excitation frequency | 10 kHz |
| Excitation output | 20 Vpp into a nominal 200 Ω load |
| DAC | 12-bit, 1 MS/s, 100 samples per carrier cycle |
| ADC | 12-bit differential, 250 kS/s per ADC |
| ADC oversampling | 8×; nominal 2 MS/s raw conversions per ADC |
| ADC/DAC reference | 3.0 V |
| ADC input common-mode | 1.5 V |
| Position update rate | 10 kS/s at 10 kHz carrier |
| Measurement bandwidth (−3 dB) | ≥1 kHz at nominal carrier |
| Noise-limited electrical resolution | ≥12 bits |
| Equivalent full-scale sine SNR | ≥74 dB |
| RMS measurement noise | ≤70.48 ppm of electrical full-scale span |
| Electrical reference input for noise budget | ±2 V signed carrier peak amplitude; sensor-dependent gain |
| PCB | Four-layer mixed-signal design |
| Interfaces | CAN FD, RS485/RS422, SPI, USB, ABZ |

These are design targets, not measured specifications. The controller is intended to support different LVDT sensitivities; mechanical stroke and absolute position accuracy are sensor-dependent.

### Electrical full scale and noise requirement

For the reference analysis case, the secondary signed carrier amplitude spans −2 V to +2 V. With INA821 gain of 1 and FDA gain of 0.249, the equivalent ADC-referred measurement span is:

$$
FS_m=4\times0.249=0.996\ \mathrm{V}
$$

Using the RMS quantisation noise of an ideal 12-bit converter as the resolution criterion:

$$
\sigma_{max}=\frac{FS_m}{2^{12}\sqrt{12}}=70.2\ \mu\mathrm{V}_{RMS}
$$

This corresponds to 70.48 ppm of the electrical span, or an equivalent full-scale sine SNR of 74.0 dB. The budget uses the RMS noise of the delivered demodulated output with the selected digital filter enabled. Bandwidth is verified separately; the −3 dB bandwidth is not the noise integration bandwidth.

The ±2 V input is a reference case, not a fixed sensor specification or maximum allowable input. Noise-limited resolution is distinct from absolute accuracy, noise-free resolution and SINAD-based ENOB.

## 3. System architecture

```text
STM32G474 DAC → Reconstruction LPF → Class AB driver → LVDT
                                                        │
                                                        ▼
STM32G474 ADC ← Differential ADC driver ← LPF ← INA821 receiver
      │
      ▼
Synchronous I/Q demodulation → Calibration → Position estimate
      │
      ▼
Digital filtering → Industrial interfaces / control system
```

The architecture separates the bipolar excitation driver, analogue signal conditioning and low-voltage differential ADC acquisition. Timer-triggered conversion and DMA are intended to provide deterministic sampling.

For a simplified LVDT operating within its linear range, the differential secondary signal is modelled as:

$$
v_s(t)=KA_p x(t)\cos(2\pi f_c t+\phi)
$$

Here $A_p$ is the primary excitation amplitude, $K$ is sensor sensitivity, $x(t)$ is displacement and $\phi$ is the relative phase. A reversal in displacement reverses the ideal differential carrier polarity. Actual sensitivity, null residual and linearity require calibration.

## 4. Excitation driver

[Altium schematic](Hardware/Excitation.SchDoc) · [LTspice schematic (.asc)](Simulation/LVDT_excitation/LVDT_ClassAB.asc) · [Simulation files](Simulation/LVDT_excitation/)

### DAC reconstruction

- Programmable 10 kHz sinusoidal waveform; target DAC update rate of 1 MS/s.
- Unity-gain, second-order Sallen–Key reconstruction filter using OPA2192.
- R1 = R2 = 10 kΩ; feedback capacitor = 470 pF; shunt capacitor = 220 pF.
- Ideal natural frequency: 49.5 kHz; Q: 0.731; −3 dB cutoff: approximately 51.1 kHz.
- Near-Butterworth response balances carrier flatness and spectral image rejection.
- At 1 MS/s, the first DAC images occur at 990 kHz and 1.01 MHz. Ideal LPF attenuation at 990 kHz is approximately 52 dB; practical attenuation depends on amplifier non-idealities.

The unity-gain Sallen–Key filter uses equal resistors $R$, a feedback capacitor $C_f$ and a shunt capacitor $C_g$:

$$
f_0=\frac{1}{2\pi R\sqrt{C_fC_g}},\qquad Q=\frac{1}{2}\sqrt{\frac{C_f}{C_g}}
$$

### Class AB output stage

- AC-coupled, non-inverting amplifier with a complementary BJT output stage inside the global feedback loop.
- Nominal closed-loop gain: 1 + 6.8 kΩ / 1 kΩ = 7.8 V/V.
- Adjustable VBE multiplier and current-mirror bias circuit.
- 22 Ω base resistors, 0.47 Ω emitter resistors, rail clamps and a 10 Ω / 1 nF output snubber.
- Nominal load current at 20 Vpp into 200 Ω: 50 mA peak.

At 20 Vpp, the nominal DAC amplitude is 10 / 7.8 ≈ 1.28 V peak about midscale, neglecting filter and hold errors. The output stage supplies 50 mA peak into the reference 200 Ω resistive load (0.25 W average load power).

Design trade-offs include quiescent current versus crossover distortion, inductive-load stability, thermal behaviour and output swing. Closed-loop AC response alone does not establish phase margin.
<img width="2555" height="1212" alt="image" src="https://github.com/user-attachments/assets/9d34ba14-2ae0-44dd-b8a3-03db4c5becc9" />

## 5. Analogue receiver

[Altium schematic](Hardware/Receiver.SchDoc) · [LTspice moving-core model (.asc)](Simulation/LVDT_receiver/Receiver_Moving_Core.asc) · [Simulation files](Simulation/LVDT_receiver/)

| Stage | Current hardware design |
|---|---|
| Input protection | 100 Ω series resistors, 1 MΩ bias-return resistors and BAV199 rail clamps |
| Instrumentation amplifier | INA821, nominal gain = 1 V/V |
| Receiver low-pass filter | OPA192, second-order Sallen–Key LPF, approximately 51.1 kHz cutoff |
| Differential ADC driver | THS4521, nominal differential gain = 2.49 kΩ / 10 kΩ = 0.249 V/V |
| FDA feedback pole | Approximately 639 kHz (2.49 kΩ and 100 pF) |
| ADC common-mode | 1.5 V |
| ADC interface | 49.9 Ω per leg, 470 pF differential and 47 pF per leg to ground |
| ADC protection | BAT54S rail clamps |

The ADC RC network has an ideal differential-mode pole of approximately 3.23 MHz, ignoring amplifier output impedance and ADC loading. It provides a local charge reservoir and isolation from sampling transients; acquisition settling remains to be verified.

### Gain distribution

The INA821 gain is configurable according to the actual secondary amplitude:

$$
G_{INA}=1+\frac{49.4\ \mathrm{k\Omega}}{R_G},\qquad G_{AFE}=0.249G_{INA}
$$

For example, a ±2 V peak secondary signal uses only ±0.498 V of the nominal ±3 V differential ADC range at unity INA gain. Setting the INA gain to 4 ($R_G\approx16.47$ kΩ) would increase the ADC signal to ±1.992 V and improve ADC-limited SNR by approximately 12 dB, subject to analogue headroom and linearity. This is a possible sensor-specific configuration, not the baseline used in the noise budget.

The gain is selected to maximise ADC utilisation without clipping. Common-mode range, 10 kHz CMRR, source impedance, gain tolerance, FDA operation at attenuation and acquisition settling must be checked.

### Receiver bandwidth selection

A 1 kHz displacement modulation on the 10 kHz carrier produces sidebands at 9 and 11 kHz. The analogue receiver must preserve this band; it is the demodulation and digital filtering that establish the final measurement bandwidth.

For the ideal second-order LPF with $Q=0.731$, the signal-path equivalent noise bandwidth is $B_{ENBW}=\pi Q f_0/2$.

| LPF cutoff | Gain difference, 9–11 kHz | Group delay at 10 kHz | Attenuation at 125 kHz | Signal-path ENBW |
|---:|---:|---:|---:|---:|
| 20 kHz | 0.183 dB | 13.7 µs | 32.4 dB | 22.2 kHz |
| 30 kHz | 0.023 dB | 8.4 µs | 25.3 dB | 33.4 kHz |
| **51.1 kHz (selected)** | **0.0032 dB** | **4.6 µs** | **16.1 dB** | **56.8 kHz** |

The 51.1 kHz filter is retained as an initial configuration because of its passband flatness and low group delay. A 30 kHz alternative would reduce integrated white noise passing through the filter by approximately 2.3 dB, but not the ADC conversion noise or noise generated by downstream circuits.

These are ideal analytical results. Anti-alias performance depends on the actual raw sampling instants, oversampling response and downstream noise transfer functions. The 125 kHz comparison is referenced to the delivered 250 kS/s stream, not necessarily the raw ADC Nyquist frequency.
<img width="2550" height="1207" alt="image" src="https://github.com/user-attachments/assets/b8836d8c-5257-478f-9aa2-a3bda9ee4744" />

## 6. Analogue power architecture

- TPS65131 generates nominal ±15 V switching rails from 5 V.
- TPS7A4901 / TPS7A3001 provide low-noise nominal ±13 V analogue rails.
- A dedicated TPS7A4901 generates the nominal +5 VA FDA supply, preceded by a 4.7 Ω / 10 µF RC filter (ideal cutoff approximately 3.39 kHz).
- REF2030 provides the nominal 3.0 V reference and 1.5 V bias.
- Local decoupling and separate filtering of excitation-stage supply rails are included.

Worst-case regulator headroom, ripple, PSRR, capacitor derating and thermal dissipation remain validation items.

## 7. Firmware and digital signal processing

[Firmware source](Firmware/) · [Python DSP reference model](Simulation/Digital_Demodulation/)

**Status: Work in progress.** The embedded platform and peripheral architecture are defined; the acquisition drivers and DSP integration are still under development. The Python model validates the intended algorithms, not the execution timing or performance of the MCU firmware.

### 7.1 MCU platform and peripheral architecture

- **MCU:** STM32G474, Arm Cortex-M4F, target system clock of 170 MHz, with hardware floating-point support.
- **Development:** Embedded C, STM32CubeMX / STM32CubeIDE and STM32 LL (Low-Layer) peripheral drivers.
- **Timing:** Hardware timer triggers and DMA are used to minimise CPU involvement in waveform generation and sampling and maintain a deterministic carrier-to-sampling phase relationship.

| Peripheral | Intended configuration and function |
|---|---|
| TIM2 | 1 MHz update/TRGO triggers DAC waveform generation |
| TIM4 | Clocked by TIM2 TRGO; divides by 4 to trigger ADC acquisition at 250 kHz |
| TIM1 | Timer-paced DMA for ABZ quadrature output (planned) |
| TIM3 | Input capture for external SYNC_IN (planned integration) |
| DAC | 12-bit, circular DMA transfers from a 100-point sine LUT; 10 kHz excitation |
| ADC1 / ADC2 | Two synchronised differential acquisition paths, 250 kS/s per ADC, 8× hardware oversampling |
| ADC3 | Temperature monitoring via a separate DMA buffer, read in the main loop |
| DMA / NVIC | Circular ADC buffers, half-transfer and transfer-complete interrupts for block processing |
| CAN FD / SPI / UART / USB | Industrial communication and data interfaces; drivers and protocol integration pending |

```text
TIM2 (1 MHz TRGO) ──► DAC + circular DMA ──► 10 kHz excitation
        │
        └──► TIM4 (divide by 4, 250 kHz TRGO)
                     │
                     ├──► ADC1 + DMA ──► buffer A [50 samples]
                     └──► ADC2 + DMA ──► buffer B [50 samples]
                                              │
                                    DMA HT / TC interrupt
                                              │
                                    Process aligned 25-sample blocks
                                              │
                                    I/Q → Calibration → Signed ratio
                                              │
                                    Moving average → Position output
                                                       (10 kS/s target)

ADC3 + DMA ──► Temperature buffer ──► Main loop
TIM3 input capture ──► External synchronisation (planned)
TIM1 + DMA ──► ABZ output (planned)
```

### 7.2 DMA, ISR and firmware structure

The intended acquisition scheme uses a 50-sample circular DMA buffer for each measurement ADC, divided into two 25-sample halves. Each half holds one complete carrier cycle. Half-transfer (HT) and transfer-complete (TC) events identify which half is ready, giving one processing opportunity every 100 µs.

A single measurement DMA interrupt is intended to dispatch processing after confirming that the corresponding block of both ADC channels is complete. Processing must not read the half currently being written by DMA. DMA errors, channel alignment and buffer overruns remain verification items.

| Module | Responsibility |
|---|---|
| `timer.c` | Timer initialisation, trigger routing and acquisition timing |
| `analogue.c` | ADC/DAC control, DMA buffers, HT/TC handling and block dispatch |
| `stm32g4xx_it.c` | Interrupt entry points; delegates measurement DMA events to the analogue layer |
| `lvdt.c` | Coherent I/Q projection, phase and gain calibration, signed/ratiometric estimation and digital filtering |
| `main.c` | System initialisation, background temperature monitoring and application-level tasks |
| Communication / ABZ modules | Output interfaces and protocol handling; further development |

The DMA handler selects the completed buffer half and passes the two aligned sample blocks to the DSP layer. The planned DSP uses precomputed sine/cosine coefficients and a configurable moving average to balance noise, bandwidth and latency. Peripheral handling is separated from measurement algorithms so that DSP can also be tested independently against the Python model.

**Timing target:** one position update per 100 µs carrier cycle (10 kS/s). ADC conversion throughput, worst-case ISR/DSP execution time, synchronisation, numerical precision and real-time deadline margin must be verified on the MCU before the firmware can be considered complete.

### 7.3 Coherent sampling and I/Q demodulation

The target DAC and ADC rates provide 100 DAC points and 25 delivered ADC samples per carrier cycle. Each 25-sample block corresponds to one 100 µs carrier period. The eight raw ADC conversions must fit within each 4 µs trigger interval; timing and accumulator precision remain to be verified.

For the cosine-reference convention, with $\theta_n=2\pi n/N$ and $N=25$:

$$
I=\frac{2}{N}\sum_{n=0}^{N-1}v[n]\cos\theta_n
$$

$$
Q=-\frac{2}{N}\sum_{n=0}^{N-1}v[n]\sin\theta_n
$$

For $v[n]=A\cos(\theta_n+\phi)$, the coherent projection gives $I=A\cos\phi$ and $Q=A\sin\phi$. The carrier magnitude is:

$$
A_{mag}=\sqrt{I^2+Q^2}
$$

The phase can be calculated with `atan2(Q, I)`. A coherent projection rejects ideal DC offsets and orthogonal harmonics over a complete carrier cycle.

### 7.4 Signed displacement and phase calibration

A differential LVDT secondary reverses its carrier polarity by 180° when the core passes through electrical null. Magnitude alone cannot distinguish the two directions. Instead, the measured I/Q vector is projected onto a calibrated positive-displacement reference direction:

$$
A_{signed}=I\cos\phi_{cal}+Q\sin\phi_{cal}
$$

| Core position | Relative phase (after calibration) | Signed projection |
|---|---|---|
| Positive | 0° | Positive |
| Electrical null | Undefined for an ideal zero-amplitude signal | Approximately zero |
| Negative | 180° | Negative |

For example, a +1 V signed amplitude with a 30° phase shift produces I = +0.866 V and Q = +0.500 V; a −1 V signed amplitude produces I = −0.866 V and Q = −0.500 V. Both magnitudes are 1 V, but the calibrated projection recovers +1 V and −1 V respectively.

In firmware, the reference coefficients can be calculated once at a known positive displacement, eliminating the need to evaluate `atan2()` for each sample block. The positive direction depends on wiring and calibration; residual null offsets and quadrature components require separate characterisation.

### 7.5 Ratiometric measurement

Two alternative measurement configurations are being evaluated (two acquisition channels, not three simultaneous winding measurements).

**A. Separate secondary amplitudes**

$$
r_A=\frac{A_1-A_2}{A_1+A_2}
$$

Here $A_1$ and $A_2$ are non-negative magnitudes obtained from each winding. If the secondary amplitudes are matched at null, the numerator is positive when A1 exceeds A2 and negative when A2 exceeds A1. In the ideal symmetric linear model, the common excitation amplitude cancels. Offset and scale calibration convert the ratio into a normalised position.

**B. Differential secondary and measured primary reference**

Let $I_s,Q_s$ represent the secondary phasor and $I_p,Q_p$ the primary reference phasor. Form the real and quadrature products:

$$
D=I_s I_p+Q_s Q_p
$$

$$
C=Q_s I_p-I_s Q_p
$$

$$
P=I_p^2+Q_p^2
$$

The signed phase-corrected ratio is:

$$
r_B=\frac{D\cos\Delta\phi_{cal}+C\sin\Delta\phi_{cal}}{P}
$$

Here the fixed relative phase calibration is obtained at a known positive displacement, using `atan2(C, D)`. The formula is the real projection of the complex secondary/primary ratio onto the calibrated direction. If the relative phase is zero, it reduces to D/P, the normalised dot product. Normalisation cancels ideal common excitation amplitude variation while preserving displacement sign.

For either method, apply calibrated offset and scale, e.g. $\hat{x}=(r-r_0)/k_{cal}$, where the sign of the scale defines the positive direction. Reject a near-zero denominator and saturated or missing samples. Reference-channel noise adds to the measurement; phase and gain drift can limit cancellation. These are candidate firmware algorithms; the Python behavioural model below evaluates their idealised operation.

### 7.6 Digital filtering

For an $M$-tap moving average operating at $f_u=10$ kS/s:

$$
B_{ENBW}=\frac{f_u}{2M},\qquad \tau_g=\frac{M-1}{2f_u}
$$

| Taps | −3 dB bandwidth (filter only) | Attenuation at 1 kHz | Group delay | ENBW |
|---:|---:|---:|---:|---:|
| 2 | 2.50 kHz | 0.44 dB | 50 µs | 2.50 kHz |
| 3 | 1.55 kHz | 1.18 dB | 100 µs | 1.67 kHz |
| 4 | 1.14 kHz | 2.28 dB | 150 µs | 1.25 kHz |
| 5 | 0.90 kHz | 3.78 dB | 200 µs | 1.00 kHz |

Three or four taps are initial candidates. Four taps are used for the preliminary noise budget. The coherent window contributes roughly another 50 µs of sample-centred delay; conversion, analogue filtering, processing and output transport add further latency. The full 1 kHz bandwidth target requires end-to-end verification.

### 7.7 Python digital demodulation simulation

A reproducible [Python model](Simulation/Digital_Demodulation/demodulation.py) evaluates the two candidate algorithms using a 10 kHz carrier, uniformly spaced 2 MS/s raw samples, 8-sample averaging, 25-point I/Q projection and optional moving-average filtering. An illustrative 35° channel phase mismatch and ±15% excitation amplitude variation are applied. The secondary full-scale ADC amplitude is 0.498 V peak; the primary reference is assumed to be 1 V peak at the ADC.

![Signed position recovery and excitation variation](Simulation/Digital_Demodulation/results/signed_demodulation.png)

Both ratiometric estimators recover positive and negative displacement in the symmetric sensor model. Magnitude-only detection loses sign; fixed-phase signed detection without normalisation follows excitation amplitude variation.

![ADC random-noise processing gain](Simulation/Digital_Demodulation/results/noise_processing_gain.png)

The simulated single-channel ADC random-noise model agrees with the analytical processing gain: 38.38 µV RMS after 4-tap filtering versus 37.7 µV predicted. Including independent noise on the primary reference channel gives 38.05 µV at null and 43.09 µV at positive full scale, referred to the secondary ADC amplitude scale. These values depend on the assumed reference amplitude and noise model.

![DSP-only modulation frequency response](Simulation/Digital_Demodulation/results/dsp_bandwidth.png)

| Moving average | Simulated DSP-only −3 dB bandwidth | Gain at 1 kHz |
|---:|---:|---:|
| 2 taps | 2.22 kHz | −0.58 dB |
| 3 taps | 1.48 kHz | −1.32 dB |
| 4 taps | 1.11 kHz | −2.42 dB |
| 5 taps | 0.89 kHz | −3.92 dB |

Unlike the moving-average-only calculation, this sweep also includes the coherent sampling window and oversampling. Four taps meet the bandwidth target in the DSP model, with limited margin; three taps offer more bandwidth headroom. The analogue response and hardware latency are not included.

[Simulation instructions and assumptions](Simulation/Digital_Demodulation/README.md) · [Numerical results](Simulation/Digital_Demodulation/results/summary.txt)

**Scope:** This is a behavioural simulation, not a measurement or an MCU timing validation. It assumes ideal carrier coherence and linear sensor behaviour, exact averaging, and independent Gaussian ADC noise representing the datasheet-derived total conversion noise. It does not simulate the analogue circuit, ADC INL, quantisation separately, aliasing, or fixed-point arithmetic.

## 8. Preliminary receiver noise budget

The aim is to compare the noise of the signal chain against the 70.2 µV RMS requirement and identify which design changes have the greatest effect. All contributions are referred to the ADC differential amplitude scale.

### Analogue noise density

The calculation uses typical component noise data, 25°C and unity INA gain. For each independent noise source, apply its noise transfer gain to the common reference point before RSS summation:

$$
e_R=\sqrt{4kTR},\qquad e_{out}=e_n|G_{noise}|,\qquad e_{total}=\sqrt{\sum_i e_i^2}
$$

| Receiver stage | First-order calculation | ADC-referred density |
|---|---|---:|
| Input protection, 2 × 100 Ω | $\sqrt{2}\sqrt{4kT(100)}\times0.249$ | 0.45 nV/√Hz |
| INA821 | $\sqrt{7^2+65^2}\times0.249$ | 16.28 nV/√Hz |
| OPA192 + 2 × 10 kΩ | $\sqrt{5.5^2+2(12.83)^2}\times0.249$ | 4.72 nV/√Hz |
| THS4521 + feedback/input resistors | Differential noise gain and RSS of component contributions | 11.85 nV/√Hz |
| ADC RC network, 2 × 49.9 Ω | $\sqrt{2}\sqrt{4kT(49.9)}$ | 1.28 nV/√Hz |
| **Total (RSS)** | | **20.7 nV/√Hz** |

The INA821 input-stage and output-stage voltage noise densities are 7 and 65 nV/√Hz respectively (typical at 1 kHz); their combined contribution depends on gain. The THS4521 has signal gain 0.249 but nominal differential noise gain 1.249. Its approximate differential output noise contributions are 5.75 nV/√Hz (voltage noise), 2.11 nV/√Hz (current noise), 9.06 nV/√Hz (feedback resistors) and 4.52 nV/√Hz (input resistors).

These are flatband/near-carrier approximations, not exact 10 kHz noise data. The FDA current-noise value of 0.6 pA/√Hz is specified above 100 kHz. Sensor impedance, INA current noise, bias-return noise and leakage are not fully included. Each source has a different frequency-dependent noise transfer function; the entire spectrum cannot be integrated using a common analogue cutoff.

### Analogue noise after demodulation

Both sidebands of the carrier contribute noise to the baseband. Assuming locally flat noise and ideal rejection of other bands, the equivalent analogue noise using the 4-tap filter's 1.25 kHz ENBW is:

$$
\sigma_{AFE}\approx e_{total}\sqrt{2B_{ENBW}}=20.7\times10^{-9}\sqrt{2500}\approx1.04\ \mu\mathrm{V}_{RMS}
$$

This estimates only the local-sideband contribution. Sampling and decimation aliasing, especially noise generated after the 51.1 kHz LPF, require separate analysis.

### ADC noise and digital processing gain

The STM32G474 datasheet reports typical differential SNR of 69 dB and SINAD of 67.5 dB under its specified single-ADC test conditions. Using a nominal 6 V differential code span and assuming a full-scale sine reference gives an illustrative raw conversion noise:

$$
\sigma_{ADC,raw}\approx\frac{6/(2\sqrt{2})}{10^{69/20}}\approx753\ \mu\mathrm{V}_{RMS}
$$

This estimate already includes quantisation noise. It is not an independent measurement of the configured ADC.

| Processing step | RMS noise calculation | ADC-equivalent RMS noise |
|---|---|---:|
| Raw conversion | Datasheet-based estimate | 753 µV |
| 8× oversampling | $753/\sqrt{8}$ | 266 µV |
| 25-point coherent signed projection | $266\sqrt{2/25}$ | 75.3 µV |
| 4-tap moving average | $75.3/\sqrt{4}$ | 37.7 µV |

The ideal total processing gain is approximately 26 dB. This assumes uncorrelated white conversion noise, adequate digital precision and non-overlapping coherent blocks. It does not predict the reduction of INL, settling errors, correlated interference or drift.

### Predicted performance and remaining budget

$$
\sigma_{model}\approx\sqrt{1.04^2+37.7^2}=37.7\ \mu\mathrm{V}_{RMS}
$$

$$
SNR_{eq}=20\log_{10}(\frac{FS_m}{2\sqrt{2}\,\sigma_{model}})\approx79.4\ \mathrm{dB}
$$

$$
N_{noise}=\log_2(\frac{FS_m}{\sqrt{12}\,\sigma_{model}})\approx12.9\ \mathrm{bits}
$$

| Metric | Requirement | Partial analytical prediction |
|---|---:|---:|
| RMS measurement noise | ≤70.2 µV | ~37.7 µV |
| Noise relative to electrical FS | ≤70.48 ppm | ~37.8 ppm |
| Equivalent sine SNR | ≥74 dB | ~79.4 dB |
| Noise-limited resolution | ≥12 bits | ~12.9 bits |
| End-to-end measurement bandwidth | ≥1 kHz | DSP-only ~1.11 kHz; full chain pending |

The remaining allowance for additional independent RMS noise is $\sqrt{70.2^2-37.7^2}\approx59.2$ µV. This is an available budget, not an estimate of the missing contributions.

| Not yet fully quantified | Evaluation |
|---|---|
| Sensor impedance, current noise and bias-return noise | Actual sensor electrical model |
| Primary reference / second secondary channel | Noise propagation through the selected ratio estimator |
| Excitation and ADC reference fluctuations | Correlation, amplitude stability and ratio rejection |
| Power-supply ripple, EMI and aliasing | Rail spectra, noise transfer and actual sampling sequence |
| Offset, gain drift, distortion and ADC INL | Separate accuracy and dynamic performance characterisation |

**Design implication:** ADC conversion noise dominates the currently modelled contributions. Optimising INA gain and ADC range utilisation is expected to be more beneficial than replacing the INA821 solely to reduce its intrinsic voltage noise. This conclusion is conditional on the unmodelled noise sources and interference being sufficiently small.

SNR here is a noise-only equivalent metric referenced to a hypothetical full-scale measurement sine. SINAD additionally includes distortion; measured ENOB will be calculated from SINAD under defined stimulus and bandwidth conditions, rather than inferred from this partial noise budget. Excitation-carrier THD is not necessarily the same as demodulated output THD.

## 9. PCB design

[Full schematic (PDF)](Documents/LVDT.pdf) · [PCB layout (Altium source)](Hardware/LVDT.PcbDoc) · [Altium project](Hardware/LVDT.PrjPCB)

| PCB documentation | View |
|---|---|
| Copper layer 1 | [Layout_L1.png](Documents/Layout_L1.png) |
| Copper layer 2 | [Layout_L2.png](Documents/Layout_L2.png) |
| Copper layer 3 | [Layout_L3.png](Documents/Layout_L3.png) |
| Copper layer 4 | [Layout_L4.png](Documents/Layout_L4.png) |
| 3D board views | [View 1](Documents/PCB_3D1.png) · [View 2](Documents/PCB_3D2.png) |

- Four-layer PCB designed in Altium Designer.
- Physical separation of excitation, receiver, power conversion and digital circuitry is a layout objective.
- Ground reference continuity, switching-current loops, differential ADC routing and local decoupling are key review items.
- Hardware documentation includes schematics, copper-layer views and 3D board views where available.
<img width="1212" height="1007" alt="image" src="https://github.com/user-attachments/assets/cb2aaa24-d18b-4c4d-b7b3-d47c6d13a03b" />
<img width="1782" height="1265" alt="image" src="https://github.com/user-attachments/assets/50fd336d-c71c-4b26-9c02-813b45a56d52" />

## 10. Simulation and validation

### Excitation

[LTspice model (.asc)](Simulation/LVDT_excitation/LVDT_ClassAB.asc) · [Simulation folder](Simulation/LVDT_excitation/)

- LTspice model with a quantised DAC staircase source, reconstruction filter and Class AB amplifier.
- Closed-loop AC analysis has been run in LTspice, with approximately 17.8 dB passband gain and an overall excitation bandwidth of approximately 50 kHz observed from the plot.
- Transient, THD, load-current and load-sensitivity tests are included or planned for further characterisation.
<img width="2552" height="1207" alt="image" src="https://github.com/user-attachments/assets/79cf6e1c-847e-414a-bbf3-715c92cfe53a" />

### Receiver

[Moving-core model (.asc)](Simulation/LVDT_receiver/Receiver_Moving_Core.asc) · [Static model (.asc)](Simulation/LVDT_receiver/Receiver_Static.asc) · [Simulation folder](Simulation/LVDT_receiver/)

- Position-dependent three-winding LVDT equivalent model.
- Static and moving-core transient studies.
- Initial gain/phase, ADC sampling-load and offline synchronous-demodulation studies.
<img width="2551" height="1202" alt="image" src="https://github.com/user-attachments/assets/693044d4-5c91-4152-b34e-00c6ffc27461" />

**Revision note:** The available excitation simulation uses a 640 kS/s DAC stimulus; the current design target is 1 MS/s. Historical receiver simulations use a THS4551-based circuit and different component values from the current THS4521 hardware revision. Those results demonstrate the modelling approach, not the final hardware performance. The LVDT model uses assumed sensor parameters rather than a characterised physical sensor.

### Performance verification

| Test | Method | Current evidence |
|---|---|---|
| Excitation gain, amplitude and distortion | LTspice AC/transient/FFT; resistive and reactive loads | Initial AC result available |
| Receiver gain, phase and noise density | Current-revision AC and differential-output `.noise` simulation | First-order calculations; model alignment pending |
| ADC timing, settling and noise | Capture raw and oversampled ADC data; compare RMS noise and FFT | Pending |
| Measurement bandwidth and latency | Sweep amplitude modulation on the carrier; compare demodulated amplitude and phase | Python DSP-only sweep complete; full chain pending |
| Noise-limited resolution | Fixed input at null, mid-range and full scale; calculate RMS output noise with final filtering | ADC white-noise model simulated; hardware pending |
| Ratiometric performance, drift and distortion | Excitation variation, temperature and calibrated modulation tests | Idealised signed/ratiometric simulation complete; drift and hardware pending |

## 11. Development roadmap

| Work item | Status |
|---|---|
| Schematic and initial PCB layout | Current design available |
| Excitation AC simulation | Run; detailed characterisation ongoing |
| Receiver modelling | Initial studies available; revision alignment pending |
| Embedded firmware | In development |
| Digital demodulation model | Python sign, noise and bandwidth tests completed |
| Noise budget and error analysis | Preliminary receiver model available; remaining sources and validation pending |
| ADC settling and timing validation | Pending for current revision |
| Load stability, drift and tolerance studies | Pending |
| Prototype manufacturing and bench characterisation | Pending |

The final validation will compare analytical predictions, circuit simulations and measured performance. Position noise, SNR, effective resolution, linearity, bandwidth and latency will be assessed under stated operating conditions.

## 12. Repository organisation

| Directory | Contents |
|---|---|
| [Hardware/](Hardware/) | Altium schematic, PCB and hardware design outputs |
| [Simulation/](Simulation/) | [Excitation LTspice](Simulation/LVDT_excitation/), [Receiver LTspice](Simulation/LVDT_receiver/) and [Python DSP](Simulation/Digital_Demodulation/) |
| [Firmware/](Firmware/) | STM32G4 embedded firmware, work in progress |
| [Documents/](Documents/) | [Full schematic PDF](Documents/LVDT.pdf), four copper-layer images and two PCB 3D views |

## 13. Technical references

- [INA821 datasheet](https://www.ti.com/lit/ds/symlink/ina821.pdf) — input/output noise and gain equation.
- [OPA192 / OPA2192 datasheet](https://www.ti.com/lit/ds/symlink/opa192.pdf) — amplifier noise and electrical characteristics.
- [THS4521 datasheet](https://www.ti.com/lit/ds/symlink/ths4521.pdf) — differential amplifier noise and gain characteristics.
- [STM32G474 datasheet](https://www.st.com/resource/en/datasheet/stm32g474re.pdf) — DS12288 Rev 6, ADC accuracy and dynamic performance (Table 68).

**Tools:** Altium Designer · LTspice · STM32CubeIDE / CubeMX · Embedded C · Python

**Author:** Peter Tsang — Electronics Engineer

Independent personal engineering project. Third-party component models and software retain their respective licences; redistribution is subject to the applicable terms.
