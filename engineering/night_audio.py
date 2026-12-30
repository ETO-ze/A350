"""Original procedural workshop Foley, 48 kHz stereo.

Drive carriers are keyed to the robot's 100 Hz joint-speed envelopes.
Solenoid transients are keyed to simulated DO edges. This is authored
sound design for the film, not measured acoustic data or a control law.
"""
from pathlib import Path
import math,wave,csv,json
import numpy as np
from scipy.signal import butter,sosfilt
from a350.spec import ROOT

RATE=48000
FPS=25
STEP=RATE//FPS
DT=RATE//100
SET=ROOT/'simulation/data'


def noise(rng,n,a,b):
    raw=rng.standard_normal(n,dtype=np.float32)
    h=butter(2,[a,b],btype='bandpass',fs=RATE,output='sos')
    x=sosfilt(h.astype('f'),raw)
    return x/max(1.e-6,float(x.std()))


def level(x):
    w=np.abs(x)
    return dict(peak=round(float(w.max()),6),rms_dBFS=round(20.*math.log10(float(np.sqrt(np.mean(w*w)))+1.e-10),3))


def room(rng,st):
    # A low workstation fan and air supply, with independent sides, a
    # stable centre and extremely slow variation. No music or rain layer.
    for a in range(0,len(st),RATE*5):
        b=min(a+RATE*5,len(st))
        n=b-a
        t=np.arange(a,b,dtype=np.float64)/RATE
        avg=.86+.12*np.sin(.6*t)+.06*np.sin(2.1*t)
        centre=(.0012*np.sin(2*np.pi*99.99*t)+.00041*np.sin(2*np.pi*199.97*t+.71)
             +avg*(.001335*np.sin(2*np.pi*148.4*t+.32*np.sin(.83*t))+.00093*np.sin(2*np.pi*222.6*t)))
        centre+=avg*(.00445*noise(rng,n,42,264)+.00236*noise(rng,n,300,1490))
        for side in range(2):
            st[a:b,side]+=centre+.00265*noise(rng,n,70,550)+.00168*noise(rng,n,460,4280)+.00039*noise(rng,n,3380,9460)


def dual(x,pan):
    p=np.clip(pan,-.74,.74)*.49+.5
    return np.column_stack([x*np.sqrt(1-p),x*np.sqrt(p)]).astype(np.float32)


def whir(rng,q,st,centre):
    dx=np.abs(np.gradient(q.astype(float),.01,axis=0))
    assert dx.max()<200
    # Narrow, slightly modulated mesh tones over a wider moving noise band.
    # Interpolate speed before integration, preserving phase across frames.
    for j,(base,factor,drift,gain)in enumerate([(125,17,.63,.058),(108,19,.52,.062),
           (139,19,.84,.054),(155,20,.91,.042),(178,26,.64,.044),(160,16,.83,.042)]):
        ph=1.14*j
        rate=np.convolve(np.r_[np.repeat(dx[0,j],4),dx[:,j],np.repeat(dx[-1,j],4)],np.hanning(9)/4,mode='valid')
        for start in range(0,len(st),3*RATE):
            end=min(start+3*RATE,len(st));n=end-start
            clock=np.arange(start,end)/DT
            v=np.interp(clock,np.arange(len(rate)),rate)
            t=clock*.01
            amp=gain*(1.-np.exp(-v/5.4))**.75
            mod=np.sin(2*np.pi*drift*t+3.1*j)
            freq=base+factor*v+4.8*mod+1.6*np.sin(181*t)
            w=ph+np.cumsum(2*np.pi/RATE*freq);ph=w[-1]
            hum=(.46*np.sin(w)+.15*np.sin(2.008*w+.37)+.09*np.sin(3.01*w+.48*mod)
                 +.072*np.sin(5.04*w)+.049*np.sin(7.22*w)+.245*np.sin(.505*w+mod))
            body=.443*noise(rng,n,95+j*37,1190+j*119)+.138*noise(rng,n,1410,3630)
            signal=amp*(hum+body)*(.88+.1*np.sin(.062*w)+.07*mod)
            x=(.075*j)*np.interp(clock,np.arange(len(centre)),centre)+.053*mod
            st[start:end]+=dual(signal,x)


