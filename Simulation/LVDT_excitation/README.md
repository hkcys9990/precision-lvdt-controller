# LVDT Excitation Driver

## Run the simulation

1. Extract the entire folder.
2. Open `LVDT_ClassAB.asc` in LTspice (24.1.10 or compatible).
3. Click **Run**. No Python, scripts, external library installation or configuration changes are intended to be required. Keep all accompanying files in the same folder.

The default transient is 5 ms with a 50 ns maximum timestep. The plot settings select DAC/filter voltage, output voltage and load current. If plots do not load automatically, click the corresponding nodes or current probe. Open View > SPICE Error Log for Fourier/THD and output measurements. The preset view focuses on the final two carrier cycles; zoom to see the full transient.

## Configuration

- 10 kHz excitation; ideal 12-bit DAC, 3.0 V reference, 640 kS/s, 1.28 V peak about 1.5 V, 20 ns assumed transition.
- 200 ohm nominal resistive load, with 1 nH and 1 pF numerical fixtures. Edit their values directly for a different load.
- Physical circuit and component values retained from V6; based on Excitation.SchDoc, LVDT(4).pdf page 6. RP1000 assumed at 600 ohms. BCX53-16 model is a proxy for BCX53-10. Ideal supply and DAC model limitations apply.
- The intended output is approximately 20 Vpp, not a verified result.

Optional frequency response: replace the active `.tran` with `.ac dec 100 10 10Meg`; comment out transient-only `.four` and `.meas` directives. The DAC already has AC amplitude 1. Plot `V(OUT)/V(DAC)` or `V(FILTER_OUT)/V(DAC)`.

## Validation status

Static checks only: component placement and wiring are unchanged from V6; all bundled dependencies exist, and exactly one analysis command is active. Native LTspice execution and the preset plot have not been verified in the editing environment. Check convergence and numerical results locally before claiming performance or publishing. Review third-party model redistribution rights before making the repository public.
