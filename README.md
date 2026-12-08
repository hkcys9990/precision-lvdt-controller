# Precision LVDT Signal Conditioning System

Independent mixed-signal electronics project for linear displacement measurement and real-time control. The design combines a programmable sinusoidal excitation driver, a precision analogue receiver, differential ADC acquisition and digital synchronous demodulation on an STM32G474 microcontroller.

**Development status:** Hardware design and initial simulations are available. Embedded firmware is in development; custom PCB bring-up and hardware characterisation are pending.

## 1. Design objectives

- Generate a low-distortion 10 kHz excitation for an LVDT primary winding.
- Preserve amplitude and phase information across the analogue receiver.
- Recover signed displacement using synchronous I/Q demodulation.
- Balance measurement resolution, bandwidth, latency and robustness.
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
| Position update rate | 10 kHz target |
| Measurement bandwidth | Up to 1 kHz target |
| Effective position resolution | ≥12 bits target |
| PCB | Four-layer mixed-signal design |
| Interfaces | CAN FD, RS485/RS422, SPI, USB, ABZ |

These are design targets, not measured specifications. ADC throughput and effective resolution remain subject to implementation and validation.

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

The architecture separates high-voltage excitation, bipolar analogue signal conditioning and low-voltage differential ADC acquisition. Timer-triggered conversion and DMA are intended to provide deterministic sampling.

## 4. Excitation driver

### DAC reconstruction

- Programmable 10 kHz sinusoidal waveform; target DAC update rate of 1 MS/s.
- Unity-gain, second-order Sallen–Key reconstruction filter using OPA2192.
- R1 = R2 = 10 kΩ; feedback capacitor = 470 pF; shunt capacitor = 220 pF.
- Ideal natural frequency: 49.5 kHz; Q: 0.731; −3 dB cutoff: approximately 51.1 kHz.
- Near-Butterworth response balances carrier flatness and spectral image rejection.
- At 1 MS/s, the first DAC images occur at 990 kHz and 1.01 MHz. Ideal LPF attenuation at 990 kHz is approximately 52 dB; practical attenuation depends on amplifier non-idealities.

### Class AB output stage

- AC-coupled, non-inverting amplifier with a complementary BJT output stage inside the global feedback loop.
- Nominal closed-loop gain: 1 + 6.8 kΩ / 1 kΩ = 7.8 V/V.
- Adjustable VBE multiplier and current-mirror bias circuit.
- 22 Ω base resistors, 0.47 Ω emitter resistors, rail clamps and a 10 Ω / 1 nF output snubber.
- Nominal load current at 20 Vpp into 200 Ω: 50 mA peak.

Design trade-offs include quiescent current versus crossover distortion, inductive-load stability, thermal behaviour and output swing.
<img width="2555" height="1212" alt="image" src="https://github.com/user-attachments/assets/9d34ba14-2ae0-44dd-b8a3-03db4c5becc9" />

## 5. Analogue receiver

| Stage | Current hardware design |
|---|---|
| Input protection | 100 Ω series resistors, 1 MΩ bias-return resistors and BAV199 rail clamps |
| Instrumentation amplifier | INA821, nominal gain = 1 V/V |
| Reconstruction / anti-alias filter | OPA192, second-order Sallen–Key LPF, approximately 51.1 kHz cutoff |
| Differential ADC driver | THS4521, nominal differential gain = 2.49 kΩ / 10 kΩ = 0.249 V/V |
| FDA feedback pole | Approximately 639 kHz (2.49 kΩ and 100 pF) |
| ADC common-mode | 1.5 V |
| ADC interface | 49.9 Ω per leg, 470 pF differential and 47 pF per leg to ground |
| ADC protection | BAT54S rail clamps |

The ADC RC network has an ideal differential-mode pole of approximately 3.23 MHz, ignoring amplifier output impedance and ADC loading. It provides a local charge reservoir and isolation from sampling transients; acquisition settling remains to be verified.

The analogue filter preserves the carrier and displacement sidebands around 10 kHz. Its cutoff is not the final displacement measurement bandwidth, which is determined by demodulation and digital filtering.
<img width="2550" height="1207" alt="image" src="https://github.com/user-attachments/assets/b8836d8c-5257-478f-9aa2-a3bda9ee4744" />

