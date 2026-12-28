"""Derive installed location views and head-side separation views for C6 bins."""
from .screw_render import Cache,camera,unit,TMP
from .screw_groups import grouped,Station,rows
import json,re,sys,time
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from PIL import Image

RED='C42136';GOLD='D5A04D';BASE='CFD9DD';TARGET='879FAE';PALE='E3E9EA';PCB='569889'
DIR=TMP/'views'
def scene(b,cache):
    parts={};focus=set()
    def add(name,color=BASE,anchor=False):
        if name not in cache.geo:raise KeyError((b.code,name))
        parts[name]=color
        if anchor:focus.add(name)
    def arm(k):
        loc={'K16':'17/K16Y','K19':'14/K19Y','K17-2':'11/K17Y'}
        if k in loc:return loc[k]
        return armrefs[k]
    def ref(k):
        if k=='R01':return '04/R01-V'
        return boxrefs[k]
    armrefs={s.split('_',1)[0][3:]:s for s in cache.names if s.startswith('01/')}
    boxrefs={s.split('_',1)[0][9:]:s for s in cache.names if s.startswith('04/Patch-')}
    for t in b.screws:
        k=t.ref;g=t.group;op=t.op
        if g=='ARM':
            add(arm(t.target),TARGET)
            add(arm(t.start),GOLD if t.base=='PN3'else BASE,True)
            for spacer in {'OP-H3':['A12'],'OP-H4':['A22'],'OP-R3':['A33'],'OP-F4':['A51'],
                           'OP-V7':['V06-'+str(i)for i in range(1,5)]}.get(op,[]):add(arm(spacer),GOLD)
            if t.base=='K16Y':add(arm('K15'),PALE)
            if t.base=='K18':add(arm(t.start.replace('K18','K17')),PALE)
            if t.base=='K14':add(arm(t.start.replace('K14','K13')),PALE)
            if t.base=='V08':add(arm(t.start.replace('V08','V07')),PALE)
            if t.base=='K12':add(arm('K11'),PALE)
            if t.base=='Q62':add(arm('Q61'),PALE)
            if t.base=='PN3':
                add(arm('C62'),BASE,True);add(arm('C61'),PALE)
            if t.base=='T12':add(arm('T13-'+t.start[-1]),GOLD)
        elif g=='BOX':
            add(ref(t.target),TARGET)
            add(ref(t.start),PCB if 'PCB'in t.base else BASE,True)
            if t.base=='R01-V':
                add(ref('E01'),PALE)
                add(ref(t.target+'-riser'),GOLD)
            if t.base=='E22':
                side=t.start.split('-')[-1]
                add(ref('Lens-'+side),PALE)
                add(ref(t.target.replace('Nut','M3washer')),GOLD)
                add(ref('E11'if side=='S2'else'E12'),TARGET,True)
            if t.part=='N04':add(ref('R01'),PALE)
        elif g=='BASE':
            if op=='F-T':
                add('03/W30-F',PALE)
                for tag in ['-sleeve','-upper','-lower','-nut']:
                    add('03/'+k+tag,GOLD if tag in ('-upper','-lower')else TARGET,True)
                add('03/Top-'+('L'if t.seat[0]<0 else'R'),BASE)
            elif op=='F-S':
                add('03/W30-F',BASE,True);add(arm(t.target),TARGET)
            else:
                add(('04/'if t.base=='CP01'else'05/')+t.base,BASE,True)
                add('03/'+t.target,TARGET);add('03/'+k+'-face',GOLD)
        elif g in ('CP01','CP02'):
            pref='04/'if g=='CP01'else'05/'
            add(pref+g,PALE)
            item=k.rsplit('-',1)[0]
            if item=='CA7':item='CA7-TE'
            if item=='CA3':item+='-'+str(int(k.rsplit('-',1)[1]))
            if item=='CA3L':item='CA3-L'+str(int(k.rsplit('-',1)[1]))
            if t.part in ('CA4','CA7'):add('05/'+t.target,TARGET)
            if item.startswith('FL'):
                add('05/'+item+'-B',BASE,True)
                add(t.step,RED)
                continue
            if item in ('TL','TU'):add('05/CA5-'+item,TARGET)
            if item.startswith('TV'):add('05/CA6-'+item,TARGET)
            if item=='R01-V':
                for i in range(4):add('04/CR7-'+str(i+1),GOLD)
            if item=='MAN':add('05/CA1-1',TARGET)
            if item.startswith('EJ'):add('05/CA2-'+('1'if item=='EJ3'else'2'),TARGET)
            add(pref+item,BASE,True)
        elif g=='PASS':
            port=k.split('-')[1]
            if k.startswith('H-'):
                for side in ['N','S']:add('08/Guide-'+port+'-'+side,BASE,True)
            else:
                add('08/'+port+'-keeper-1',BASE,True)
                if '-L'in k:add('08/'+port+'-keeper-2',PALE,True)
            if t.target=='W30-F':add('03/W30-F',TARGET)
            add('08/'+k+'-face',GOLD)
        elif g in ('Y11','Y12','Y22'):
            pref=t.step[:3]
            add(pref+{'Y11':'K17Y','Y12':'K19Y','Y22':'K16Y'}[g],TARGET)
            add(pref+t.start,BASE,True)
            add(pref+t.target,TARGET)
            add(pref+k.replace('-M3-','-W3-'),GOLD)
        else:raise ValueError(t.ref)
        add(t.step,RED)
    assert focus and len(parts)>len(b.screws)
    return parts,sorted(focus)

