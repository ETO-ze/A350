"""Check each bracket and actuator screw against a locally provided manufacturer's STEP.

Usage: python -m engineering.vendor_fit PATH_TO_FOUR_FILES
Original geometry is not distributed. Accept original file names or RS00.stp etc.
"""
import hashlib,sys
from pathlib import Path
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from .geometry import *
from .export import writecsv,silent
from .arm import build
from a350 import spec as s

FILES={"RS00":("20261117","61b95d61e2c570a61ed0b0164358ec4d5d582467"),
       "RS03":("20261030","a5b06b366abac95b1780de1e888857aca014f01e"),
       "RS06":("20261223","7b201c4453bea840d488ea949ad3397ca57315fd"),
       "RS05":("20261109","1e6335f73452f49e6dfe8259df3a3d9447c9a2d6")}
ALIGN={"RS00":rx(180)@offset(z=5),"RS03":rx(180)@offset(z=-2.5),
       "RS06":rx(180),"RS05":offset(z=-30.5)}
FACES=[("J1S",["B03"]),("J1R",["B04"]),("J2S",["A11"]),("J2R",["A12"]),
       ("J3S",["A21"]),("J3R",["A22"]),("J4S",["A32"]),("J4R",["A34"]),
       ("J5S",["A42"]),("J5R",["A51"]),("J6S",["A53","A54","A54.01","A54.02"]),("J6R",["A61","A62","A62.01","A62.02"])]
def load(root,code):
    ver,sha=FILES[code]
    file=root/f"{code}-{ver}.stp"
    if not file.exists():file=root/(code+".stp")
    b=file.read_bytes()
    if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=sha:raise ValueError(file)
    reader=STEPControl_Reader()
    if reader.ReadFile(str(file))!=IFSelect_RetDone:raise IOError(file)
    reader.TransferRoots()
    return move(reader.OneShape(),ALIGN[code])
def main(root):
    silent()
    A=build()
    results=[];lib={}
    from .plugs import PLUGS
    for joint,plate in FACES:
        m=A.items[joint]
        code=m.part.code[:4]
        if code not in lib:lib[code]=load(root,code)
        sh=lib[code]
        names=plate+[b["id"]for b in A.screws if b["target"]==joint]
        names+=[tag for tag,num,*_ in PLUGS if f'J{num}S'==joint]
        for u in names:
            i=A.items[u]
            assert i.group==m.group
            rel=np.linalg.inv(m.T)@i.T
            alg=BRepAlgoAPI_Common(sh,move(i.part.solid,rel))
            if not alg.IsDone():raise ValueError((code,u))
            v=abs(props(alg.Shape())[0])
            if v>.001:print("CHECK",joint,u,round(v,6),flush=True)
            results.append([joint,code,*FILES[code],u,round(v,7),"PASS" if v<=.001 else "REVIEW"])
        print(joint,len(names),flush=True)
    writecsv(s.ROOT/"verification"/"ActuatorFits.csv",
        ["mount","model","version","vendor_blob","part","intersection_mm3","fit"],results)
    if any(row[-1]!="PASS" for row in results):raise ValueError("nominal solid intersection")
if __name__=="__main__":main(Path(sys.argv[1]))
