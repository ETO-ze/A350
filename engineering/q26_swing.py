"""C6 100 Hz cable bounds against both Q26 tools, every record, both heads.

First use whole-part boxes in the reference frames of the installed
station STEP. Additional refinement over failed boxes is performed on
that pair alone. Continuous-time separation, real-world wire retention
and elastic deformation are not proved by this calculation.
"""
from collections import Counter
import csv,sys,json
import math
import numpy as np
from .q26_travel import AM,C,read,save,digest,independent,NAMES,KITS,rel
from .q26_cloud import SIZE
from .drive_pose import AT
from .tap_y22 import C as X22
from .export import writecsv
from .strand_path import profile,MARKS

FIXED=('bridge','station','wrist','P0','Y11','Y12','M3','Y21','Y22')
MOBILE=(*SIZE.keys(),'split21','split22')
CHECK=2.
BLOCK=320
EPS=.00001


def bundle():
    for j,(name,r)in enumerate(SIZE.items()):
        a=profile((0,1,2,4,5)[j]);b=profile((1,2,3,5,6)[j])
        require=max(math.hypot(x,y)+d*.5 for group in (a,b)for k,(x,y,d,*_)in group.items()if k in a)
        assert require<=r,(name,require,r)
        yield name,round(require,6),r


def moving(tag,j):
    src=AM/(tag+'.npz')
    summary=json.loads((AM/(tag+'.json')).read_bytes())
    assert summary['cache_sha256']==digest(src)
    with np.load(src)as arc:
        idx=arc[f'i{j}']
        yield arc,idx,summary


def roll(tag,a):
    """Enclose the neutral centre, R1 and R5, using three analytic arcs.

    For each chord the centre stays within max |p''| dt² / 8 of its chord.
    The middle half-turn has norm bounded by 3b+b²/r in its own parameter.
    """
    wrist=tag=='P5'
    n=28
    r,b,z,start= (89.,29.,39.,135.) if wrist else (117.,55.,56.,0.)
    apex=(207.+a*.5)if wrist else (95.-a*.5)
    end=a if wrist else -a
    start=np.radians(start);apex=np.radians(apex);end=np.radians(end)
    step=np.linspace(0.,1.,n+1)[None,:]
    v=step[:,1:]*np.pi
    turn=apex[:,None]+b/r*np.sin(v)
    theta=np.column_stack((start+(apex[:,None]-start)*step,turn,
                    apex[:,None]+(end-apex)[:,None]*step[:,1:]))
    h=np.broadcast_to(np.r_[np.full(n+1,z),z+b*(1.-np.cos(v[0])),np.full(n,z+2*b)],theta.shape)
    x,y=r*np.sin(theta),-r*np.cos(theta)
    p=np.stack((-x,h,y)if wrist else(x,y,h),axis=2)
    err=max((3*b+b*b/r)*math.pi**2,r*max(float(np.max(abs(apex-start))),float(np.max(abs(end-apex))))**2)/(8*n*n)
    return p,err


def item(tag,j,F,q):
    k='P3'if tag=='split21'else'P4'if tag=='split22'else tag
    for arc,ids,meta in moving(k,j):
        idx={'P1':[0],'P2':[1],'P3':[2,3],'P4':[4],'P5':[5]}[k]
        v=arc['angles'][ids]
        assert np.array_equal(v[:,:len(idx)],q[:,idx])
        if k=='P2':assert np.all(v[:,1]==int(j==5))
        if tag.startswith('split'):
            parts={h:arc[h]for h in arc.files if not h.startswith('i')and h not in ('angles','points','R','O')}
            assert len(parts)==(7 if k=='P3'else 3)
            for h,a in parts.items():
                if k=='P4':a=a@X22[:3,:3].T+X22[:3,3]
                # The whole clamped cubic B-spline is inside the set of
                # boxes enclosing each group of four consecutive poles.
                r=1.3 if h.startswith('C0')else 1.15 if h.startswith('AX-')else .6
                win=np.lib.stride_tricks.sliding_window_view(a,4,axis=1)
                low=win.min(-1)-r-EPS
                high=win.max(-1)+r+EPS
                yield h,'21'if k=='P3'else'4',low[ids],high[ids]
        else:
            key=str(AT[k])
            if k in ('P1','P5'):
                p,sag=roll(tag,v[:,0])
            else:
                sag=meta['max_sag_mm']
                p=arc['points'][ids]
            r=SIZE[k]+sag+EPS
            yield k,key,np.minimum(p[:,1:],p[:,:-1])-r,np.maximum(p[:,1:],p[:,:-1])+r


def add21(F,j):
    for a,ids,s in moving('P3',j):
        r,o=a['R'][ids],a['O'][ids]
        m=F['2'][:,:,:3]
        F['21']=np.concatenate((m@r,m@o[:,:,None]+F['2'][:,:,3:]),axis=-1)


def obstacles(tag,fixed,j,F,q):
    if tag in FIXED:
        for k,b,f in fixed[tag]:
            b=b.reshape(-1,2,3)
            p=np.broadcast_to(b[None],(len(q),*b.shape))
            yield k,f,p[:,:,0]-EPS,p[:,:,1]+EPS
    else:yield from item(tag,j,F,q)


