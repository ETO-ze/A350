"""Bundle the offline inspection scene. See simulation/README.md."""
from pathlib import Path
import argparse,base64,gzip,json,sys,subprocess,shutil
import numpy as np
from a350 import spec as s
from a350.job import Job,DT,TOOLS
from engineering.station import build_station
from engineering.export import triangles
from engineering.dress_test import FIXED
from a350.dress import routes
from blender.finish import COLORS,finish

HERE=Path(__file__).resolve().parent
WORK=s.ROOT/"build"/"scene"
WORK.mkdir(parents=True,exist_ok=True)
def chunks(A):
    parts={}
    for k,p in A.parts.items():
        v,f=triangles(p.solid,.065,.30)
        parts[k]=dict(v=np.rint(v*1000).astype(int).reshape(-1).tolist(),i=f.flatten().tolist(),
            title=p.desc,color="#"+COLORS[finish(p)][0],kg=round(p.data[3],6),stock=p.material,kind=p.method,
            box=p.data[2].round(4).tolist(),note=p.note)
    objects=[]
    for n,a in A.items.items():
        objects.append([n,a.part.code,a.group,a.T[:3,:].round(8).ravel().tolist(),a.stage])
    return parts,objects

def bake():
    A=build_station()
    j=Job()
    mem={}
    mem["parts"],mem["objects"]=chunks(A)
    samples=mem["wires"]={}
    for t in range(0,len(j.frames),8):
        for k,w in routes(j.frames[t].q,only=(set(samples)-FIXED) if t else None,n=7).items():
            if not t:
                col="23272d" if k.startswith("P") else COLORS[w.mat][0]
                samples[k]=dict(g=w.frame,r=w.radius,color="#"+col,pts=[])
            samples[k]["pts"].append(np.rint(w.p*100).astype(int).flatten().tolist())
    mem["dt"]=DT
    mem["stages"]=j.stages
    mem["joints"]=[s.SHOULDER_Z,s.ARM,s.FORE]
    mem["limits"]=s.LIMITS
    mem["models"]=s.MODELS
    mem["tcp"]=s.TCP
    mem["docks"]=s.DOCKS
    mem["pick"]=s.PICK
    mem["drop"]=s.DROP
    mem["marks"]=s.MARKS
    mem["witness"]=s.WITNESS
    mem["markSize"]=s.MARK_MM
    mem["timing"]=len(j.frames)-1
    mem["samples"]=[]
    for x in j.frames:
        # Exact group tracks are driven by the six rotations. Additional values encode object state.
        seat=[x.phase*s.LOCK_GAP if x.action=="seat_"+k else 0. for k in ("T1","T2")]
        mem["samples"].append([*(round(v,5) for v in x.q),TOOLS.index(x.tool),TOOLS.index(x.held),
           len(x.placed),round(x.jaw,4),x.outputs,*(round(t,4) for t in seat)])
    mem["trail"]=[]
    for f in j.frames[::10]:
        pos=f.group_frames()["6"]@np.array([0,s.TCP[f.tool],0,1])
        mem["trail"].append([*pos[:3].round(2),f.tool])
    import cv2
    d=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    mem["codes"]={k:cv2.aruco.generateImageMarker(d,k,6).astype(bool).astype(int).ravel().tolist() for k in s.CODE_IDS}
    data=json.dumps(mem,separators=(",",":"),ensure_ascii=False).encode()
    z=gzip.compress(data,compresslevel=8,mtime=0)
    (WORK/"data.b64").write_text(base64.b64encode(z).decode("ascii"),encoding="ascii")
    print("scene",len(mem["parts"]),len(A.items),len(data),len(z),flush=True)

def bundle(three,esbuild):
    lic=three/"LICENSE"
    shutil.copyfile(lic,HERE/"Three-LICENSE.txt")
    mod=three/"build"/"three.module.js"
    subprocess.run([str(esbuild),str(HERE/"player.js"),"--bundle","--platform=browser",
        "--target=es2020","--minify","--alias:three="+mod.resolve().as_posix(),
        "--outfile="+str(WORK/"player.min.js")],check=True)
    data=(WORK/"data.b64").read_text(encoding="ascii")
    js=(WORK/"player.min.js").read_text(encoding="utf8").replace("</script","<\\/script")
    page=(HERE/"template.html").read_text(encoding="utf8")
    page=page.replace("%%DATA%%",data).replace("%%JS%%",js).replace("%%LICENSE%%",lic.read_text(encoding="utf8"))
    (HERE/"A350.html").write_text(page,encoding="utf8",newline="\n")

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--stage",choices=("bake","bundle","all"),default="all")
    ap.add_argument("--three",type=Path,default=HERE/"node_modules"/"three")
    ap.add_argument("--esbuild",type=Path,default=HERE/"node_modules"/".bin"/("esbuild.cmd" if sys.platform=="win32" else "esbuild"))
    a=ap.parse_args()
    if a.stage!="bundle":bake()
    if a.stage!="bake":bundle(a.three,a.esbuild)
