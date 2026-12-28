"""Geometric tests for the J45 fit-up stand and its tool paths.

No power, pneumatic, harness or workpiece model in this stage. A held leg
is lowered vertically only after removing BOTH through-bolts and the spacer.
The removals below are rigid prescribed motions, with no real-world tolerances.
"""
import itertools
import json
from collections import Counter

import numpy as np
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.gp import gp_Pnt
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

from .geometry import op, move, box, bbox, cyl, HEAD, SOCKET, offset, props
from .wrist_parts import common, distance
from .j45_model import (D, SET, MOUNTS, BASE, SIZE, POSE, GROUPS, ROOT, DECK,
                        GAP, FOOT, HALF, xz, contour, model, work, job, parts, pieces,
                        located, board_holes, sha, ST, ARM)
from .j45_infeed import infeed
from .export import writecsv

DROP=7.
OUT=152.
UP=10.
BACK=390.
VOL=.0001
MARGIN=.000001


def gap(a,b):
    return np.maximum(b[0]-a[1],a[0]-b[1])


def brick(b):
    return box(*b.T.ravel())


def tip_path(s,slide):
    # Slices in the thin direction are identical apart from the N2 cheek.
    # Filling both bore holes can only increase the touched volume.
    spans=[(-3.5,3.5,0.,0.)]
    if s.axis==2:
        spans=[(-3.5,2.,0.,0.),(2.,3.5,-1.4,0.),(3.5,4.,-1.4,21.),(4.,7.5,3.4,21.)]
    for x0,x1,r,z0 in spans:
        points=contour(s,r,z0)
        if slide:
            x0+=min(s.hand*OUT,0.)
            x1+=max(s.hand*OUT,0.)
        else:
            # The span at each y is an interval. Moving vertically down
            # extends the lower boundary only.
            points[:2]=[(y,z-DROP)for y,z in points[:2]]
        yield move(xz(points,x0,x1),s.local@offset(z=s.seat-(DROP if slide else 0.)))


def contact(s,tip,arm,lip=False):
    # Test filled patches on the *actual drilled solids*. Separately require
    # no positive common volume. Coordinates use the arm rim tangent frame.
    if lip:
        points=[s.surface(4.,v,n) for v,n in ((-HALF,0.),(HALF,0.),(HALF,3.4),(-HALF,3.4))]
        expected=2*HALF*3.4
    else:
        w=2. if s.axis==2 else 3.5
        points=[s.surface(x,v) for x,v in ((-3.5,-HALF),(w,-HALF),(w,HALF),(-3.5,HALF))]
        expected=(w+3.5)*HALF*2
    polygon=BRepBuilderAPI_MakePolygon()
    for v in points:
        polygon.Add(gp_Pnt(*v))
    polygon.Close()
    face=BRepBuilderAPI_MakeFace(polygon.Wire()).Face()
    out=[]
    for shape in [arm,tip]:
        result=op(BRepAlgoAPI_Common,face,shape)
        p=GProp_GProps()
        BRepGProp.SurfaceProperties_s(result,p)
        out.append(round(float(p.Mass()),5))
    if max(abs(m-expected)for m in out)>.001:
        raise ValueError((s.id,lip,out,expected,'face not fully supported'))
    return [s.id,s.arm,'+X cheek'if lip else'tangent',round(expected,4),*out]


