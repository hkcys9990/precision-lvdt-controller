from pathlib import Path
import sys, json, csv, shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, FancyArrowPatch
from PIL import Image

ROOT=Path(__file__).resolve().parent.parent
DEST=ROOT
RUN=ROOT/'ngspice_runs'
OUT=DEST/'results'; OUT.mkdir(exist_ok=True)
from spice_raw import read_ascii_raw

def read_complex(path):
    header,body=Path(path).read_text().split('Values:\n',1)
    names=[s.split()[1].lower() for s in header.split('Variables:\n')[1].splitlines() if s.strip()]
    vals=[]
    for line in body.splitlines():
        if line.strip():
            a,b=line.split()[-1].split(',');vals.append(complex(float(a),float(b)))
    a=np.array(vals).reshape((-1,len(names)))
    return {n:a[:,i] for i,n in enumerate(names)}

def interp(d,key,t): return np.interp(t,d['time'],d[key])
def diff(d): return d['v(adc_p)']-d['v(adc_n)']
def phasor(t,y,f=1e4):
    X=np.column_stack([np.sin(2*np.pi*f*t),np.cos(2*np.pi*f*t),np.ones(len(t))])
    c=np.linalg.lstsq(X,y,rcond=None)[0]
    return complex(c[0],c[1]),float(c[2])
def range_(y):return [float(np.min(y)),float(np.max(y))]

static=read_ascii_raw(RUN/'Receiver_Static.raw')
negative=read_ascii_raw(RUN/'Receiver_Static_Negative.raw')
null=read_ascii_raw(RUN/'Receiver_Null.raw')
motion=read_ascii_raw(RUN/'Receiver_Moving_Core.raw')
ac=read_complex(RUN/'Receiver_AC.raw')

metrics={'execution_engine':'ngspice 42, PSpice compatibility, KLU',
 'native_LTspice_executed':False,'temperature_C':25,
 'ADC_VREF_V':3.,'ADC_VOCM_V':1.5,'driver_supply_V':3.3,
 'coil_parameters':'illustrative, not measured; see README',
 '14_bit_ENOB_verified':False,'noise_analysis_completed':False,
 'static_measurement_window_s':[.0005,.001],
 'motion_measurement_window_s':[.002,.012]}
for name,d,tmin in [('static_positive_5mm',static,.0005),('static_negative_5mm',negative,.0005),('static_null',null,.0005),('moving_4mm_100Hz',motion,.002)]:
    m=d['time']>=tmin
    r={key:range_(d[key][m]) for key in ['v(xcore)','v(exc)','v(sa)','v(sb)','v(ina_out)','v(filt_out)','v(adc_p)','v(adc_n)']}
    r['Vdiff_range_V']=range_(diff(d)[m])
    r['VCM_range_V']=range_((d['v(adc_p)'][m]+d['v(adc_n)'][m])/2)
    r['ADC_pins_in_0_to_3V']=bool(np.min(d['v(adc_p)'][m])>=0 and np.min(d['v(adc_n)'][m])>=0 and np.max(d['v(adc_p)'][m])<=3 and np.max(d['v(adc_n)'][m])<=3)
    r['rows']=len(d['time']);r['end_time_s']=float(d['time'][-1])
    metrics[name]=r

ts=np.arange(.0005,.001,1/3.2e6)
zref,off=phasor(ts,np.interp(ts,static['time'],diff(static)))
refunit=zref/abs(zref)
metrics['positive_full_stroke_carrier_fit']={'amplitude_Vpk':float(abs(zref)),'phase_deg_relative_sine_excitation':float(np.angle(zref,deg=True)),'DC_offset_V':off}

