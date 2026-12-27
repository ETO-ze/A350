"""Check nominal line of sight using the very meshes supplied to Blender.

Includes the nominal outer envelope of the dress, the annulus of the light,
the handle and screw heads. Excludes only the interior of the selected lens.
Samples the white border as well as the printed data. No optical aberrations.
"""
import gzip,json
import numpy as np,fcl
from a350 import spec as s
from a350.vision import square,code_points,write
from .dress_test import tube,bvh
from .optical_test import layout,poses
def scene(art,after):
    F={k:np.array(v,dtype=float)for k,v in art["poses"]["0"].items()}
    if after:
        for k in s.DROP:F["load"+k][:3,3]=s.DROP[k]
    items=[];mem={}
    def put(name,p,f,H):
        items.append((name,p@H[:3,:3].T+H[:3,3],f))
    for row in art["items"]:
        key=row["part"]
        if key=="OPT":continue
        if key not in mem:
            item=art["parts"][key]
            mem[key]=np.asarray(item["v"])/10000.,np.asarray(item["f"],np.uint32)
        put(row["id"],*mem[key],F[row["frame"]]@np.array(row["T"]))
    for k,u in art["wires"].items():
        v,f=tube(np.array(u["pt"][0]),u["r"])
        put(k,v,f,F[u["x"]])
    return bvh(items)
def scan(art,after):
    obj,names=scene(art,after)
    codes=layout(poses(s.DROP if after else s.PICK),after)
    return cast(obj,names,codes,after)
def cast(obj,names,codes,after,eye=(0.,230.,750.)):
    collisions={}
    checks=0
    eye=np.asarray(eye)
    for k,xyz in codes:
        center=xyz.mean(axis=0)
        w=np.linalg.norm(xyz[1]-xyz[0])
        for i in np.linspace(-2/3,2/3,9):
            for j in np.linspace(-2/3,2/3,9):
                d=np.array([i*w,j*w],float)
                # W02 and W03 are R1.8 die cuts. Project square-grid sites
                # outside their real footprint onto the rounded outer edge.
                if k not in s.PIECES:
                    r=1.8;straight=w*2/3-r
                    point=np.clip(d,-straight,straight)
                    a=d-point
                    if np.linalg.norm(a)>r:d=point+a*(r/np.linalg.norm(a))
                p=center+[d[0],d[1],0]
                z=eye-p
                length=np.linalg.norm(z);z/=length
                y=np.cross(z,[1,0,0]);y/=np.linalg.norm(y);x=np.cross(y,z)
                # Very thin ray. Begin 0.035 mm above the printed surface.
                cap=fcl.Capsule(.012,length-.035)
                ray=fcl.CollisionObject(cap,fcl.Transform(np.column_stack((x,y,z)),(p+eye+z*.035)*.5))
                out=fcl.CollisionResult()
                fcl.collide(obj,ray,fcl.CollisionRequest(enable_contact=True,num_max_contacts=16),out)
                for contact in out.contacts:
                    label=str(k)+' / '+names[contact.b1]
                    collisions[label]=collisions.get(label,0)+1
                checks+=1
    return dict(mode="after" if after else "before",casts=checks,blocked=collisions)
def main():
    art=json.loads(gzip.decompress((s.ROOT/"build"/"blender"/"arm.json.gz").read_bytes()))
    assert len(art['items'])==462 and len(art['wires'])==29
    report=[scan(art,False),scan(art,True)]
    print(report)
    assert all(not x["blocked"]for x in report)
    write(s.ROOT/"verification"/"Sight.json",{"scope":"sampled rays in PARK to nominal pupil, no refraction","probes":report})
if __name__=="__main__":main()
