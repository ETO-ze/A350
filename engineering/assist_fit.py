"""Unpowered fit, tooling and J45 compatibility for the S48 variant.

Reuse the stage-specific machine states, not the dressed stationary STEP.
All extraction tests assume controlled external support of every free body.
No statement about accessibility to an operator or safe holding capacity.
"""
from collections import Counter
from math import radians,cos,sin
import itertools
import numpy as np
from .assist_model import (D,build,armset,coordinates,REPLACED,EXTRA,STORE,AX,BZ,BY,ZC,
          AR,SEAT,STOP,service,axis,POSTS,PILOTS)
from .assist_sweep import sample,save
from .geometry import (op,BRepAlgoAPI_Common,HEAD,SOCKET,bbox,move,cyl,tube,path,join,box,offset,XP,rz,rx,ry)
from .j45_model import (model,work,parts,POSE,SET,pieces)
from .j45_check import (Audit,gap,brick,tip_path)
from .j45_infeed import infeed,resolve,SLIDE
from .export import export_step,writecsv
from .wrist_parts import common,distance
from .assist_load import n
from .assist_skin import RING


def alias(k):
    return k[:-1] if k in EXTRA else k


def addon(a):
    return {k:v for k,v in armset(a).items()if k not in EXTRA and v.stage not in ('L3s','F4s')}


def late(a):
    return {k for k,x in addon(a).items()if x.stage in ('H3d','H3e')or k.startswith('N4-')}


def skins(a):
    return {k for k in a.items if k.startswith(('K11','K12'))}


def host(a):
    b=work()
    for k in parts():
        if k not in a.items and k not in REPLACED:a.items[k]=b.items[k]
    return {alias(k):x for k,x in a.items.items()if alias(k)in parts() or
            k in addon(a)or k in skins(a)}


def physical(h,q,include=None):
    f=coordinates(q)
    return {k:move(i.part.solid,i.world(f))for k,i in h.items() if include is None or k in include}


class Rig(Audit):
    def __init__(self,a):
        self.model=a
        self.h=host(a)
        self.arm=[(k,v,self.h[k].part.color)for k,v in physical(self.h,POSE).items()]
        self.rig=pieces(model().items.values())
        self.g={k:g for k,g,_ in self.arm+self.rig}
        self.r={k for k,g,_ in self.rig}
        self.host={k:'H2s'for k in self.h}
        self.host.update(parts())
        self.b={k:bbox(g)for k,g in self.g.items()}
        self.path=[]
        self.fast=[]
        self.n=Counter()
        self.worst=0.
        self.fresh=set(self.h)-parts().keys()|set(REPLACED)
        assert len(self.h)+53==len(self.g)

    def static(self):
        close=[]
        for i,j in itertools.combinations(self.g,2):
            if i not in self.fresh and j not in self.fresh:continue
            self.n['pairs']+=1
            d=gap(self.b[i],self.b[j])
            if max(d)<-1.e-6:
                self.intersection(self.g[i],self.g[j],i,j,'static')
            if i in self.host and j in self.r and max(d)<8.:
                v=distance(self.g[i],self.g[j])
                if v<8.:
                    close.append([i,j,round(v,6)])
        assert sorted([i for i,j,d in close if d<.001])==['A21']
        return close

    def feeds(self):
        # H3 pre-attached parts shift with the upper arm. At all subsequent
        # feeds the gas spring and both positive stops are already in place.
        hits=[]
        shifted=skins(self.model)|{k for k,v in addon(self.model).items()if
            v.stage=='H2s'and not k.startswith('N4-')}
        shifted={alias(k)for k in shifted}
        initial=self.fresh-shifted-late(self.model)-set(REPLACED)
        self.bands={}
        for op,ids,fixed,bolts,hand,_ in infeed():
            added=initial if op=='H3'else self.fresh
            now=set(ids)|(shifted if op=='H3'else set())
            before=set(fixed)|added
            self.bands[op]=now|before|set(bolts)
            assert not now&before
            for i in sorted(now):
                b=self.b[i].copy()
                b[int(hand>0),0]+=hand*SLIDE
                for j in sorted(before):
                    if not {i,j}&self.fresh:continue
                    self.n['infeed_pairs']+=1
                    if max(gap(b,self.b[j]))>=-1.e-6:continue
                    try:
                        tests,x,d,low=resolve(self.g[i],self.g[j],SLIDE,hand,.5)
                        hits.append([op,i,j,hand,tests,n(x),n(d),n(low)])
                    except ValueError as e:
                        print(op,i,j,b,self.b[j],e,flush=True)
                        raise
        writecsv(D/'J45Infeed.csv','stage moving fixed sign samples closest_shift_mm min_sample_mm lower_mm'.split(),hits)
        return len(hits)

    def checks(self):
        close=self.static()
        writecsv(D/'J45Near.csv','device stand gap_mm'.split(),close)
        self.contacts()
        # In the legacy J45 stage all N4-* labels denote the fourth post.
        # Keep both S48 nuts as obstacles under unique names for this pass.
        def rename(prefix):
            for k in ('N4-U','N4-L'):
                u,v=(k,'S48/'+k)if prefix else ('S48/'+k,k)
                for mapping in (self.g,self.b,self.host):
                    mapping[v]=mapping.pop(u)
        rename(True)
        try:self.remove()
        finally:rename(False)
        hits=self.feeds()
        writecsv(D/'Removal.csv','piece step xmin ymin zmin xmax ymax zmax pairs common_checks'.split(),self.path)
        # Negative control. The installed cover must NOT be present during
        # N2 extraction. Record one witness against the real relieved tip.
        s=SET[0]
        p=self.model.items['S48-F']
        shell=move(p.part.solid,p.world(coordinates(POSE)))
        fail=common(next(tip_path(s,True)),shell)
        assert fail>1.
        report=dict(total=len(self.g),j45=len(self.r),variant=len(self.fresh),tests=dict(self.n),
             removals=len(self.path),rechecked_feeds=hits,worst_common_mm3=n(self.worst),
             premature_shroud_interference_mm3=n(fail))
        print('rig',report,flush=True)
        save('J45',report)
        return report

    def step(self):
        step=D/'STEP'/'S48-J45.step'
        rec=export_step([(self.h[k].name,v,c)for k,v,c in self.arm]+self.rig,step)
        assert rec[1]==rec[2]==len(self.g)
        return rec


