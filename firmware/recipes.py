"""Translate the mechanical job into a fixed set of MCU primitives.

An external PC cannot send arbitrary joint, valve or Cartesian commands. It can
select among three fixed programs and supply small, registered fixture offsets.
Durations stay at the nominal CAD values, plus the site's integral time scale.
"""
import csv
from pathlib import Path
from a350 import spec
from a350.job import Job

ROOT=Path(__file__).resolve().parent
SETS=(("T1",),("T2",),("T1","T2"))
def floats(a):
    return "{"+",".join(f"{x:.7f}f" for x in a)+"}"

def generate(out,write_table=False):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    lines=["/* Automatically generated from a350/job.py. */"]
    codes=[];book=[];names=[];starts=[]
    for recipe,tools in enumerate(SETS,1):
        j=Job(show_wrist=False,tools=tools)
        starts.append(j.frames[0].q)
        poses=[]; tool=0; correction=0
        for stage in j.stages[2:]: # exposure and pose selection handled in READY
            t=stage["end"]; snap=j.frames[t]
            code=snap.action
            if code=="dock_arc":tool=1 if snap.p[0]<0 else 2
            if code=="pick_arc":correction=tool
            if code=="place_arc":correction=tool+2
            if code=="return_arc":correction=0
            if code.startswith("seat_"):code="seat"
            if code not in codes:codes.append(code)
            kin={"wait":0,"linear":1,"arc":2}[stage["kind"]]
            t0=stage["start"];ticks=t-t0
            attached={"none":0,"T1":1,"T2":2}[snap.tool]
            assert (not kin or not snap.outputs & 1 or code in ("insert","withdraw"))
            assert kin or j.frames[t0].p==snap.p
            assert 0<ticks<2000
            poses.append(f"  {{{floats(snap.p)}, {ticks}, A_{code}, {kin}, {tool}, {attached}, {snap.outputs}, {correction}}},")
            book.append([recipe,len(poses)-1,code,stage["kind"],ticks,tool,attached,snap.outputs,correction,*[round(x,4) for x in snap.p]])
        assert len(poses)<96 and snap.action=="complete"
        names.append(f"program{recipe}")
        lines.append("static const Motion "+names[-1]+"[]={\n"+"\n".join(poses)+"\n};")
    assert all(x==starts[0] for x in starts)
    header="enum Actions{"+", ".join("A_"+q for q in codes)+"};"
    lines.insert(1,header)
    lines += [
        "static const Motion *const programs[]={"+",".join(names)+"};",
        "static const unsigned lengths[]={"+",".join("sizeof("+q+")/sizeof(Motion)" for q in names)+"};",
        "static const float park_deg[6]="+floats(starts[0])+";",
        "static const float park_xyz[3]="+floats(spec.PARK)+";",
        "static const float low[6]="+floats([q[0] for q in spec.LIMITS])+";",
        "static const float high[6]="+floats([q[1] for q in spec.LIMITS])+";",
        "static const float vmax[6]="+floats(spec.SPEED)+";",
        "static const float amax[6]="+floats(spec.ACCEL)+";",
        f"#define UPPER {spec.ARM:.4f}f\n#define LOWER {spec.FORE:.4f}f\n#define H0 {spec.SHOULDER_Z:.4f}f"
    ]
    h="\n".join(lines)+"\n"
    (out/"recipe.h").write_text(h,encoding="ascii",newline="\n")
    if write_table:
        with (ROOT/"Recipe.csv").open("w",encoding="utf8",newline="")as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow("recipe stage action path ticks10ms station on_wrist outputs correction x_mm y_mm z_mm".split())
            w.writerows(book)
    return h
