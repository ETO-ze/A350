"""Probe the shipped STEP against each listed drill entry in its *local* frame."""
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.gp import gp_Lin,gp_Pnt,gp_Dir
from .part_data import *
from .projection import read_step

def verify(p):
    s=read_step(p.file)
    probe=IntCurvesFace_ShapeIntersector();probe.Load(s,.000001)
    def ray(a,n,b=3500.):
        probe.Perform(gp_Lin(gp_Pnt(*a),gp_Dir(*n)),.00002,b)
        assert probe.IsDone()
        return sorted(set(round(probe.WParameter(i+1),6)for i in range(probe.NbPnt())))
    res=[]
    for h in p.bores:
        a=h.position;n=-h.normal
        u=np.roll(n,1);v=np.cross(n,u)
        angles=[2*math.pi*(k+.183)/12 for k in range(12)]
        vec=[u*math.cos(t)+v*math.sin(t)for t in angles]
        def radial(z,r):
            vals=[ray(a+z*n,q,r+.001)for q in vec]
            vals=[p[0]for p in vals if p]
            if vals and min(vals)<r-.001:raise ValueError(('bore blocked',p.code,h.id,round(z,3),min(vals)))
            return len(vals)
        def barrel(z0,z1,d):
            return [radial(z0+(z1-z0)*k,d/2)for k in (.025,.30,.50,.70,.975)]
        counts=barrel(h.cd,h.depth,h.d)
        cbs=barrel(0,h.cd,h.cb)if h.cb else []
        floor=[]
        for q in [np.zeros(3)]+vec:
            g=ray(a-n*.1+q*h.d*.445,n)
            if h.kind=='盲':
                if len(g)<2 or abs(g[0]-(h.depth+.1))>.001:raise ValueError(('floor',p.code,h.id,g))
                floor.append(g[1]-g[0])
            elif g and g[0]<h.depth+.099:raise ValueError(('blocked',p.code,h.id,g))
        if h.cb:
            shelf=[ray(a-n*.1+q*(h.cb+h.d)*.25,n,h.cd+.101)for q in vec]
            shelf=sum(bool(f)and abs(f[0]-h.cd-.1)<.001 for f in shelf)
        else:shelf=''
        res.append([p.code,h.id,h.face,h.d,h.depth,max(counts),min(counts),
                    max(cbs)if cbs else'',min(cbs)if cbs else'',shelf,round(min(floor),4)if floor else'',
                    'partial'if min(counts+cbs+[shelf or 12])<12 else'full'])
    return res
def main():
    import sys
    selected=sys.argv[1:]
    data=catalog(selected)
    rows=[]
    for p in data.values():
        if not p.bores:continue
        rr=verify(p)
        for r in rr:
            if r[-1]=='partial'or(isinstance(r[-2],float)and r[-2]<1.5):print(*r,flush=True)
        rows+=rr
    if not selected:
        writecsv(BOOK/'BoreProbe.csv','part idx face D_mm depth_mm wall_max12 wall_min12 cb_max12 cb_min12 shelf12 min_sampled_floor_mm coverage'.split(),rows)
    print(len(data),'files',len(rows),'axes',sum(bool(h.cb)for p in data.values()for h in p.bores),'seats',
          sum(h.kind=='盲'for p in data.values()for h in p.bores),'blind')
if __name__=='__main__':main()