# An example digital synchronous detector, applied to saved continuous-time data.
# Exactly 32 equally spaced points per carrier cycle; no quantization or MCU noise.
td=np.arange(.002,.012,1/320e3)
N=(len(td)//32)*32;td=td[:N]
centres=td.reshape(-1,32).mean(axis=1)
def iq(y):
    a=(y*np.exp(-1j*2*np.pi*1e4*td)).reshape(-1,32).mean(axis=1)*2j
    return a
zm=iq(np.interp(td,motion['time'],diff(motion)))*np.conj(refunit)
za=iq(interp(motion,'v(sa)',td));zb=iq(interp(motion,'v(sb)',td))
xblock=4*np.sin(2*np.pi*100*centres)
demod=np.column_stack([centres,xblock,zm.real,zm.imag,abs(za),abs(zb)])
np.savetxt(OUT/'motion_synchronous_detector.csv',demod,delimiter=',',header='time_s,position_mm,signed_in_phase_Vpk,quadrature_Vpk,SA_amplitude_Vpk,SB_amplitude_Vpk',comments='',fmt='%.12g')
metrics['postprocessing']={'rate_sps':320000,'samples_per_carrier':32,'algorithm':'one-carrier sine/cosine projection, rotated to +5mm static phase; no ADC quantization','max_quadrature_Vpk':float(np.max(abs(zm.imag)))}

f=ac['frequency'].real
filt=ac['v(filt_out)']/ac['v(ina_out)']
fda=(ac['v(adc_p)']-ac['v(adc_n)'])/ac['v(filt_out)']
ina=ac['v(ina_out)']/(ac['v(ip)']-ac['v(in)'])
idx=int(np.argmin(abs(f-1e4)))
metrics['AC_10kHz']={key:{'gain':float(abs(v[idx])),'phase_deg':float(np.angle(v[idx],deg=True))} for key,v in [('INA',ina),('filter',filt),('FDA_plus_output_RC',fda)]}
np.savetxt(OUT/'AC_response.csv',np.column_stack([f,abs(ina),np.angle(ina,deg=True),abs(filt),np.angle(filt,deg=True),abs(fda),np.angle(fda,deg=True)]),delimiter=',',header='frequency_Hz,INA_gain,INA_phase_deg,filter_gain,filter_phase_deg,FDA_gain,FDA_phase_deg',comments='',fmt='%.12g')

# Validate positive definiteness of the actual assumed inductance matrix.
xx=np.linspace(-5,5,1001);mineig=[];m1=[];m2=[]
for x in xx:
    u=x/5;lp=.005*(1-.05*u*u);l1=.005*(1+.1*u);l2=.005*(1-.1*u)
    a=(.45+.2*u)*np.sqrt(lp*l1);b=(.45-.2*u)*np.sqrt(lp*l2);c=.15*np.sqrt(l1*l2)
    m1.append(a);m2.append(b);mineig.append(np.linalg.eigvalsh([[lp,a,b],[a,l1,c],[b,c,l2]])[0])
metrics['coil_L_matrix']={'min_eigenvalue_H':float(min(mineig)),'grid_points':1001,'stroke_mm':[-5,5]}
np.savetxt(OUT/'coil_coupling_vs_position.csv',np.column_stack([xx,m1,m2,mineig]),delimiter=',',header='position_mm,M_primary_secondary1_H,M_primary_secondary2_H,min_L_eigenvalue_H',comments='',fmt='%.12g')

# Portable processed data: each CSV states its resampling, no proprietary RAW parser needed.
def export(d,name,dt,tmin=0):
    t=np.arange(tmin,d['time'][-1]+dt/4,dt)
    keys=['v(xcore)','v(exc)','v(sa)','v(sb)','v(ina_out)','v(filt_out)','v(adc_p)','v(adc_n)']
    cols=[t]+[interp(d,k,t) for k in keys]
    cols += [cols[-2]-cols[-1],(cols[-2]+cols[-1])/2]
    np.savetxt(OUT/name,np.column_stack(cols),delimiter=',',header='time_s,position_mm,excitation_V,secondary1_V,secondary2_V,INA_out_V,filter_out_V,ADC_P_V,ADC_N_V,ADC_diff_V,ADC_common_mode_V',comments='',fmt='%.11g')
export(static,'static_positive_waveforms_0p5us.csv',.5e-6)
export(negative,'static_negative_waveforms_0p5us.csv',.5e-6)
export(null,'static_null_waveforms_0p5us.csv',.5e-6)
export(motion,'moving_waveforms_1us.csv',1e-6)

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.2,'axes.titleweight':'bold','figure.facecolor':'#f7f9fc','axes.facecolor':'white'})
blue='#2463c3';red='#d74d48';purple='#7551bb';green='#23886c';grey='#708196'
fig,axs=plt.subplots(3,2,figsize=(15,11),layout='constrained')
fig.suptitle('LVDT receiver simulation | 1.5 V common mode, 3.0 V ADC reference',fontsize=18,fontweight='bold')
ax=axs[0,0];m=motion['time']>=.002
ax.plot(motion['time'][m][::10]*1e3,motion['v(xcore)'][m][::10],color=purple,lw=2,label='Core position')
ax.set(xlabel='Time (ms)',ylabel='Position (mm)',title='A  Imposed core motion: +/-4 mm at 100 Hz',xlim=(2,12),ylim=(-5,5))
ax2=ax.twinx();ax2.grid(False)
ax2.plot(motion['time'][m][::10]*1e3,motion['v(xcoil.mps1_mh)'][m][::10],color=blue,lw=1.2,label='M(P,S1)')
ax2.plot(motion['time'][m][::10]*1e3,motion['v(xcoil.mps2_mh)'][m][::10],color=red,lw=1.2,label='M(P,S2)')
ax2.set_ylabel('Mutual inductance (mH)');ax2.legend(loc='upper right',fontsize=9)
ax=axs[0,1];ax.plot(centres*1e3,abs(za),color=blue,label='Secondary 1');ax.plot(centres*1e3,abs(zb),color=red,label='Secondary 2')
ax.set(xlabel='Time (ms)',ylabel='Carrier amplitude (Vpk)',title='B  Secondary amplitudes exchange as the core moves',xlim=(2,12));ax.legend()
ax=axs[1,0];z=(static['time']>=.0006)&(static['time']<=.0009)
ax.plot(static['time'][z]*1e6,static['v(ina_out)'][z],color=grey,label='INA821 output, G=1')
ax.plot(static['time'][z]*1e6,static['v(filt_out)'][z],color=purple,label='OPA192 LPF output')
ax.set(xlabel='Time (us)',ylabel='Voltage (V)',title='C  Bipolar stages at +5 mm, 10 Vpk excitation',xlim=(600,900),ylim=(-6,6));ax.legend(loc='upper right',fontsize=9)
ax=axs[1,1];ax.axhspan(0,3,color=green,alpha=.04);ax.axhline(1.5,color=grey,lw=.9,ls='--');ax.axhline(0,color=red,lw=.8);ax.axhline(3,color=red,lw=.8)
ax.plot(static['time'][z]*1e6,static['v(adc_p)'][z],color=blue,label='ADC_P')
ax.plot(static['time'][z]*1e6,static['v(adc_n)'][z],color=red,label='ADC_N')
ax.set(xlabel='Time (us)',ylabel='Voltage (V)',title='D  THS4551: differential gain 0.55, VOCM=1.5 V',xlim=(600,900),ylim=(-.15,3.15));ax.legend(loc='upper right',ncols=2,fontsize=9)
ax.text(.03,.03,'Pins: ~0.25...2.75 V | differential: ~+/-2.50 V',transform=ax.transAxes,fontsize=9,bbox=dict(facecolor='white',edgecolor='none',alpha=.9))
ax=axs[2,0];ax.plot(motion['time'][m][::3]*1e3,diff(motion)[m][::3],color=blue,lw=.7,alpha=.7,label='ADC_P - ADC_N')
ax.plot(centres*1e3,zm.real,color=red,lw=2,label='Signed synchronous amplitude')
ax.set(xlabel='Time (ms)',ylabel='Differential voltage (V)',title='E  Moving-core signal and example digital demodulation',xlim=(2,12),ylim=(-2.7,2.7));ax.legend(fontsize=9,loc='upper right')
ax=axs[2,1];ax.plot(xblock,zm.real,'o',ms=3,color=blue,label='In-phase (signed)');ax.plot(xblock,zm.imag,'o',ms=3,color=purple,label='Quadrature')
ax.set(xlabel='Prescribed position (mm)',ylabel='Demodulated amplitude (Vpk)',title='F  Position changes amplitude and polarity',xlim=(-4.5,4.5),ylim=(-2.6,2.6));ax.legend(fontsize=9)
fig.supxlabel('TI INA821 / OPA192 / THS4551 unmodified macros | ngspice 42 | Assumed linear magnetic model; no B-H hysteresis, ADC noise or ENOB validation',fontsize=9,color=grey)
fig.savefig(OUT/'receiver_results.png',dpi=170)

