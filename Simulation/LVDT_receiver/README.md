# LVDT Receiver — Moving-Core Model and Differential ADC Interface

> **Revision note:** This document describes the historical THS4551-based receiver simulation, not the latest THS4521-based hardware schematic. Component values, sampling rates and simulation results below apply to this historical model only.

## Schematic layout revision (2026-12-07)

Open `Receiver_Moving_Core.asc` or `Receiver_Static.asc` in LTspice and click Run. Keep `models/` and `symbols/` beside the schematics. No scripts or extra configuration are required for the default transient run.

- Main signal path, filter feedback, FDA cross-feedback and input/output shunt networks now use continuous wires. Power rails, ground and named probe nodes are retained.
- Both ASC files preserve their original electrical topology, device values, parameters and simulation directives. Five non-polar resistor/capacitor pin orientations are reversed for readability; electrical connectivity is unchanged. The THS4551 symbol VOCM lead was repositioned without changing its SPICE pin order.
- The uploaded Moving Core ASC contains a `CM` 1G resistor at the secondary centre tap; the Static ASC and historical CIR decks ground that tap directly. This pre-existing difference is deliberately retained. Historical CIR/results and preview PNG/SVG files are not regenerated and must not be treated as results of the revised ASC.
- Static connectivity check: Moving Core 96 pins / 25 nets; Static 94 pins / 24 nets. Each schematic has 60 flags rather than 94, including ground flags. A separate layout preview was visually inspected; native LTspice rendering/execution was not performed.
- Generated root-level RAW files removed; previous LTspice log retained under verification as historical evidence. Existing analysis scripts/results are otherwise retained.


---

The receiver is configured for a **1.5 V output common-mode reference** and a **3.0 V ADC reference**. The front end operates from bipolar supplies and retains the bipolar signal until the THS4551 attenuates it and shifts the output common-mode voltage to 1.5 V for the STM32G4 differential ADC.

**Simulation engine used: ngspice 42, PSpice compatibility mode, KLU solver.** Native Windows LTspice execution was not available in the original simulation environment. The supplied `.asc`, `.asy` and `.cir` files were checked for connectivity, model pin mapping and file dependencies, but were not executed in native LTspice in that environment. The plots represent completed SPICE simulations. The `.asc` files are editable schematics; SVG/PNG previews were generated from the same component and connectivity data, subject to the layout revision note above.

## Running the simulations

1. Extract the complete directory, keeping `models/` and `symbols/` alongside the schematics.
2. Open `Receiver_Moving_Core.asc` in LTspice and click Run. Suggested traces: `V(XCORE)`, `V(SA)`, `V(SB)`, `V(INA_OUT)`, `V(FILT_OUT)`, `V(ADC_P)`, `V(ADC_N)` and `V(ADC_P,ADC_N)`.
3. `Receiver_Static.asc` uses a fixed position of +5 mm; modify `.param Xpos` to change the position. Both ASC files have corresponding `.plt` waveform settings.
4. The `.cir` files can be opened and run as netlists in LTspice without redrawing the circuit. Native execution was not verified in the original environment.
5. Model symbol pin numbers follow the **SPICE model pin order, not the PCB package pin numbers**. On physical THS4551 hardware, **PD must be connected to VS+** for normal operation; the seven-pin manufacturer macro-model does not model PD.

| File | Simulation scope | Analysis performed |
|---|---|---|
| `Receiver_Moving_Core.asc / .cir` | Complete receiver; core motion ±4 mm at 100 Hz; 10 kHz, 10 Vpk primary excitation | 12 ms transient, maximum time step 100 ns |
| `Receiver_Static.asc / .cir` | Complete receiver; +5 mm | 1 ms transient, maximum time step 50 ns |
| `Receiver_Static_Negative.cir` | Complete receiver; −5 mm | Same as above |
| `Receiver_Null.cir` | Complete receiver; 0 mm | Same as above |
| `Receiver_AC.cir` | Complete receiver; fixed +5 mm | 100 Hz–10 MHz AC sweep |
| `ADC_Driver_Load.cir` | **Standalone THS4551 sampling-load test**; filter output replaced by a low-impedance 4.54 Vpk, 10 kHz source | 120 µs transient, maximum time step 5 ns |
| `ADC_Driver_Unloaded.cir` | Same standalone driver with switched sampling load removed | Comparison baseline |