## 6. Analogue power architecture

- TPS65131 generates nominal ±15 V switching rails from 5 V.
- TPS7A4901 / TPS7A3001 provide low-noise nominal ±13 V analogue rails.
- A dedicated TPS7A4901 generates the nominal +5 VA FDA supply, preceded by a 4.7 Ω / 10 µF RC filter (ideal cutoff approximately 3.39 kHz).
- REF2030 provides the nominal 3.0 V reference and 1.5 V bias.
- Local decoupling and separate filtering of excitation-stage supply rails are included.

Worst-case regulator headroom, ripple, PSRR, capacitor derating and thermal dissipation remain validation items.

## 7. Firmware and digital signal processing

The planned firmware architecture uses STM32CubeIDE and low-layer peripheral drivers:

- Timer-triggered DAC generation and ADC acquisition.
- DMA-based transfers with block processing.
- Two differential ADC acquisition paths for secondary/reference measurements, depending on configuration.
- Hardware oversampling and synchronous sine/cosine projection.
- Phase calibration and signed displacement extraction.
- Evaluation of secondary difference and excitation-normalised measurement methods.
- Digital filtering with explicit consideration of noise bandwidth and group delay.

Communication interfaces and temperature compensation are further development items. The target 250 kS/s acquisition provides 25 samples per 10 kHz carrier cycle after oversampling.

## 8. PCB design

- Four-layer PCB designed in Altium Designer.
- Physical separation of excitation, receiver, power conversion and digital circuitry is a layout objective.
- Ground reference continuity, switching-current loops, differential ADC routing and local decoupling are key review items.
- Hardware documentation includes schematics, copper-layer views and 3D board views where available.
<img width="1212" height="1007" alt="image" src="https://github.com/user-attachments/assets/cb2aaa24-d18b-4c4d-b7b3-d47c6d13a03b" />
<img width="1782" height="1265" alt="image" src="https://github.com/user-attachments/assets/50fd336d-c71c-4b26-9c02-813b45a56d52" />

## 9. Simulation and validation

### Excitation

- LTspice model with a quantised DAC staircase source, reconstruction filter and Class AB amplifier.
- Closed-loop AC analysis has been run in LTspice, with approximately 17.8 dB passband gain and a receiver-independent excitation bandwidth of approximately 50 kHz observed from the plot.
- Transient, THD, load-current and load-sensitivity tests are included or planned for further characterisation.

### Receiver

- Position-dependent three-winding LVDT equivalent model.
- Static and moving-core transient studies.
- Initial gain/phase, ADC sampling-load and offline synchronous-demodulation studies.

**Revision note:** The available excitation simulation uses a 640 kS/s DAC stimulus; the current design target is 1 MS/s. Historical receiver simulations use a THS4551-based circuit and different component values from the current THS4521 hardware revision. Those results demonstrate the modelling approach, not the final hardware performance. The LVDT model uses assumed sensor parameters rather than a characterised physical sensor.

## 10. Development roadmap

| Work item | Status |
|---|---|
| Schematic and initial PCB layout | Current design available |
| Excitation AC simulation | Run; detailed characterisation ongoing |
| Receiver modelling | Initial studies available; revision alignment pending |
| Embedded firmware | In development |
| Noise budget and error analysis | Pending |
| ADC settling and timing validation | Pending for current revision |
| Load stability, drift and tolerance studies | Pending |
| Prototype manufacturing and bench characterisation | Pending |

The final validation will compare analytical predictions, circuit simulations and measured performance. Position noise, SNR, effective resolution, linearity, bandwidth and latency will be assessed under stated operating conditions.

## 11. Repository organisation

| Directory | Contents |
|---|---|
| `Hardware/` | Altium schematic, PCB and hardware design outputs |
| `Simulation/` | LTspice excitation and receiver models |
| `Firmware/` | STM32G4 embedded firmware, work in progress |
| `Documentation/` | Design reports and validation notes, as developed |

**Tools:** Altium Designer · LTspice · STM32CubeIDE / CubeMX · Embedded C · Python

**Author:** Peter Tsang — Electronics Engineer

Independent personal engineering project. Third-party component models and software retain their respective licences; redistribution is subject to the applicable terms.
