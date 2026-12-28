"""Cross-check the BRep boolean intersections against the archived mesh.
Any discrepancy is held for an independent local calculation.
"""
import os,ctypes as C,subprocess
from .screw_model import TMP,OUT,sha
from .screw_list import rows,indexed,write,xyz
from .screw_render import Cache,camera,HERE,p3
import numpy as np

def engine():
    src=HERE/'screw_screen.c'
    lib=TMP/('screen-'+sha(src)[:12]+('.dll'if os.name=='nt'else'.so'))
    if not lib.is_file():
        cc=[os.environ['ZIG'],'cc']if os.environ.get('ZIG')else [os.environ.get('CC','cc')]
        subprocess.run([*cc,'-std=c11','-shared','-O3','-g0','-Wall','-Wextra','-Werror',
                        '-fPIC',str(src),'-o',str(lib),'-lm'],check=True,cwd=TMP)
    fn=C.CDLL(str(lib)).nearest
    fn.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_double];fn.restype=C.c_double
    return fn

def test(fn):
    # A face crossing the axis, its axial segment, a strip offset 2.5,
    # a sloping triangle clipped by both ends, and a triangle beyond the tip.
    f=np.array([[0,1,2]],np.int32)
    for v,d in [
        (([-5,-5,3],[5,-5,3],[0,10,3]),0.),
        (([0,0,-1],[0,0,10],[0,0,4]),0.),
        (([2.5,-2,3],[2.5,2,9],[2.5,-3,-3]),2.5),
        (([0,0,12],[6,0,0],[9,0,-3]),3.),
        (([1,2,9],[1,1,8],[5,2,8]),1.e12)]:
        pts=np.array(v,np.float32);T=np.eye(4)[:3,:]
        u=fn(p3(pts),p3(f),1,p3(T),6.)
        assert abs(u-d)<.000001,(u,d)
def setup():
    Ax=indexed(OUT/'Axes.csv','step')
    for r in rows(OUT/'Probes.csv'):
        k=r['step'];tag=r['shape']
        a=Ax[k];n=xyz(a,'out_x out_y out_z');n/=np.linalg.norm(n)
        pt=xyz(a,'seat_x seat_y seat_z')+n*(float(a['height'])+.01)
        yield k,tag,pt,n,float(r['diameter'])/2,float(r['travel'])-.01,{k}
    for r in rows(OUT/'HGuide.csv'):
        k='08/'+r['位号']
        yield k,'wide',xyz(r,'X Y 顶面Z'),np.array([0.,0.,-1.]),4.6,118.,{k,k+'-face'}

def compute():
    c=Cache();fn=engine();test(fn)
    bbox=np.array([c.box[k]for k in c.names])
    contacts={(r['step'],r['shape'],r['body']):float(r['common_mm3'])for r in rows(OUT/'Hits.csv')}
    contacts.update({('08/'+r['位号'],'wide',r['实体STEP']):float(r['交叠_mm3'])for r in rows(OUT/'HPairs.csv')if float(r['交叠_mm3'])>.0001})
    discrepancies=[];dc={};counts=0
    for k,tag,p,n,r,d,skip in setup():
        side=r*np.sqrt(np.maximum(1-n*n,0.))
        end=p+n*d
        lo=np.minimum(p,end)-side;hi=np.maximum(p,end)+side
        # Omit only the end faces when comparing to positive-volume hits.
        if tag=='wide':p=p+n*.0002;d-=.0004
        Q=camera(n);M=np.ascontiguousarray(np.column_stack([Q,-Q@p]),np.float64)
        for idx in np.flatnonzero(np.all((bbox[:,0]<hi+.05)&(bbox[:,1]>lo-.05),axis=1)):
            b=c.names[idx]
            if b in skip:continue
            ix,v,f=c.geo[b]
            assert v.flags.c_contiguous and f.flags.c_contiguous and v.dtype==np.float32 and f.dtype==np.int32
            counts+=1
            gap=fn(p3(v),p3(f),len(f),p3(M),d)-r
            key=(k,tag,b);vol=contacts.get(key,0.)
            if gap<0:dc[key]=gap
            if (gap<0)!=(vol>0):
                discrepancies.append([*key,round(gap,7)if gap<1.e10 else'',vol])
    assert set(contacts)-set(dc)=={tuple(r[:3])for r in discrepancies if r[-1]>0}
    print('pairs',counts,'CAD',len(contacts),'mesh',len(dc),'different',len(discrepancies),flush=True)
    write(TMP/'surface.csv','step shape body radial_gap_mm cad_volume',discrepancies)
    for r in discrepancies[:15]:print(r)
    return discrepancies,counts,dc


def resolve():
    import math,json
    from .screw_model import model,step
    from .geometry import gp_Pnt,gp_Ax2,gp_Dir,BRepPrimAPI_MakeCylinder
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    diff,count,hits=compute()
    expected={('01/T21.06_SH3-12','tool','01/T2-pilot_M03'),('01/T21.07_SH3-12','tool','01/T2-pilot_M03'),
              ('08/H-D1-1','head','06/AHLOCK')}
    proofs={('08/'+r['位号'],'wide',r['实体STEP']):float(r['内球体积_mm3'])for r in rows(OUT/'Witness.csv')}
    assert {tuple(x[:3])for x in diff}==expected|set(proofs)
    doc,nodes=model(step())
    Ax=indexed(OUT/'Axes.csv','step')
    data=[]
    for s,t,x,mm,vol in diff:
        if (s,t,x)in proofs:
            data.append([s,t,x,mm,vol,'',proofs[s,t,x],'实体内点','必须退让'])
        else:
            p=Ax[s];n=xyz(p,'out_x out_y out_z');n/=np.linalg.norm(n)
            cap=xyz(p,'seat_x seat_y seat_z')+n*(float(p['height'])+.01)
            rad,depth=(float(p['af'])/math.sqrt(3)+.05,75.)if t=='tool'else(float(p['hex_or_head_r'])+.05,float(p['length']))
            test=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*cap),gp_Dir(*n)),rad,depth-.01).Shape()
            delta=BRepExtrema_DistShapeShape(test,nodes[x])
            assert delta.IsDone()and .006<delta.Value()<.009
            data.append([s,t,x,mm,vol,round(delta.Value(),9),'','曲面微隙','不可依赖此余量'])
    write(OUT/'Surface.csv','step probe part mesh_radial_mm boolean_mm3 distance_mm overlap_lower_bound_mm3 复核 处置',data)
    summary=dict(pairs=count,mesh_intersections=len(hits),narrow_probes=1038,guide_probes=24,
       narrow_boolean_hits=len(rows(OUT/'Hits.csv')),wide_boolean_hits=sum(float(r['交叠_mm3'])>.0001 for r in rows(OUT/'HPairs.csv')),
       additional_solid_witnesses=len(proofs),cad_positive_distances_below_0p01_mm_in_differences=len(expected),
       scope='Tessellated boundaries, not analytic volume or tolerance verification. 0.05 mm nominal deflection, 0.0002 mm trim at both ends of wide cylinders to omit seating faces. Only discrepancies receive a separate distance check or a solid witness.')
    (OUT/'Surface.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8',newline='\n')
    print(summary)
if __name__=='__main__':resolve()