The complete receiver transient model includes the ADC input reservoir and a fixed 5 pF load per input. **The switched sampling-load test is a separate driver fixture.** A combined steady-state simulation of the three windings, all receiver ICs and switched ADC load was not completed within the execution limit. No incomplete results are reported.

## Circuit configuration

| Stage | Historical model configuration | Purpose |
|---|---|---|
| Windings | Primary: 50 Ω, 5 mH; each secondary: 75 Ω, 5 mH; assumed five-wire connection with grounded secondary centre tap (see revision note for the moving-core ASC exception) | Three windings, mutual inductance, winding losses, capacitance and primary core-loss resistance |
| INA821 | ±12 V; REF = 0 V; G = 1; **both RG pins open** | High-impedance differential sensing with bipolar output |
| Input network | 100 Ω series resistance and 1 MΩ DC return per input; 100 pF differential capacitance | Input impedance and filtering |
| OPA192 filter | ±12 V; unity-gain Sallen–Key; R1 = R2 = 2.26 kΩ; C1 = 2 nF; C2 = 1 nF | Ideal f0 = 49.80 kHz, Q = 0.7071; C1 connects the first RC node to the filter output |
| THS4551 | 3.3 V supply; VOCM = **1.5 V**; two RG = 2 kΩ and two RF = 1.1 kΩ | Differential signal gain of 0.55; cross-connected feedback to opposite outputs |
| ADC interface | 22 Ω series resistance per input; 1 nF differential capacitor; 5 pF to ground per input | Isolate capacitive loading and provide a local charge reservoir |
| ADC reference | VREF+ = **3.0 V**, VREF− = 0 V; VDDA assumed to be 3.3 V | 0–3 V per input; −3 to +3 V differential range |

Ideal signal relationship:

$$
V_{ADC+}=1.5+\frac{0.55 V_{filter}}{2}
$$

$$
V_{ADC-}=1.5-\frac{0.55 V_{filter}}{2}
$$

The differential output is bipolar, while each ADC input swings about 1.5 V. The 3.3 V driver supply is not the ADC full-scale reference. The ideal `REF3` source is used to indicate and check the reference range; the model does not implement complete ADC conversion behaviour.

## Simulation results

Results use assumed winding parameters, ideal supplies and references, and a temperature of 25°C. Static measurements use the 0.5–1 ms interval; moving-core measurements use 2–12 ms.

| Condition / node | Result |
|---|---|
| +5 mm: secondary 1 / 2 | Approximately 6.88 / 2.34 Vpk |
| +5 mm: INA821 output | −4.546 to +4.544 V |
| +5 mm: filter output | −4.542 to +4.540 V |
| +5 mm: ADC_P | 0.2501 to 2.7491 V |
| +5 mm: ADC_N | 0.2521 to 2.7482 V |
| +5 mm: ADC differential | −2.4982 to +2.4971 V |
| +5 mm: actual output common-mode | 1.49869 to 1.50104 V |
| −5 mm | Secondary amplitudes interchange; differential phase reverses; each input remains approximately 0.25–2.75 V |
| ±4 mm motion at 100 Hz | ADC differential approximately ±1.982 V; each input approximately 0.508–2.492 V |
| Filter at 10 kHz | Gain 0.99922; phase −16.66° |
| FDA and output RC at 10 kHz | Differential gain 0.55000; phase −0.166° |

At 0 mm, the macro-model retains small offset and finite-CMRR residuals; the differential waveform is approximately 9.9–137.5 µV. **This is a deterministic residual, not a noise measurement.** Stage metrics, common-mode ranges and analysis counts are recorded in `results/metrics.json`.