class Audit:
    def __init__(self):
        self.arm=pieces(job())
        self.rig=pieces(model().items.values())
        self.g={k:g for k,g,_ in self.arm+self.rig}
        self.r={k for k,g,_ in self.rig}
        self.host=parts()
        self.b={k:bbox(g)for k,g in self.g.items()}
        assert len(self.g)==len(self.arm)+len(self.rig)==296
        self.path=[]
        self.fast=[]
        self.n=Counter()
        self.worst=0.

    def broad(self,s,t):
        return max(gap(s,t)) < -MARGIN

    def intersection(self,a,b,i,j,kind):
        v=common(a,b)
        self.n[kind]+=1
        self.worst=max(self.worst,v)
        if v>VOL:
            raise ValueError((kind,i,j,v,'interference'))

    def static(self):
        close=[]
        for i,j in itertools.combinations(self.g,2):
            self.n['pairs']+=1
            d=gap(self.b[i],self.b[j])
            if max(d)<-MARGIN:
                self.intersection(self.g[i],self.g[j],i,j,'static')
            if i in self.host and i!='W01E' and j in self.r and max(d)<6:
                v=distance(self.g[i],self.g[j])
                if v<6:
                    close.append([i,j,round(v,6)])
        assert sorted([i for i,j,d in close if d<.001])==sorted(s.arm for s in SET)
        assert abs(next(d for i,j,d in close if i=='W22-4')-3.2)<1e-4
        return close

    def contacts(self):
        faces=[]
        for s in SET:
            for lip in ([False,True] if s.axis==2 else [False]):
                faces.append(contact(s,self.g[s.id+'-Tip'],self.g[s.arm],lip))
        return faces

    def sweep(self,key,kind,shape,obs):
        b=bbox(shape)
        n=0
        for j in sorted(obs):
            if self.broad(b,self.b[j]):
                n+=1
                self.intersection(shape,self.g[j],key,j,'removal')
        self.path.append([key,kind,*[round(float(k),5) for k in b.ravel()],len(obs),n])

    def remove(self):
        # Unloaded arm, no side rail or trays. Repeat independently against
        # the entire F4 and the other three stands still in place.
        assert 0<DROP<GAP
        for s in SET:
            whole={k for k in self.g if k.startswith(s.id+'-')}
            obs=self.g.keys()-whole
            shim=s.id+'-Shim'
            post=whole-{shim,s.id+'-Foot.03',s.id+'-Foot.04'}
            assert len(post)==7
            B=self.b[shim].copy()
            B[int(s.hand>0),0]+=s.hand*OUT
            self.sweep(shim,'pull',brick(B),obs|post)
            for slide in (False,True):
                for k in sorted(post):
                    if k.endswith('Tip'):
                        shapes=tip_path(s,slide)
                    else:
                        B=self.b[k].copy()
                        if slide:
                            B[:,2]-=DROP
                            B[int(s.hand>0),0]+=s.hand*OUT
                        else:
                            B[0,2]-=DROP
                        shapes=[brick(B)]
                    for g in shapes:
                        self.sweep(k,'slide' if slide else 'drop',g,obs)
            assert min(np.min(self.b[k][:,0]*s.hand)+OUT for k in whole)>SIZE[0]/2.
        # The released upper deck lifts from the six loose spacers.
        B=self.b['J45-01'].copy()
        B[1,2]+=UP
        case=set(self.host)|{f'SP{n}'for n in MOUNTS}
        self.sweep('J45-01','up',brick(B),case)
        B[0,2]+=UP
        B[1,1]+=BACK
        self.sweep('J45-01','exit+Y',brick(B),case)
        # Each unloaded spacer is lifted 46 then leaves along Y. Keep all
        # other spacers at their seats for the test. No hand clearance claim.
        for n in MOUNTS:
            k=f'SP{n}'
            B=self.b[k].copy()
            B[1,2]+=46
            self.sweep(k,'up',brick(B),case-{k})
            B[0,2]+=46
            B[1,1]+=BACK
            self.sweep(k,'exit+Y',brick(B),case-{k})

    def access(self):
        # In each axial move the seated screw starts at local z=0. During
        # insertion the head moves down by length+1. The straight driver
        # extends the same distance, without any circumferential swing.
        bands={op:set(ids+fixed+bolts)for op,ids,fixed,bolts,_,_ in infeed()}
        allnames=set(self.g)
        for owner,w in [('stand',model()),('arm',work())]:
            for row in w.screws:
                k=row['id']
                m=row['m']
                l=row['length']
                if k not in self.g:
                    continue
                if owner=='arm':
                    phase=self.host[k]
                    if phase not in bands:
                        continue
                    cand=bands[phase]|self.r
                elif l==16:
                    phase='bench'
                    cand={i for i in self.r if i[:2]==k[:2] and not i.endswith(('Shim','Foot.03','Foot.04'))}
                else:
                    phase='deck' if m==4 else 'post'
                    cand=allnames
                cand=cand-{k}
                T=located(w.items[k])
                def blockers(radius,z0,z1):
                    g=move(cyl(radius,z0,z1),T)
                    b=bbox(g)
                    hits=[]
                    for j in sorted(cand):
                        if self.broad(b,self.b[j]):
                            self.n['tools']+=1
                            v=common(self.g[j],g)
                            if v>VOL:
                                hits.append((j,round(v,4)))
                    return hits
                r=max(3.,SOCKET[m]/2+1.5)
                h=HEAD[m]/2+.10
                bad=blockers(h,0.,l+m+1.)
                if bad:
                    raise ValueError((k,phase,'head',bad))
                for start in (75.,105.,135.,165.,205.,245.):
                    bad=blockers(r,m,l+start+1.)
                    if bad:
                        raise ValueError((k,phase,'bit',bad))
                    if not blockers(10.,start,start+l+51.):
                        break
                else:
                    raise ValueError((k,'grip'))
                short=not blockers(9.,75.,75.+l+51.)
                self.fast.append([k,phase,row['base'],row['target'],m,l,row['engagement'],SOCKET[m],
                                  *[round(float(x),5)for x in T[:3,2]],2*h,2*r,start,len(cand),75 if short else ''])
        assert len(self.fast)==59

    def mounts(self):
        # Nominal geometry of mating tapped holes, and the open end of each
        # bolt. Check the real W01E axes/depths geometrically, not just XY.
        for u,s in enumerate(model().screws):
            k=s['id']
            T=located(model().items[k])
            tip=(T@offset(z=-s['length']))[:3,3]
            entry=tip+T[:3,2]*s['engagement']
            if u<6:
                assert np.max(abs(entry-np.r_[board_holes()[u],0.]))<MARGIN
            else:
                target=model().items[s['target']]
                targets=[(located(target)@np.r_[h.p,1.])[:3]for h in target.part.holes if h.tap==s['m']]
                if s['m']==3:
                    # The threaded ear is drilled from outside. The bolt
                    # comes from the slot side of that through hole.
                    entry=entry-s['max_depth']*T[:3,2]
                assert min(np.linalg.norm(entry-p)for p in targets)<MARGIN,k
            assert .9*s['m']<=s['engagement']<=s['max_depth']-.75

    def run(self):
        self.mounts()
        print('mounts OK',flush=True)
        faces=self.contacts()
        self.remove()
        print('contacts and removal OK',flush=True)
        self.access()
        print('straight tools OK',flush=True)
        close=self.static()
        writecsv(D/'Contact.csv',['stand','host','face','target_mm2','covered_by_arm_mm2','covered_by_stand_mm2'],faces)
        writecsv(D/'Near.csv',['host','stand','distance_mm'],close)
        writecsv(D/'Retract.csv',['instance','move','min_X','min_Y','min_Z','max_X','max_Y','max_Z',
                                  'obstacles','checked_BRep'],self.path)
        writecsv(D/'Access.csv',['screw','stage','from','into','M','L','engaged','key_AF','dir_X','dir_Y','dir_Z',
                                 'head_swept_D','shaft_D','handle_start','obstacles','handle_D18_start'],self.fast)
        keys=[ST/'Stages.csv',ST/'Operations.csv',ARM/'Reach/Holes.csv',ARM/'Reach/W01E.step']
        info=dict(pose=POSE,rest=len(self.rig),work=len(self.arm),count=self.n,
                  volume_tolerance_mm3=VOL,max_intersection_mm3=self.worst,
                  aabb_tolerance_mm=MARGIN,drop=DROP,exit_distance=OUT,deck_up=UP,deck_back=BACK,
                  paths=len(self.path),access=len(self.fast),stand_screws=len(model().screws),
                  handle_D=20.,handle_L=50.,patches=len(faces),adjacent_mm=6,
                  inputs_sha256={p.relative_to(ROOT).as_posix():sha(p)for p in keys})
        (D/'Checks.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(self.n,len(self.path),len(self.fast),round(self.worst,8))


if __name__=='__main__':
    Audit().run()
