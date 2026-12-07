# LVDT Excitation Driver

## Run the simulation

1. Extract the entire folder.
2. Open `LVDT_ClassAB.asc` in LTspice (24.1.10 or compatible).
3. Click **Run**. No Python, scripts, external library installation or configuration changes are intended to be required. Keep all accompanying files in the same folder.

The default transient is 5 ms with a 50 ns maximum timestep. The plot settings select DAC/filter voltage, output voltage and load current. If plots do not load automatically, click the corresponding nodes or current probe. Open View > SPICE Error Log for Fourier/THD and output measurements. The preset view focuses on the final two carrier cycles; zoom to see the full transient.

## Configuration

- 10 kHz excitation; ideal 12-bit DAC, 3.0 V reference, 640 kS/s, 1.28 V peak about 1.5 V, 20 ns assumed transition.
- 200 ohm nominal resistive load, with 1 nH and 1 pF numerical fixtures. Edit their values directly for a different load.

## Validation status

Static checks only: component placement and wiring are unchanged from V6; all bundled dependencies exist, and exactly one analysis command is active. Native LTspice execution and the preset plot have not been verified in the editing environment. Check convergence and numerical results locally before claiming performance or publishing. Review third-party model redistribution rights before making the repository public.