fig,ax=plt.subplots(1,2,figsize=(12,4.3),layout='constrained')
ax[0].semilogx(f,20*np.log10(abs(filt)),label='OPA192 filter',color=purple)
ax[0].semilogx(f,20*np.log10(abs(fda)),label='THS4551 + output RC',color=blue)
ax[0].axvline(1e4,ls='--',color=grey,lw=1);ax[0].axvline(49796.256,ls=':',color=grey,lw=1)
ax[0].set(title='Receiver stage small-signal gains',xlabel='Frequency (Hz)',ylabel='Gain (dB)',xlim=(100,1e7),ylim=(-80,10));ax[0].legend()
ax[1].semilogx(f,np.unwrap(np.angle(filt))*180/np.pi,color=purple,label='OPA192 filter')
ax[1].semilogx(f,np.unwrap(np.angle(fda))*180/np.pi,color=blue,label='THS4551 + output RC')
ax[1].set(title='Stage phase responses',xlabel='Frequency (Hz)',ylabel='Phase (degrees)',xlim=(100,1e7));ax[1].legend()
fig.supxlabel('AC sweep at fixed +5 mm. These are closed-loop responses, not loop-gain / phase-margin measurements.',fontsize=9)
fig.savefig(OUT/'receiver_AC_response.png',dpi=160);plt.close(fig)