`results/receiver_results.png` contains stage waveforms. `moving_core.gif` slows one 10 ms physical cycle to four seconds. The core geometry is illustrative; position, mutual inductance and voltage waveforms are derived from SPICE. The grey dashed trace represents scaled primary excitation to illustrate phase reversal.

Synchronous demodulation is demonstrated through offline Python post-processing of stored waveforms: 320 kS/s, 32 points per carrier cycle, sine/cosine projection and phase calibration at a fixed +5 mm position. The signed in-phase component preserves direction, whereas `sqrt(I² + Q²)` loses polarity. ADC quantisation is not included, and the algorithm was not executed on the STM32 firmware in this study.

## Moving-core equivalent model

`models/Moving_LVDT.lib` implements a **reciprocal three-winding magnetic equivalent model**. Define `u = limit(x / 5 mm, -1, +1)`:

$$
L_p=5\,\mathrm{mH}(1-0.05u^2)
$$

$$
L_{s1}=5\,\mathrm{mH}(1+0.10u),\quad L_{s2}=5\,\mathrm{mH}(1-0.10u)
$$

$$
k_{p1}=0.45+0.20u,\quad k_{p2}=0.45-0.20u,\quad k_{12}=0.15
$$

$$
M_{ij}=k_{ij}\sqrt{L_i L_j}
$$

Three flux-linkage states implement `λ = L(x)i` and `v = dλ/dt`, accounting for reflected primary loading, `M di/dt` and the motion-induced term `(dM/dt)i`. `FLUXSCALE=5u` is an internal numerical scaling parameter; integration capacitors do not represent physical winding capacitance.

Each winding has series resistance. The primary includes a parallel 5 kΩ core-loss resistor. Primary, secondary, inter-winding and cable capacitances are also included. The inductance matrix L(x) was checked for positive definiteness at 1001 positions over ±5 mm, with a minimum eigenvalue of 1.729 mH.

**Winding resistance, inductance, coupling, stroke, capacitance and core-loss values are assumptions, not parameters calibrated against a physical LVDT.** The model is a linear magnetic equivalent circuit; it does not include material-specific B–H curves, saturation, hysteresis, frequency-dependent eddy currents or mechanical inertia. Position is prescribed by a voltage source (1 V = 1 mm), rather than calculated using finite-element analysis. Predicting physical displacement accuracy requires calibration against impedance and secondary-ratio measurements across position and frequency.

## ADC sampling-load assessment and 14-bit comparison

The standalone driver fixture uses the typical **5 pF per input** from the ST datasheet as a reference. `Rsw = 1 kΩ` is assumed. Resetting the sampling capacitor to 1.5 V during conversion is an explicitly defined stress approximation, not a model of the internal ST SAR circuit. Sampling rate = 320 kS/s; acquisition time = 294.12 ns, corresponding to 12.5 cycles at an assumed ADC clock of 42.5 MHz. Results and error definitions are recorded in `results/ADC_driver_loading.png`, `ADC_driver_end_acquisition.csv` and the metrics file.

For 36 samples after startup, the differential ADC-pin voltages with and without the sampling load were compared 2 ns before the falling edge of the acquisition pulse. The maximum difference was approximately **19.4 µV**. This result quantifies driver charging disturbance under the assumed load only; it does not include ADC conversion error.

The switch resistance and 5 pF sampling capacitance introduce approximately 5 ns of tracking delay. At the 10 kHz signal slope, the held voltage differs from the instantaneous input by approximately 0.78 mV. This is primarily deterministic timing delay, not RMS noise. Charging disturbance is evaluated by comparing the loaded and unloaded driver at the same instant.

For a 3 V reference and a ±3 V differential range, the 14-bit comparison span is **6 V**: 1 LSB = 366.2 µV; half an LSB = 183.1 µV. This is an error comparison scale only; **14-bit ENOB or absolute accuracy has not been demonstrated.** Full-chain noise analysis was not completed: ngspice 42 with KLU did not support `.noise`, and manufacturer macro-models failed to converge using SPARSE. No noise or ENOB figure is presented as a simulation result.