def pneumatics(rng,rows,st):
    events=[]
    def place(tau,mix,pan):
        t=int(round(RATE*tau))
        if t>=len(st) or t<0:return
        x=dual(mix[:len(st)-t],pan)
        st[t:t+len(x)]+=x
    def knock(t,gain,pan,pitch=1.,soft=1.,length=.28):
        n=round(length*RATE)
        u=np.arange(n)/RATE
        ring=np.zeros(n)
        for hz,strength,decay in [(185,.33,.036),(431,.48,.027),(874,.29,.064),(1312,.21,.071),
                                 (2371,.34,.028),(3494,.27,.049),(6123,.18,.024)]:
            ring+=strength*np.sin(2*np.pi*pitch*hz*u+rng.uniform(0.,2.8))*np.exp(-u/(decay*soft))
        seq=(ring+.58*noise(rng,n,480,8800)*np.exp(-u/.009)+.7*noise(rng,n,115,3800)*np.exp(-u/.003))
        place(t,gain*seq*(1-np.exp(-u/.00053)),pan)
    def breath(t,gain,pan,duration,lo,hi):
        n=round(RATE*duration);u=np.arange(n)/RATE
        y=noise(rng,n,lo,hi)+.28*noise(rng,n,220,670)
        g=(1.-np.exp(-u/.010))*np.exp(-3.95*u/duration)
        place(t,gain*g*y,pan)
    for i,r in enumerate(rows):
        if not i:continue
        p=rows[i-1];t=.01*i
        new,old=int(r['DO']),int(p['DO'])
        pan=-max(-.6,min(.6,float(r['Xw'])/535))
        if new!=old:
            field=new^old
            events.append([i,r['action'],old,new])
            if field&8:continue  # electronic light, no mechanical shutter
            knock(t+.003,.079,0.,1.77,.5)
            knock(t+.022,.045,.08,1.54,.40)
            if field&1:
                breath(t+.012,.076 if new else .043,pan,.267,1760,6910)
                knock(t+.044,.171 if not new else .127,pan,.819,.9)
                knock(t+.069,.071,pan,.847,.71)
            if field&2:
                breath(t+.010,.054 if new else .034,pan,.166,1523,5530)
                stop=i+1
                while stop+2<len(rows) and stop<i+45 and rows[stop]['jaw_mm']==p['jaw_mm']:stop+=1
                while stop+1<len(rows) and stop<i+45 and rows[stop+1]['jaw_mm']!=rows[stop]['jaw_mm']:stop+=1
                knock(.01*stop,.122 if new else .143,pan,1.19,.71)
            if field&4:
                breath(t+.008,.058 if new else .079,pan,.37 if new else .51,2600,8500)
        if r['action']!=p['action'] and r['action'] in ('unload','check_stand','take_up','touch','vent'):
            lab=r['action']
            gain,pit={'unload':(.101,.718),'check_stand':(.123,1.10),'take_up':(.061,1.42),
                      'touch':(.023,.4),'vent':(.035,.5)}[lab]
            knock(t,gain,pan,pit,.69)
    # Sustained sound of an ejector during vacuum.
    on=[j for j,r in enumerate(rows)if int(r['DO'])&4]
    if on:
        n=(on[-1]+1-on[0])*DT;u=np.arange(n)/RATE
        amp=.022*np.minimum(1.,np.minimum(u/.06,(u[-1]-u)/.035))
        place(on[0]*.01,amp*(noise(rng,n,1120,6450)+.13*np.sin(2*np.pi*2371.2*u)),-.18)
    return events


def mix(dst,ticks,full=False):
    rng=np.random.default_rng(350026)
    with (SET/'cycle.csv').open(encoding='utf-8-sig')as f:rows=list(csv.DictReader(f))
    assert len(rows)==10897
    q=np.array([[float(r['J'+str(j)])for j in range(1,7)]for r in rows])
    out=np.zeros((len(ticks)*STEP,2),dtype='f')
    room(rng,out)
    cuts=[0,*[i for i in range(1,len(ticks))if ticks[i]!=ticks[i-1]+4],len(ticks)]
    # Consolidate static opening, avoiding duplicated events on a held pose.
    live=[(a,b)for a,b in zip(cuts,cuts[1:])if b-a>1]
    events=[]
    if live:
        motion=np.zeros(((len(rows)+4)*DT,2),dtype='f')
        whir(rng,q,motion,np.array([float(r['Xw'])/350. for r in rows]))
        events=pneumatics(rng,rows,motion)
        for a,b in live:
            orig=ticks[a]*DT
            n=(b-a)*STEP
            v=motion[orig:orig+n].copy()
            # Short equal-power fades cut clicks without blending actions at edits.
            edge=min(RATE//22,n//2)
            fade=np.sin(np.linspace(0.,np.pi/2.,edge,dtype=np.float32))[:,None]
            v[:edge]*=fade
            v[-edge:]*=fade[::-1]
            out[a*STEP:b*STEP]+=v
        del motion
    # Reflections off bench, cabinet, glazing and ceiling.
    for gap,amplitude,crossed in [(.0091,.101,0),(.0158,.133,1),(.0388,.089,1),
                   (.0636,.063,0),(.0911,.047,1),(.126,.029,1),(.174,.020,0)]:
        n=int(RATE*gap)
        feed=out[:-n,::-1]if crossed else out[:-n]
        out[n:]+=amplitude*feed
    # The master has identical perspective and gain on all editions.
    out[:]=.894*np.tanh(out*2.97)
    for length,part in [(.38,out),(.52,out[::-1])]:
        n=round(length*RATE)
        part[:n]*=np.linspace(0.,1.,n,dtype='f')[:,None]
    result=level(out)
    assert np.isfinite(out).all()and result['peak']<.90
    dst.parent.mkdir(exist_ok=True,parents=True)
    with wave.open(str(dst),'wb')as w:
        w.setparams((2,2,RATE,len(out),'NONE','not compressed'))
        for start in range(0,len(out),RATE*3):
            w.writeframesraw((out[start:start+RATE*3]*32767).round().astype('<i2').tobytes())
    track=[[i,t,events[j][1]]for j,(t,*_)in enumerate(events)
        for a,b in live for i in [a+1+(t-ticks[a])//4]if ticks[a]<=t<ticks[a]+4*(b-a)]
    return dict(method='Synthesized laboratory ambience, servo whir and solenoids. No measured audio.',
           sample_rate=RATE,channels=2,samples_per_channel=len(out),motion_edits=len(live),
           cue_frame_tick_event=track,**result)
