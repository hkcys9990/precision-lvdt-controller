from pathlib import Path
import sys,json,shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent.parent
DEST=ROOT
RUN=ROOT/'ngspice_runs';OUT=DEST/'results'
from spice_raw import read_ascii_raw
l=read_ascii_raw(RUN/'ADC_Driver_Load.raw')
u=read_ascii_raw(RUN/'ADC_Driver_Unloaded.raw')
def vd(d):return d['v(adc_p)']-d['v(adc_n)']
def get(d,key,t):return np.interp(t,d['time'],d[key])
ta=.5e-6+np.arange(39)/320e3+1e-9+294.117647e-9-2e-9
ta=ta[(ta>10e-6)&(ta<120e-6)]
yp=np.interp(ta,l['time'],vd(l));yb=np.interp(ta,u['time'],vd(u))
yh=get(l,'v(hold_p)',ta)-get(l,'v(hold_n)',ta)
err=yp-yb;tracking=yh-yp
lagres=yh-np.interp(ta-5e-9,u['time'],vd(u))
meta={'scope':'standalone THS4551 driver only, driven by a stiff 4.54 Vpk 10 kHz source; not the entire LVDT chain with switching ADC',
 'sampling_model':'5pF per input, assumed Ron=1k, reset-to-VCM stress; not a transistor-level STM32 SAR model',
 'sample_rate_sps':320000,'acquisition_time_s':294.117647e-9,
 'measured_samples':len(ta),'measurement':'2ns before acquisition pulse starts falling, samples after 10us',
 'max_pin_differential_error_relative_unloaded_V':float(np.max(abs(err))),
 'max_hold_minus_pin_difference_V':float(np.max(abs(tracking))),
 'max_hold_difference_after_5ns_aperture_delay_V':float(np.max(abs(lagres))),
 'differential_14bit_LSB_V':6/16384,'half_14bit_LSB_V':3/16384,
 'note':'Ron*Cs=5ns causes deterministic tracking lag. It is not white noise or ENOB. All references ideal; no ADC conversion errors modeled.'}
metrics=json.loads((OUT/'metrics.json').read_text());metrics['ADC_driver_loading_fixture']=meta
(OUT/'metrics.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False)+'\n')
np.savetxt(OUT/'ADC_driver_end_acquisition.csv',np.column_stack([ta,yp,yb,yh,err,tracking,lagres]),delimiter=',',header='time_s,loaded_pin_diff_V,unloaded_diff_V,hold_diff_V,pin_kickback_error_V,hold_minus_pin_V,hold_residual_after_5ns_delay_V',comments='',fmt='%.12g')
t=np.arange(0,120e-6,.1e-6)
np.savetxt(OUT/'ADC_driver_waveforms_0p1us.csv',np.column_stack([t]+[get(l,k,t) for k in ['v(filt_out)','v(adc_p)','v(adc_n)','v(hold_p)','v(hold_n)','v(track)']]),delimiter=',',header='time_s,driver_input_V,ADC_P_V,ADC_N_V,HOLD_P_V,HOLD_N_V,TRACK_V',comments='',fmt='%.12g')

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.grid':True,'grid.alpha':.2,'axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(2,2,figsize=(12,8),layout='constrained')
fig.suptitle('ADC driver loading fixture | real THS4551 macro, approximate sample-and-hold load',fontsize=14,fontweight='bold')
ax=axs[0,0];ax.plot(l['time']*1e6,l['v(adc_p)'],label='ADC_P',color='#2463c3');ax.plot(l['time']*1e6,l['v(adc_n)'],label='ADC_N',color='#d74d48')
ax.axhline(0,color='grey',lw=.6);ax.axhline(3,color='grey',lw=.6)
ax.set(title='Driver output with switched 5 pF / input',xlabel='Time (us)',ylabel='Voltage (V)',xlim=(10,110),ylim=(-.1,3.1));ax.legend(ncols=2)
ax=axs[0,1];ax.plot(ta*1e6,err*1e6,'o-',ms=3,color='#2463c3')
for level in [-3e6/16384,3e6/16384]:ax.axhline(level,color='#d74d48',lw=1,ls='--')
ax.set(title='End-acquisition pin disturbance vs unloaded driver',xlabel='Sample time (us)',ylabel='Differential error (uV)',ylim=(-220,220))
ax.text(.03,.92,f'Max: {np.max(abs(err))*1e6:.1f} uV\nDashed: +/-183 uV (half a 14-bit differential LSB)',transform=ax.transAxes,va='top',fontsize=9)
ax=axs[1,0];ax.plot(ta*1e6,tracking*1e6,'o-',ms=3,label='Hold - instantaneous pin',color='#7551bb');ax.plot(ta*1e6,lagres*1e6,'o-',ms=3,label='Hold - baseline delayed 5 ns',color='#23886c')
ax.set(title='Separate deterministic tracking delay from settling',xlabel='Sample time (us)',ylabel='Differential error (uV)');ax.legend(fontsize=9)
k=int(np.argmax(abs(err)));end=ta[k];start=end-(1e-9+294.117647e-9-2e-9)
tt=np.linspace(start-15e-9,end+10e-9,1601)
ee=np.interp(tt,l['time'],vd(l))-np.interp(tt,u['time'],vd(u))
np.savetxt(OUT/'ADC_worst_acquisition.csv',np.column_stack([tt,tt-start,ee]),delimiter=',',header='time_s,time_from_track_rise_s,pin_error_V',comments='',fmt='%.12g')
ax=axs[1,1];ax.plot((tt-start)*1e9,ee*1e6,color='#2463c3');ax.axvline((end-start)*1e9,color='grey',ls=':',label='Measurement point')
for level in [-3e6/16384,3e6/16384]:ax.axhline(level,color='#d74d48',ls='--',lw=.8)
ax.set_yscale('symlog',linthresh=10);ax.set(title='Worst measured sample: output reservoir recovery',xlabel='Time from track pulse rise (ns)',ylabel='Pin differential error (uV)');ax.legend(fontsize=9)
fig.supxlabel('Standalone loading test. Assumed Ron=1 kohm; reset to 1.5 V. Does not model ADC noise, DNL/INL or establish 14-bit ENOB.',fontsize=9)
fig.savefig(OUT/'ADC_driver_loading.png',dpi=170);plt.close(fig)
print(json.dumps(meta,indent=2))