Using STM32G474 as a representative G4 device, its native ADC resolution is 12 bits, with hardware oversampling available to increase output resolution. Under ideal uncorrelated-noise conditions, 16× oversampling can improve noise-equivalent resolution by two bits. This does not imply corresponding improvements in INL, reference noise, excitation drift, distortion or actual ENOB. LVDT processing must preserve carrier phase for synchronous demodulation before applying position-bandwidth averaging; averaging across different carrier phases can alter the signal.

Actual 1.5 V and 3 V reference IC characteristics, output impedance, supply ripple, ADC noise/DNL/INL, clock jitter, component tolerances and PCB parasitics are not included. For THS4551 attenuation, refer to datasheet Section 10.1.6 for compensation. Closed-loop AC response and the specified transient cases were evaluated, but loop phase margin and PCB parasitics were not analysed. Feedback capacitor footprints across both RF resistors and a differential input compensation capacitor can be considered for hardware evaluation.

## Adjusting parameters and reproducing results

- Excitation: modify `.param Fexc / ExcPk`.
- Static position: modify `Xpos`.
- Moving core: modify `Xamp / Fmove`.
- Windings: modify parameters and L(x) functions in `Moving_LVDT.lib`.

If the maximum secondary amplitude changes, recalculate the FDA attenuation using:

$$
\frac{R_{FFDA}}{R_{GIN}}\leq\frac{2(1.5-V_{margin})}{V_{filter,pk}}
$$

Here, the approximately 0.25 V margin per ADC pin and a 4.54 Vpk filter output correspond to a nominal gain of approximately 0.55.

The primary is driven by an **ideal 10 Vpk source**, not the separate Class AB excitation model. Receiver ICs use manufacturer macro-models rather than ideal amplifiers. References and supplies are ideal sources in this study.

Stored CSV files specify their resampling interval and do not contain every solver time point. Executed netlists and logs are located in `verification/executed_ngspice/`. Only ngspice syntax/path conversions and numerical convergence settings were applied; the three original manufacturer model files remain unchanged. SHA-256 checksums are recorded in `MODEL_SOURCES.json`.

With a KLU/XSPICE-enabled ngspice installation, rerun the static case using:

```bash
python tools/simulate_ngspice.py Receiver_Static
```

If required, specify the XSPICE module directory with `--cm-dir /path/to/ngspice/modules`. After running all seven cases, regenerate plots using:

```bash
python tools/plot_results.py
python tools/plot_adc.py
```

The plotting scripts require NumPy, Matplotlib and Pillow.

## Technical references

- [TI INA821 datasheet](https://www.ti.com/lit/ds/symlink/ina821.pdf); [manufacturer model SBOMAQ6B](https://www.ti.com/lit/zip/sbomaq6), Final 1.1, 07DEC2022.
- [TI OPA192 datasheet](https://www.ti.com/lit/ds/symlink/opa192.pdf); [manufacturer model SBOM862F](https://www.ti.com/lit/zip/sbom862), Final 1.7, 26AUG2022.
- [TI THS4551 datasheet](https://www.ti.com/lit/ds/symlink/ths4551.pdf), Section 10.1.5 (PD) and Section 10.1.6 (attenuator compensation); [manufacturer model SBOMB92B](https://www.ti.com/lit/zip/sbomb92), Rev A, 06-10-2021.
- [ST STM32G474 datasheet](https://www.st.com/resource/en/datasheet/stm32g474re.pdf), ADC operating conditions, input range, common-mode and typical sampling capacitance. STM32G474 was used as a representative G4 device because the exact board variant was unspecified in the original study.
- [TE LVDT tutorial](https://www.te.com/en/products/sensors/position-sensors/resources/lvdt-tutorial.html); [ADI LVDT principles](https://www.analog.com/en/resources/analog-dialogue/articles/linear-variable-differential-transformers.html). Used for physical structure reference only, not for sensor model parameter identification.
- [ADI LTspice netlist reference](https://analogdevicesinc.github.io/ltspice-reference/ai_ref/SPICE-SYNTAX-REFERENCE.html); [ngspice 42 manual](https://ngspice.sourceforge.io/docs/ngspice-42-manual.pdf).