def screen(unit,T,lo,hi):
    """Broad phase on the tool envelope. Then compare each surviving cell to
    the individual solids, projecting on both the line's and the tool's axes.
    """
    n=len(lo)
    keys,u,_=zip(*unit)
    t=np.array(u)
    r,o=T
    vmin=t[:,0].min(0)
    vmax=t[:,1].max(0)
    point=r@((vmin+vmax)*.5)+o
    span=abs(r)@((vmax-vmin)*.5)
    # Cages are low/high boxes in the line's parent coordinate frame.
    d=np.maximum(lo-(point+span)[:,None],(point-span)[:,None]-hi)
    first=np.max(d,axis=2)
    a,b=np.nonzero(first<CHECK)
    margin=float(CHECK)
    nearest='';tick=-1
    overlaps={}
    if len(a):
        center=(t[:,1]+t[:,0])*.5
        ext=(t[:,1]-t[:,0])*.5
        for start in range(0,len(a),BLOCK):
            pick=a[start:start+BLOCK];seg=b[start:start+BLOCK]
            tr=r[pick];shift=o[pick,None]
            ref=lo[pick,seg][:,None];far=hi[pick,seg][:,None]
            # Express all solids in the wire's axes first.
            ct=(center@tr.transpose(0,2,1))+shift
            delta=ext@abs(tr.transpose(0,2,1))
            m=np.maximum(ref-ct-delta,ct-delta-far).max(axis=2)
            # Also use the faces of the tool-local boxes (three more axes).
            p=((far+ref)*.5-shift)@tr
            z=((far-ref)*.5)@abs(tr)
            y=(abs(p-center)-z-ext).max(axis=2)
            s=np.maximum(m,y)
            c=int(np.argmin(s))
            ii,jj=divmod(c,len(t))
            if s[ii,jj]<margin:
                margin=float(s[ii,jj]);nearest=keys[jj];tick=int(pick[ii])
            if np.any(s<=0.):
                for v in np.unique(np.nonzero(s<=0.)[1]):
                    u0=np.flatnonzero(s[:,v]<=0.)
                    name=keys[v]
                    hits=overlaps.setdefault(name,[])
                    hits.extend((int(pick[t]),int(seg[t]))for t in u0)
    return (len(a),margin,nearest,tick,overlaps)


def test(j,tags):
    F,q=read(j)
    table=independent()
    if 'Y21'in tags or 'split21'in tags:add21(F,j)
    stage=NAMES[j]
    rows=[]
    bad=[]
    print('checking',stage,len(q),flush=True)
    for tool in KITS:
        ref=table[tool]
        pos={g:rel(F[g],F[tool])for g in F if g not in KITS}
        for tag in tags:
            for label,g,lo,hi in obstacles(tag,table,j,F,q):
                n,d,k,t,h=screen(ref,pos[g],lo,hi)
                rows.append([stage,tool,tag,label,g,len(q),lo.shape[1],n,k,t,round(d,6),sum(len(v)for v in h.values())])
                for key,r in h.items():
                    print('unresolved',stage,tool,tag,label,key,len(r),min(r),max(r),flush=True)
                    bad.append(dict(tool=tool,tag=tag,label=label,part=key,hits=len(r),first=min(r),last=max(r)))
    mode='fixed'if tags==FIXED else 'moving'
    save(AM/f'{mode}-{j}.json',dict(rows=rows,unresolved=bad))
    print(stage,mode,'rows',len(rows),'close',sum(r[7]for r in rows),'flags',len(bad),flush=True)


def report():
    counts=0
    rows=[]
    for j in range(6):
        x=[]
        for family in ('fixed','moving'):
            r=json.loads((AM/f'{family}-{j}.json').read_bytes())
            assert not r['unresolved']
            assert len(r['rows'])==(186 if family=='fixed'else 30)
            x+=r['rows']
        assert {r[0]for r in x}=={NAMES[j]} and len({r[5]for r in x})==1
        assert all(r[-1]==0 and r[-2]>0. for r in x)
        counts+=x[0][5]
        rows+=x
    assert counts==78702
    writecsv(C/'WireMotion.csv','path tool set item frame steps cells tests witness tick screen_mm unresolved'.split(),rows)
    growth={}
    for k in SIZE:
        d=json.loads((AM/(k+'.json')).read_bytes())
        growth[k]={h:d[h]for h in ('distinct','max_sag_mm','min_fillet_mm')if h in d}
    worst={group:min(r[-2]for r in rows if r[2]==group)for group in (*FIXED,*MOBILE)}
    data=dict(poses=counts,checks=sum(r[5]for r in rows),candidate_cells=sum(r[7]for r in rows),
              paired_records=len(rows),max_report_mm=CHECK,worst_by_group_mm=worst,
              unresolved=0,neutral=growth,section_max_and_cover_mm=list(bundle()),
              step_reference=digest(C/'S48.json'),pole_covers=digest(C/'P0-Intervals.json'),
              scope='100 Hz at 78702 C6 samples. Two Q26 head assemblies vs static and moving wire envelopes, including low P0 and bridge. The original ten-sample fillet solve is enclosed by chord sag. G6 ten-way fan, fixed conductors, hardware and D/V come from imported STEP. Both spline branches use groups of four control poles. Every test is a conservative projection lower bound, capped at 2 mm, not measured clearance. Excludes unmodelled slack, sag, field routing, tolerances and interpolation between poses.')
    save(C/'WireMotion.json',data)
    print('report',counts,data['checks'],data['candidate_cells'],worst)


if __name__=='__main__':
    if 'report'in sys.argv:
        report()
        sys.exit(0)
    print('profiles',list(bundle()),flush=True)
    tags=FIXED if 'fixed'in sys.argv else MOBILE
    for j in list(int(x)for x in sys.argv if x.isdigit())or range(6):test(j,tags)
