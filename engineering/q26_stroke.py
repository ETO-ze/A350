"""Cold cartridge removal sweep. Tools are supported, main arm absent.

RFQ coordinates: +Y is physically down, +v/+Z is toward the vision mast.
Only passive shapes are checked. No contact spring travel or actual tool
release mechanism is modelled. This is a serviceability study, not a line
of software that can operate the changer.
"""
import math
from collections import Counter
from itertools import combinations
import numpy as np

from .q26 import BASE_X,STAGE_Y,TOP,LOW,KITS,DEST,fixture,bank
from .q26_path import (scene,category,base,stages,parking,w01,moved,PASS,SEL,CLEAR,CAPRISE)
from .q26_tail import HUB,PCB,ET1,ENTRY,CLAMP
from .q26_motion import save
from .geometry import (cyl,move,offset,rx,ry,rz,YP,I,props,bbox,sub,box,Assembly,XP,op,
                       BRepAlgoAPI_Common,HEAD,SOCKET,TAPS)
from .validation import bolt_check,state
from .wrist_parts import distance,common
from .export import writecsv

# Axial release on both ends, take the lead off the exposed saddle,
# finish the withdrawal, then remove the whole captive U towards -u.
PULL=np.array([(0.,0.,0.),(0.,0.,-12.),(0.,2.,-12.),(0.,2.,-36.),(CLEAR,2.,-36.)])
SCREW_OUT=23.
PIN_OUT=16.
REC=25.4
THICK=.001

def segment(b,u,v):
    return b+np.stack((np.minimum(u,v),np.maximum(u,v)))

def brick(b):
    return box(*b.T.ravel())

def gap(b,c):
    return float(np.linalg.norm(np.maximum(b[0]-c[1],c[0]-b[1]).clip(min=0.)))

def shaft(u,v,r,y0,y1):
    return move(cyl(r,y0,y1,u,-v),rx(-90.))

def clip(b,s):
    return np.min(np.minimum(b[1],s[1])-np.maximum(b[0],s[0]))>1.e-6

def cradle_bolts(k):
    """Check rest and parking axes on actual W01 in both possible positions."""
    from .station import plate_station
    a=Assembly()
    # Use full W01 and its neighbours. Ignore unrelated robot fastener rows.
    from .arm import base as base_arm
    base_arm(a)
    plate_station(a)
    p=a.items['W01']
    f=fixture()
    from .q26_path import bench_frame
    t=w01(k)@bench_frame(k)
    for i in f.items.values():i.T=t@i.T
    f.items['W01']=p
    rows=bolt_check(f,{'0':I})
    c,_=base()
    # Lower two seated clamps transfer from the slide to the stand.
    for n,m in parking(k).items():
        idx=int(n[-1])
        b=c.items[n]
        f.put(b.part,'0',w01(k)@m,n)
        d=next(r for r in c.screws if r['id']==n)
        f.screws.append({**d,'target':'rest-'+str(idx)})
    rows=bolt_check(f,{'0':I})
    assert len(rows)==10 and max(r['axis_delta_mm'] for r in rows)<1.e-5
    return rows

def station_skins(k):
    # Empty beds during maintenance. Both standard nests are included.
    # Arm is removed, W01E R350 position is out of scope.
    from .cassette import station
    from .geometry import offset
    a=station()
    inv=np.linalg.inv(w01(k))
    obs={n:move(i.part.solid,inv@i.T)for n,i in a.items.items()
         if i.group=='0'and not n.startswith(('T1-','T2-'))}
    assert 'W01'in obs and any(n.startswith('Nest-T1-')for n in obs)
    return obs

def band(g):
    return {n:bbox(b) for n,b in g.items()}

