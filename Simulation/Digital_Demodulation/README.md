# Digital demodulation behavioural model

## Run

```bash
python -m pip install -r requirements.txt
python demodulation.py
```

The script saves three PNG figures and `summary.txt` to `results/` without opening a GUI. It uses a fixed random seed and asserts correct static polarity and agreement of the ADC noise-processing stages with white-noise theory within 8%.

## Model assumptions

- 10 kHz carrier, 250 kS/s delivered ADC rate, 8x oversampling, 25 samples per carrier period.
- Uniform 2 MS/s raw sampling and exact arithmetic, not a verified STM32 conversion schedule.
- Linear sensor response, known positive-position calibration, 35-degree relative phase shift, 0.498 V peak full-scale differential secondary and 1 V peak primary reference at the ADC.
- Independent Gaussian noise of 753 uV RMS per raw ADC conversion; this represents total equivalent conversion noise including quantisation. No separate ideal quantiser is applied.
- Method A uses a separate symmetric two-secondary model (0.5 V peak at null, each winding changes by +/-50% at full stroke). It is an alternative wiring configuration, not a third simultaneous channel.
- The bandwidth sweep includes oversampling, signed one-cycle projection and moving averages of 2–5 taps. Fundamental amplitude is fitted against modulation frequency. The -3 dB crossing is interpolated from the sweep.
- Analogue noise, AFE transfer functions, EMI, sensor nonlinearities, ADC INL, real timing, fixed-point effects and hardware validation are excluded.

## Results

- [Signed position and excitation variation](results/signed_demodulation.png)
- [ADC random-noise processing gain](results/noise_processing_gain.png)
- [DSP-only bandwidth](results/dsp_bandwidth.png)
- [Numerical results](results/summary.txt)

This is a reproducible algorithm feasibility test, not measured electronics performance.
