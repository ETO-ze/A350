"""Generate the arm, the two tool assemblies and the complete cell from a single parts list."""
from .arm import build
from .tooling import build_tools
from .export import *
from .validation import state,ik_vertical

def assembly():
    return build_tools(build())

def carrying(k="T1",lift=32):
    w=np.array(s.PICK[k])+[0,0,s.TCP[k]+lift]
    F=state(ik_vertical(w),k)
    F["load"+k]=offset(*(np.array(s.PICK[k])+[0,0,lift]))
    return F

def main(A=None):
    if A is None:
        from .station import build_station
        A=build_station()
    F=carrying()
    folder=OUT
    export(A,F,folder,assembly=False)
    group=[("A350-Station",lambda i:True),
           ("A350-Arm",lambda i:(i.group in ["0","1","2","3","4","5","6","T1","L","R","loadT1"] and int(i.stage)<=10)),
           ("A350-T1",lambda i:i.group in ["T1","L","R"]),
           ("A350-T2",lambda i:i.group=="T2")]
    with (folder/"StepReadback.csv").open("a",newline="",encoding="utf8") as stream:
        for name,chosen in group:
            if name in ("A350-Arm","A350-Station"):P=F
            else:
                k=name[-2:]
                P={g:np.linalg.inv(F[k])@H for g,H in F.items()}
            row=export_step(placed(A,P,chosen),folder/(name+".step"))
            csv.writer(stream,lineterminator="\n").writerow(row)
            print("Readback:",row,flush=True)

if __name__=="__main__":main()