# Scientific animation: the moving bar and geometry are illustrative, all plotted traces
# and displayed mutual inductances come from the completed SPICE motion run.
fig=plt.figure(figsize=(10.5,7.5),facecolor='#f7f9fc')
gs=fig.add_gridspec(3,1,height_ratios=[1.5,.65,1.1],hspace=.42,top=.89,bottom=.17)
axphys=fig.add_subplot(gs[0]);axpos=fig.add_subplot(gs[1]);axsig=fig.add_subplot(gs[2])
fig.suptitle('LVDT moving core -> real receiver models -> differential ADC input',fontsize=14,fontweight='bold',y=.965)
fig.text(.5,.92,'1.5 V common mode | 3.0 V ADC reference | 10 kHz excitation | physical motion: 100 Hz',ha='center',fontsize=10,color=grey)
axphys.set(xlim=(-4.8,4.8),ylim=(-1,1.3));axphys.set_axis_off()
axphys.add_patch(Rectangle((-4.15,-.55),8.3,1.1,fill=False,ec='#bac5d2',lw=2))
for xc,label,color in [(-2.1,'Secondary 2',red),(0,'Primary',grey),(2.1,'Secondary 1',blue)]:
    for q in np.linspace(xc-.57,xc+.57,9):axphys.add_patch(Ellipse((q,0),.23,1.35,fill=False,ec=color,lw=1.4,alpha=.75))
    axphys.text(xc,1.02,label,ha='center',color=color,fontweight='bold',fontsize=10)
bar=Rectangle((-2.1,-.18),4.2,.36,fc='#4d586a',ec='#263345',lw=1.5,zorder=10)
axphys.add_patch(bar)
arrow=FancyArrowPatch((-3,-.82),(3,-.82),arrowstyle='<->',mutation_scale=11,color=grey)
axphys.add_patch(arrow);position_text=axphys.text(0,-.9,'',ha='center',va='top',fontsize=11,color=purple)
m1text=axphys.text(3.6,.72,'',ha='center',fontsize=9,color=blue);m2text=axphys.text(-3.6,.72,'',ha='center',fontsize=9,color=red)
axpos.plot(motion['time'][m][::20]*1e3,motion['v(xcore)'][m][::20],color=purple,lw=2)
posmarker,=axpos.plot([],[],'o',color=purple,ms=7);timebar=axpos.axvline(2,color=grey,lw=1)
axpos.set(xlim=(2,12),ylim=(-4.8,4.8),ylabel='Core (mm)',xlabel='Physical time (ms)')
lp,=axsig.plot([],[],color=blue,lw=2,label='ADC_P');ln,=axsig.plot([],[],color=red,lw=2,label='ADC_N')
le,=axsig.plot([],[],color=grey,lw=1,ls=':',label='Excitation (scaled)')
axsig.axhline(1.5,color=grey,ls='--',lw=.8);axsig.axhline(0,color=red,lw=.6);axsig.axhline(3,color=red,lw=.6)
axsig.set(xlim=(-100,100),ylim=(-.1,3.1),xlabel='Time relative to animation cursor (us)',ylabel='ADC input (V)')
axsig.legend(loc='upper right',ncols=3,fontsize=9)
signedtext=axsig.text(.02,.95,'',va='top',transform=axsig.transAxes,fontsize=10,bbox=dict(facecolor='white',edgecolor='none',alpha=.88))
fig.text(.5,.035,'Geometry is illustrative. Motion changes the reciprocal L(x) matrix, including dM/dt.\nTI INA821 / OPA192 / THS4551 macros; ngspice 42. One 10 ms period shown in 4 s (400x slower).',ha='center',fontsize=9,color=grey)
frames=[]
for tc in np.linspace(.002,.012,80,endpoint=False):
    x=float(interp(motion,'v(xcore)',tc));bar.set_x(x*.375-2.1)
    position_text.set_text(f'Ferromagnetic core: x = {x:+.2f} mm')
    m1text.set_text(f'M(P,S1)\n{float(interp(motion,"v(xcoil.mps1_mh)",tc)):.3f} mH')
    m2text.set_text(f'M(P,S2)\n{float(interp(motion,"v(xcoil.mps2_mh)",tc)):.3f} mH')
    posmarker.set_data([tc*1e3],[x]);timebar.set_xdata([tc*1e3]*2)
    tw=np.linspace(tc-.0001,tc+.0001,900)
    lp.set_data((tw-tc)*1e6,interp(motion,'v(adc_p)',tw));ln.set_data((tw-tc)*1e6,interp(motion,'v(adc_n)',tw))
    le.set_data((tw-tc)*1e6,1.5+.7*interp(motion,'v(exc)',tw)/10)
    val=float(np.interp(tc,centres,zm.real));signedtext.set_text(f'Signed amplitude: {val:+.2f} Vpk')
    fig.canvas.draw()
    im=Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert('RGB')
    frames.append(im)
frames[0].save(OUT/'moving_core.gif',save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=False)

(OUT/'metrics.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(metrics,indent=2,ensure_ascii=False))