class Study:
    def __init__(self,k):
        self.k=k
        self.forms,self.fixed,self.slide,self.support=scene(k)
        self.work=station_skins(k)
        self.evidence=[]
        self.nearest=[]
        self.problems=[]
        self.stats=Counter()
        self.limit=0.
        self.bbs=band(self.forms|self.work|self.support)
        self.gaps={}
        self.touches=[]
        self.nos={'hose','lead','cap','capbolt'}
        self.max_ivol=0.

    def set(self,g):
        self.obj=g
        self.boxes=band(g)

    def static(self,tag,g):
        bs=band(g)
        for n,m in combinations(g,2):
            self.stats['static_pairs']+=1
            if clip(bs[n],bs[m]):
                self.intersect(g[n],g[m],n,m,tag)

    def intersect(self,x,y,u,v,mode):
        self.stats['common_'+mode]+=1
        vol=common(x,y)
        self.max_ivol=max(vol,self.max_ivol)
        if not np.isfinite(vol)or vol>THICK:
            z=(self.k,mode,u,v,round(vol,7))
            print('hit',z,flush=True)
            self.problems.append(z)
        return vol

    def probe(self,tag,n,s,skip=(),detail='',want=0.):
        a=bbox(s)
        candidates=[]
        narrow=0
        check=0
        for j,t in self.obj.items():
            if j in skip:continue
            check+=1
            b=self.boxes[j]
            d=gap(a,b)
            if d>want+1.e-6:continue
            if clip(a,b):
                self.intersect(s,t,n,j,tag)
                narrow+=1
            if want>0.:
                y=distance(s,t)
                candidates.append((y,j))
        self.stats['screened_pairs']+=check
        self.stats['tool_or_sweep_solids']+=1
        self.evidence.append([self.k,tag,n,detail,*a.ravel().round(5),check,narrow])
        if want:
            if candidates:
                y,j=min(candidates)
                self.nearest.append([self.k,tag,n,detail,j,round(y,6),'BRep' if y<want else 'lower'])
                return y
            self.nearest.append([self.k,tag,n,detail,'',want,'lower'])
            return want

    def tail(self):
        if self.k!='T1':return
        cat=lambda n:category('T1',n)
        g={n:t for n,t in self.forms.items() if cat(n)!='hose'}
        self.set(g|self.work)
        self.probe('button','J1',box(-4.,4.,163.0,190.,-83.4,-75.),detail='release space only',want=3.)
        # Check the envelope around the threaded collar when the arm-side
        # receptacle is absent. No M8 mate retention claim.
        self.probe('union','ET',cyl(10.,-90.,-70.,0.,48.5),('T1-M8-tail',),detail='D20 collar',want=4.)
        for n in ('Q26G.01','Q26G.02'):
            p=self.bbs[n]
            u,v=p.mean(0)[[0,2]]
            self.probe('drive',n,shaft(u,v,1.60,164.05,237.),[n],'AF1.5 long shaft',3.)
            self.probe('drive',n,shaft(u,v,5.,191.,258.),[n],'D10 handle',3.)
            self.probe('cap bolt',n,shaft(u,v,1.,148.75,162.+CAPRISE),[n])
            self.probe('cap head',n,shaft(u,v,1.9,162.,164.+CAPRISE),[n])
        # Cap groove opens on its -Y face and clears the liner under a
        # pure +Y translation. Sweep the side walls and roof separately.
        g={n:t for n,t in g.items()if cat(n)not in ('capbolt','cap')}
        self.set(g|self.work)
        for lo,hi in [(-10.2,-3.),(3.,10.2)]:
            self.probe('cap sides','Q26G',box(lo,hi,155.5,164.5+CAPRISE,CLAMP-5,CLAMP+5))
        self.probe('cap roof','Q26G',box(-3.,3.,HUB+3.,164.5+CAPRISE,CLAMP-5.,CLAMP+5.))
        # The half-cylinder is open in -Y. Every point of its half arc
        # remains at the same or larger distance from the liner axis.
        self.probe('cap out','Q26G',box(CLEAR-10.2,10.2,155.5+CAPRISE,164.5+CAPRISE,
                                       CLAMP-5.,CLAMP+5.),want=4.)
        lead={n:t for n,t in g.items()if cat(n)=='lead'}
        g={n:t for n,t in g.items()if cat(n)!='lead'}
        self.set(g|self.work)
        for j,(u,v)in enumerate(zip(PULL,PULL[1:])):
            for n,t in lead.items():
                b=self.bbs[n].copy()
                # Free PA housing extends 8 mm from the cable side. In
                # phase 0 only the part in the matched jack is excluded.
                skip=[]
                if n=='YP1':
                    b[1,2]=ENTRY+8.
                    if j==0:skip=['YJ1']
                spans=[b]
                if n=='ET':
                    # Partition the actual cable, keeping the empty interior of its U open.
                    spans=[]
                    for a,z in [(-158.,-107.6),(-107.6,-80.)]:
                        piece=op(BRepAlgoAPI_Common,t,box(-8.,8.,0.,170.,a,z))
                        spans.append(bbox(piece))
                    assert spans[1][0,1]>155.9
                for patch in spans:
                    h=segment(patch,u,v)
                    self.probe('ET'+str(j+1),n,brick(h),skip,'swept box')
        # Retain the registered contact length in the mated plug only.
        assert ENTRY+8.+PULL[1,2]<self.bbs['YJ1'][0,2]-.5

    def access(self):
        k=self.k
        g=moved(k,'free')
        self.set(g|self.work)
        rows=[]
        for j,(u,v)in enumerate(LOW+TOP):
            upper=j>1
            n=k+'-clamp'+str(j-1)if upper else k+'1.0'+str(j+1)
            z=1. if upper else -1.
            y0=84.8 if upper else 83.3
            letter='out +v' if upper else 'out -v'
            assert abs(self.bbs[n][1,1]-y0-3.)<1.e-5
            # 2.5 AF short key. Entire shaft, withdrawal, 64 degree handle
            # sector and indexing. Handle starts 48 mm clear of the head.
            self.probe('key',n,shaft(u,v,1.65,y0+3.,y0+61.+SCREW_OUT),[n],'AF2.5',5.)
            y,z0,z1=y0+48.,v-1.7*z,v+20.*z
            h=box(u-11.5,u+11.5,y,y0+61.+SCREW_OUT,min(z0,z1),max(z0,z1))
            self.probe('lever',n,h,[n],letter,4.)
            # The threaded portion in its own tapped receiver is excluded.
            # All free shank length runs centered inside existing bores.
            b=k+'-bush'+str(j-1)
            self.probe('head',n,shaft(u,v,HEAD[3]/2,y0,y0+3.+SCREW_OUT),[n],letter)
            self.probe('stem',n,shaft(u,v,1.5,71.9 if upper else 75.3,y0+SCREW_OUT),[n])
            rows.append(n)
        g={n:t for n,t in g.items() if n not in rows}
        self.set(g|self.work)
        for j,(u,v)in enumerate(TOP,1):
            n=k+'-bush'+str(j)
            self.probe('pull handle',n,shaft(u,v,3.5,92.,112.+PIN_OUT),[n],'M4 gripper D7',4.)
            self.probe('pull stem',n,shaft(u,v,2.,84.8,107.+PIN_OUT),[n])
            self.probe('dowel',n,shaft(u,v,2.995,72.3,83.3+PIN_OUT),[n],'D5.99')
            self.probe('lip',n,shaft(u,v,4.25,83.30,84.80+PIN_OUT),[n],'D8.5')
        self.set(self.fixed|self.work)
        # Stop at the face, never pass a gauge into the supplier part.
        self.probe('recovery',k,shaft(0.,0.,12.70,60.5,191.),(k+'-QC',),'D25.4 virtual keep-clear',3.)

    def sliding(self):
        k=self.k
        # A 1.5 mm low tab overhangs the outside rectangular blank.
        # Split at |u|=31.8 to bound the actual fillet and the lug.
        F=stages(k)
        for index,(u,v)in enumerate(zip(F,F[1:])):
            tag='move-'+str(index+1)
            self.set(self.fixed|self.work|self.support)
            for n,t in self.slide.items():
                bb=self.bbs[n]
                b=segment(bb,u,v)
                parts=[b]
                if index<=1 and n==k+'1':
                    a,c=bb.copy(),bb.copy()
                    if k=='T1': a[0,0]=-31.8;c[1,0]=-31.8
                    else:a[1,0]=31.8;c[0,0]=31.8
                    c[0,2]=3.90
                    parts=[segment(x,u,v)for x in(a,c)]
                    test=c.copy();test[0,2]=-25.;test[1,2]=3.9
                    v0=common(t,brick(test))
                    assert v0<1.e-7
                # Every rest cross-section is nested axially, shrinking
                # upwards. Bound vertical insertion using the lowest pose
                # with exact end solids, above the M4 foot bores.
                skip=[]
                if index==4:
                    assert bb[1,1]+v[1]<self.bbs['rest-1'][1,1]-12.
                    skip=PASS
                    for j in PASS:
                        if clip(b,self.boxes[j]):
                            self.intersect(move(t,offset(*v)),self.obj[j],n,j,'vertical')
                            self.stats['nested_post_sweeps']+=1
                for h in parts:self.probe(tag,n,brick(h),skip,'swept box')
            self.touches.append([k,index+1,*u.round(4),*v.round(4),round(float(np.linalg.norm(v-u)),5)])
        # Circles and slot fit after coincident seating, no blind assumption.
        for n,t in self.slide.items():
            if n in ('T2-B3','T2-B4','T23'):
                for j in PASS:
                    if clip(segment(self.bbs[n],F[-2],F[-1]),self.bbs[j]):
                        z=distance(move(t,offset(*F[-1])),self.support[j])
                        self.nearest.append([k,'rest',n,'full insertion',j,round(z,6),'BRep'])

    def test(self):
        self.static('seated',self.forms)
        self.static('parked',moved(self.k,'parked'))
        self.tail()
        self.access()
        self.sliding()
        return self

