"""Reproducible LVDT DSP behavioural model; not hardware measurement.
Run: python demodulation.py  (NumPy, Matplotlib required).
All voltages are equivalent differential ADC input voltages.
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

FC = 10_000
FS = 250_000
OSR = 8
N = FS // FC
RAW_FS = FS * OSR
FU = FC
M = 4
ASEC = 2.0 * 0.249  # full-scale signed secondary peak at ADC, V
APRIM = 1.0        # assumed primary-reference ADC peak, V
PHI = np.deg2rad(35)  # assumed relative receiver phase
SIGMA = 753e-6     # equivalent raw ADC noise; quantisation included
OUT = Path(__file__).resolve().parent / 'results'
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(20261208)
REF = np.exp(-2j * np.pi * np.arange(N) / N)


def acquire(v):
    """Uniform raw sampling, exact average of 8 samples, one-cycle projection."""
    delivered = v.reshape(-1, OSR).mean(axis=1)
    return 2 / N * (delivered.reshape(-1, N) @ REF)


def moving_average(x, taps=M):
    return np.convolve(x, np.ones(taps) / taps, mode='valid')


def ratio(zs, zp):
    if np.any(np.abs(zp) < 0.1):
        raise ValueError('Invalid primary reference')
    return zs * np.conj(zp) / np.abs(zp)**2


def timebase(seconds):
    blocks = round(seconds * FC)
    t = np.arange(blocks*N*OSR)/RAW_FS
    # End-of-window timestamps (one result is available per carrier period).
    ends = np.arange(1, blocks+1)/FU
    return t, ends


def channels(t, x, excitation=1.0, noise=False):
    p = APRIM * excitation * np.cos(2*np.pi*FC*t)
    s = ASEC * excitation * x * np.cos(2*np.pi*FC*t + PHI)
    if noise:
        s = s + rng.normal(0, SIGMA, t.size)
        p = p + rng.normal(0, SIGMA, t.size)
    return acquire(s), acquire(p)


# Positive full-scale calibration, independent of the test runs.
t, _ = timebase(.002)
zs, zp = channels(t, 1.0)
CAL = np.mean(ratio(zs, zp))
SEC_CAL = np.mean(zs)

def signed_fixed(zs):
    return np.real(zs / SEC_CAL)


def signed_ratio(zs, zp):
    return np.real(ratio(zs, zp) / CAL)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=160, bbox_inches='tight')
    plt.close(fig)


# Test 1: direction, amplitude variation, and two alternative algorithms.
t, ends = timebase(.1)
x = .8*np.sin(2*np.pi*20*t)
a = 1 + .15*np.sin(2*np.pi*13*t)
zs, zp = channels(t, x, a, noise=True)
# Alternative hardware wiring: separately measured secondary voltages.
# Symmetric linear winding model, A1/2 = 0.5 V at null, sensitivity k=0.5.
s1 = .5*a*(1+.5*x)*np.cos(2*np.pi*FC*t + PHI)
s2 = .5*a*(1-.5*x)*np.cos(2*np.pi*FC*t + PHI)
z1 = acquire(s1 + rng.normal(0,SIGMA,t.size))
z2 = acquire(s2 + rng.normal(0,SIGMA,t.size))
a1,a2 = np.abs(z1),np.abs(z2)
assert np.all(a1+a2 > .1)
x_a = 2*(a1-a2)/(a1+a2)
x_b = signed_ratio(zs,zp)
mag = np.abs(zs/SEC_CAL)
x_fixed = signed_fixed(zs)
fig, ax = plt.subplots(figsize=(9,4.5))
ax.plot(t[::200]*1e3,x[::200],color='black',lw=2,label='True signed position')
ax.plot(ends*1e3,mag,'--',label='Magnitude only (loses sign)')
ax.plot(ends*1e3,x_fixed,':',label='Fixed phase, no ratio')
ax.plot(ends*1e3,x_a,label='A: secondary difference/sum',lw=1.3)
ax.plot(ends*1e3,x_b,'--',label='B: phase-corrected primary ratio',lw=1.4)
ax.set(xlabel='Time (ms)',ylabel='Normalised electrical position',title='Signed demodulation with ±15% excitation variation')
ax.grid(alpha=.25); ax.legend(loc='lower left',fontsize=8,ncol=2)
save(fig,'signed_demodulation.png')
# Sign check on static inputs (avoids zero-crossing time-alignment ambiguity).
for pos in [-1,-.5,0,.5,1]:
    ts,_=timebase(.002); s,p=channels(ts,pos,1.0)
    assert np.max(np.abs(signed_ratio(s,p)-pos)) < 1e-10
    assert np.max(np.abs(signed_fixed(s)-pos)) < 1e-10

# Test 2: fixed input, independent noise sources on both ADC channels.
# Report RMS noise at each stage on the common secondary ADC amplitude scale.
# Fixed-reference projection is the baseline used in the analytical budget.
t, ends = timebase(1.0)
noise = rng.normal(0,SIGMA,t.size)
raw = np.std(noise)
oversampled = np.std(noise.reshape(-1,OSR).mean(axis=1))
# Normalise the projection for the small carrier attenuation of the 8-sample average.
# SEC_CAL also rotates by the actual sample phase; both are known from calibration.
projected = np.real(acquire(noise) * ASEC / SEC_CAL)
projection = np.std(projected)
filtered = np.std(moving_average(projected))
ratio_noise = []
for pos in [0.,.5,1.]:
    s,p = channels(t,pos,noise=True)
    ratio_noise.append(np.std(moving_average(signed_ratio(s,p))*ASEC))
expected = np.array([SIGMA,SIGMA/np.sqrt(OSR),SIGMA*np.sqrt(2/(OSR*N)),SIGMA*np.sqrt(2/(OSR*N*M))])*1e6
observed = np.array([raw,oversampled,projection,filtered])*1e6
assert np.all(np.abs(observed/expected-1)<.08)
fig, ax = plt.subplots(figsize=(8,4.5))
idx=np.arange(4)
ax.bar(idx-.18,expected,.36,label='White-noise theory')
ax.bar(idx+.18,observed,.36,label='Python simulation')
ax.set_yscale('log'); ax.set_xticks(idx,['Raw ADC','8x average','25-point I/Q','4-tap MA'])
ax.set(ylabel='RMS noise (µV, log scale)',title='ADC random-noise processing gain')
ax.grid(axis='y',alpha=.25); ax.legend()
for i,v in enumerate(observed): ax.text(i+.18,v*1.08,f'{v:.1f}',ha='center',fontsize=9)
save(fig,'noise_processing_gain.png')

# Test 3: sweep signed amplitude modulation, fit fundamental at output.
# Includes actual one-cycle projection and oversampling; excludes analogue circuit.
frequencies=np.unique(np.r_[np.geomspace(30,4000,65),1000.])
responses={m:[] for m in [2,3,4,5]}
phases={m:[] for m in responses}
for f in frequencies:
    t,ends=timebase(max(.025,8/f))
    s,p=channels(t,.7*np.cos(2*np.pi*f*t))
    result=signed_ratio(s,p)
    for taps in responses:
        y=moving_average(result,taps)
        tt=ends[taps-1:]
        basis=np.column_stack([np.cos(2*np.pi*f*tt),np.sin(2*np.pi*f*tt),np.ones(tt.size)])
        c=np.linalg.lstsq(basis,y,rcond=None)[0]
        responses[taps].append(20*np.log10(np.hypot(c[0],c[1])/.7))
        phases[taps].append(np.angle(c[0]-1j*c[1]))
fig,ax=plt.subplots(figsize=(8,4.5))
for taps,db in responses.items(): ax.semilogx(frequencies,db,label=f'{taps}-tap MA')
ax.axhline(-3.0103,color='gray',ls='--',lw=1); ax.axvline(1000,color='gray',ls=':',lw=1)
ax.set(xlabel='Electrical modulation frequency (Hz)',ylabel='Gain (dB)',title='DSP-only amplitude response',ylim=(-25,1))
ax.grid(which='both',alpha=.25); ax.legend()
save(fig,'dsp_bandwidth.png')

# Write numerical results for independent inspection.
lines=['LVDT DSP simulation (not measured hardware)',f'Raw ADC noise: {raw*1e6:.2f} uV RMS',f'8x average: {oversampled*1e6:.2f} uV RMS',f'25-point signed projection: {projection*1e6:.2f} uV RMS',f'4-tap MA: {filtered*1e6:.2f} uV RMS']
for pos,v in zip([0,.5,1],ratio_noise): lines.append(f'Primary ratio at x={pos:g}: {v*1e6:.2f} uV RMS (secondary ADC-equivalent)')
for m,db in responses.items():
    db=np.asarray(db); j=np.where(db<=-3.0103)[0][0]; cutoff=np.interp(-3.0103,db[j-1:j+1][::-1],frequencies[j-1:j+1][::-1]); i=np.where(frequencies==1000)[0][0]
    lines.append(f'{m}-tap DSP: -3 dB ~{cutoff:.0f} Hz, gain at 1 kHz {db[i]:.2f} dB')
lines.append('Static signed direction tests: PASS')
lines.append('White-noise processing-gain checks: PASS (within 8% of theory)')
(OUT/'summary.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('\n'.join(lines))