def take_off_lids(cache):
    # CP01 positive face Y=25. The nominal CD profile has a 58..60 mm cap.
    # Remove only facets belonging wholly to the top skin in drawing views.
    for n in range(81,91):
        key='04/C'+str(n)
        j,v,f=cache.geo[key]
        keep=np.any(v[f,1]>-33.+.0001,axis=1)
        assert not np.all(keep)and np.any(keep)
        cache.geo[key]=j,v,np.ascontiguousarray(f[keep])

def frame(cache,b,Q,focus,aspect,move=None,margin=1.18,context=1.):
    # Fit the selected screws. Large plates are allowed to run off the page.
    cap=np.array([t.seat+t.axis*t.m for t in b.screws])
    lo=(cap@Q[:2].T).min(axis=0);hi=(cap@Q[:2].T).max(axis=0)
    radius=b.first.af*.93
    if move:
        points=np.vstack([p+move[t.step]for p,t in zip(cap,b.screws)])@Q[:2].T
        hi=np.maximum(hi,points.max(axis=0));lo=np.minimum(lo,points.min(axis=0))
    lo-=radius;hi+=radius
    mid=(lo+hi)/2;ext=np.array([aspect,1.])
    def wide(a,b):return max((b-a)/ext)
    need=max(wide(lo,hi),22.,radius*5)
    v=cache.points(focus)@Q[:2].T
    al=np.minimum(lo,v.min(axis=0));ar=np.maximum(hi,v.max(axis=0))
    use=min(need*1.64,wide(al,ar))
    span=max(need,need*.52+.48*use)
    aim=(al+ar)*.5
    size=span*ext
    centre=np.clip(aim,hi-size/2,lo+size/2)
    center=.7*centre+.3*mid
    return center,size[0]*margin*context

def explode(cache,b):
    return {t.step: t.axis*(t.L+(62 if t.op=='CP-D'else max(4,.22*t.L))) for t in b.screws}
def available(cache,b,normal=None):
    return cache.coverage(b.ids)
def one(cache,b,trial=False):
    parts,focus=scene(b,cache)
    Q=camera(b.n)
    main=np.array([1664,1104])if not trial else np.array([832,552])
    alt=np.array([1260,800])if not trial else np.array([630,400])
    field=frame(cache,b,Q,focus,main[0]/main[1],margin=1.24)
    image=cache.render(*main,parts,Q=Q,field=field)
    counts=available(cache,b)
    pos=[[float(v[0]/main[0]),float(v[1]/main[1])]for v in cache.project([t.seat for t in b.screws])]
    for p in pos:assert min(p)>.01 and max(p)<.99,(b.code,p)
    dlt=explode(cache,b)
    # Prefer an oblique view with every selected head visible.
    best=-1
    for tilt,pan in [(.575,-.615),(.38,.76),(-.765,-.53),(-.44,.72),(.7,-.21),(-.13,-.54),(.09,-.07),(-.035,.035)]:
        Q2=camera(b.n,tilt,pan)
        side=frame(cache,b,Q2,focus,alt[0]/alt[1],dlt,margin=1.21,context=1.04)
        im=cache.render(*alt,parts,Q=Q2,field=side,move=dlt)
        cov=available(cache,b)
        score=min(cov.values())
        if score>best:best=score;other=(im,cov,[tilt,pan])
        if score>max(5.,(b.first.af*alt[0]/side[1])**2*.35):break
    view,no,lean=other
    if not trial:
        image.save(DIR/(b.code+'P.png'))
        view.save(DIR/(b.code+'I.png'))
    return dict(bin=b.code,op=b.op,sku=b.sku,focus=focus,instances=list(parts),positions=pos,
                right=np.round(Q[0],8).tolist(),up=np.round(-Q[1],8).tolist(),width_mm=round(field[1],6),
                coverage=counts,exploded=no,tilt=lean)
def main(sel=None,trial=False):
    DIR.mkdir(exist_ok=True,parents=True)
    cache=Cache();take_off_lids(cache);a=Station().run()
    cases=grouped(a)
    log=[];t=time.monotonic()
    for b in cases:
        if sel and b.code not in sel:continue
        v=one(cache,b,trial)
        log.append(v)
        if not min([*v['coverage'].values(),*v['exploded'].values()]):
            print('hidden',b.code,b.op,' '.join(k for k,n in v['coverage'].items()if n==0),'/',' '.join(k for k,n in v['exploded'].items()if n==0),flush=True)
        if b.index%10==0:print(b.code,b.op,round(time.monotonic()-t,2),flush=True)
    if not sel:
        (DIR/('trial.json'if trial else'main.json')).write_text(json.dumps(log,ensure_ascii=False,indent=1),encoding='utf8')
    else:print([(j['bin'],j['op'])for j in log])
if __name__=='__main__':main([s for s in sys.argv[1:] if not s.startswith('-')],'--trial'in sys.argv)
