"""Install R1 as complete STEP files and check every variant's driver path."""
from .cal_block import D,VARIANTS,variant,revised
from .b99_checks import data,intersect,export_step,writecsv
from .station import build_station
from .geometry import I,cyl,bbox
from .validation import bolt_check
from .assembly import carrying
from .export import placed
from a350 import spec as s
import zipfile

def access(A,label):
    shapes=data(A,{'loadT1':I})
    rows=[]
    for t in A.screws:
        k=t['id'];head=A.items[k]
        x,y,z=head.T[:3,3].round(5);flip=head.T[2,2]<0.
        r=2.95 if flip else 3.
        tool=cyl(r,z-85 if flip else z,z if flip else z+85,x,y)
        _,hits=intersect(tool,bbox(tool),shapes,[p for p in shapes if p!=k])
        assert not hits,(label,t,hits)
        rows.append([label,k,head.part.code,x,y,z,'-Z'if flip else'+Z',2*r,85,2.5,'OK'])
    return rows
def main():
    full=build_station()
    checks=[];h=[];F=carrying()
    for label in VARIANTS:
        a=variant(full,label)
        h.extend(access(a,label))
        if label not in ('P11','300g'):continue
        B=revised(full,label)
        print(label,len(B.items),len(B.screws),flush=True)
        assert len(bolt_check(B,F))==len(B.screws)
        p=s.ROOT/'build'/'carrier'/('A350-R1-'+label+'.step')
        r=export_step(placed(B,F),p)
        path=D/(p.name+'.zip')
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:z.write(p,p.name)
        with zipfile.ZipFile(path)as z:
            assert z.namelist()==[p.name] and z.read(p.name)==p.read_bytes()
        checks.append(r+[len(B.screws)])
        print(r,flush=True)
    assert len(h)==58
    writecsv(D/'StationReadback.csv','file instances solids CAD_mm3 STEP_mm3 BREP fasteners'.split(),checks)
    writecsv(D/'Tools.csv','setup ref fastener x y underhead_Z access shaft_D shaft_L hex_mm path'.split(),h)
if __name__=='__main__':main()