def main():
    DEST.mkdir(exist_ok=True,parents=True)
    axes=[]
    jobs=[]
    for k in KITS:
        job=Study(k).test()
        jobs.append(job)
        print(k,job.stats,len(job.problems),job.max_ivol,flush=True)
        for r in cradle_bolts(k):
            axes.append([k,*[r[n]for n in ('id','base','part','target','m','length','grip','engagement','receiving_hole','axis_delta_mm')]])
    assert not any(x.problems for x in jobs)
    def out(n,h,r):
        writecsv(DEST/(n+'.csv'),h.split(),r)
    out('RestFasteners','tool id base screw target M length grip engagement hole axis_mm',axes)
    out('MotionCold','tool segment x0 y0 v0 x1 y1 v1 length_mm',[x for j in jobs for x in j.touches])
    out('Envelopes','tool stage part note u_min y_min v_min u_max y_max v_max pairs BRep',[x for j in jobs for x in j.evidence])
    out('Access','tool stage part envelope obstacle gap_mm method',[x for j in jobs for x in j.nearest])
    save(DEST/'Cold.json',dict(checks={j.k:j.stats for j in jobs},
        maximum_common_mm3=max(j.max_ivol for j in jobs),report_threshold_mm3=THICK,
        lead_path=PULL.tolist(),screw_travel=SCREW_OUT,pin_travel=PIN_OUT,service_circle=REC,
        limits='Arm removed, isolated bench, loose hoses off, empty nests. No fluid or latch kinematics. Nominal rigid customer parts. Intended matched cavities, plate/post and groove fits treated separately.'))
    print('done',len(axes),flush=True)

if __name__=='__main__':main()