def finger_gap(obstacle,ob,solid):
    t=bbox(solid)
    m=1.e4
    z=''
    trials=0
    for k in obstacle:
        low=float(np.linalg.norm(np.maximum(gap(t,ob[k][1]),0.)))
        if low>=m:continue
        if low>12. and m>=12.:
            m=low
            z=k
            continue
        d=distance(solid,ob[k][0])
        trials+=1
        if d<m:
            m=d
            z=k
        if d<1.e-6:
            v=common(solid,ob[k][0])
            if v>.0001:raise ValueError((k,'blocker',v))
    return (z,n(m),trials)


def bounds(g):
    return {k:(s,bbox(s)) for k,s in g.items()}


def sector(side):
    # Tool clearance proxy, not the vendor's locking instructions.
    # AF7 nut and thin head with an approach from the free end of each lug.
    ring=tube(6.55,4.12,-2.65,-.15)
    # The sector is a conservative envelope for a 6 mm wide handle swinging
    # ±30° about the stud. Limit the first section to avoid the pin socket.
    h=63.
    # y_max = tan(30) x + 3 / cos(30) for the handle.
    fin=path((4.15,-5.9),[(h,-40.),(h,40.),(4.15,5.9)],-2.65,-.15)
    # Total centre-to-tail reach (including corner swing) at most 51 mm.
    fin=op(BRepAlgoAPI_Common,fin,cyl(51.,-4.,0.))
    return move(join(ring,fin),rz(0. if side=='U'else -32.))


def service_spaces(r):
    a=r.model
    h=r.h
    base={k for k in parts('H3')if k in h}
    early=base|(r.fresh-{'A11','A21'}-late(a))
    hi=[k for k in late(a) if 'HI'in k]
    logs=[]
    for length in (165.5,168.,170.5):
        q=sample(service(length))
        F=coordinates(q)
        # The same nominal rigid rod geometry is for the sliding envelope.
        # At overlength the end positions follow their centres; no force implied.
        g=physical(h,q,early|set(STORE)|{'N4-U','N4-L'})
        bx=bounds(g)
        for name in ('GS-U','GS-L','GS-B','GS-R'):
            # A sweep towards +X is a conservative assembly/removal test.
            # At the socket, separate the actual shank from the thick ball.
            if name in ('GS-L','GS-U'):
                kk='S48-'+name[-1]
                # Simplified stud radius is constant. It is coaxial and has
                # 0.1 radial nominal clearance in the ear for the translation.
                cap,F0=name[-1],F[name[-1]]
                p=F0[:3,3]
                shapes=[move(cyl(2.,-18.5,145.),offset(*p)@XP)]
                b=bx[name][1].copy()
                b[0,0]=SEAT
                b[1,0]+=125.
                shapes.append(brick(b))
            else:
                b=bx[name][1].copy()
                b[1,0]+=125.
                shapes=[brick(b)]
            for j,s in enumerate(shapes):
                z=finger_gap(sorted(early),bx,s)
                logs.append([length,n(q[1]),'enter',name+'-'+str(j+1),*z])
        for side in ('L','U'):
            tool=move(sector(side),h['N4-'+side].world(F))
            z=finger_gap(sorted(g.keys()-{'N4-'+side}),bx,tool)
            logs.append([length,n(q[1]),'wrench','N4-'+side,*z])
    # At seventy degrees the upper stop's register, the rear washer/nut
    # and the axial AF10 socket approach from the two opposite sides.
    q=sample(70.)
    F=coordinates(q)
    g=physical(h,q,early|late(a))
    bx=bounds(g)
    far=set(g)-set(hi)
    T=a.items['P-HI'].world(F)
    for what,radius,z0,z1 in [('register',5.,-9.7,157.),('seat',8.,0.,165.),
                             ('rear',7.7,-155.,-10.),('drive',5.25,17.5,160.)]:
        solid=move(cyl(radius,z0,z1),T)
        obs=sorted(far-({'A11'}if what=='register'else set()))
        logs.append([n(axis(q[1])[0]),q[1],'stop',what,*finger_gap(obs,bx,solid)])
    writecsv(D/'Service.csv','centres_mm angle_deg step item nearest gap_mm checks'.split(),logs)
    print('service',len(logs),flush=True)


def main():
    rig=Rig(build())
    service_spaces(rig)
    rig.checks()
    print(rig.step(),flush=True)


if __name__=='__main__':main()
