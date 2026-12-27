"""Read-only S2 checks, Python 3.10+. Pass --cli to additionally check an external Workbench."""
import argparse
import csv
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile, BadZipFile
sys.dont_write_bytecode = True
import check_pcb_pins as pk
import check_mechanics as mech
from check_motion import run_check, SAMPLE, unique
from compare_routes import parse_pcb, measure

BASE = Path(__file__).resolve().parent.parent
PCB = BASE / "pcb/PCB1.epcb2"
INTENT = BASE / "Checks/S2-pins.json"
def read(f):
    return json.loads(Path(f).read_text(encoding="utf-8-sig"),object_pairs_hook=unique)
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cli",type=Path,help="Absolute or relative path to a trusted Workbench cli.py or executable")
    args=p.parse_args()
    results=[]
    def add(name,ok,**fields):
        results.append(dict(check=name,passed=bool(ok),**fields))
    code=0
    try:
        expected=read(INTENT)
        wanted=(BASE/"Checks/PCB1.sha256").read_text(encoding="ascii").split()[0]
        source,actual=pk.source_snapshot(PCB)
        add("snapshot",wanted==actual,pcb_sha256=actual)
        uuid,live=pk.select_board(source,"PCB1")
        cells=pk.compare(live,expected)
        bad=[cell for cell in cells if cell["result"]!="match"]
        add("pins",len(expected)==366 and len(cells)==1135 and not bad,count=len(cells),differences=bad)
        layout=parse_pcb(PCB)
        snapshot=read(SAMPLE)
        result=run_check()
        issues=result["issues"]
        for ref,port in snapshot["ports"].items():
            x,y,angle,layer=layout["placements"][ref]
            if layer!=1 or abs(angle-port["rotation"])>.001 or math.dist((x*.0254,99-y*.0254),port["xy"])>.001:
                issues.append(f"placement mismatch at {ref}")
            nets=list(port["nets"])
            if ref[-1] in ("2","4"):
                nets.extend(["GND","GND"])
            if expected[ref]!={str(i):v for i,v in enumerate(nets,1)}:
                issues.append(f"signal or anchor order at {ref}")
        for name,(pin,*_) in snapshot["timers"].items():
            if expected["U3"][str(pin)]!=name:
                issues.append(f"timer mismatch at U3.{pin}")
        for ref,pins in snapshot["enable"].items():
            for pin,net in pins.items():
                if expected[ref][pin]!=net:
                    issues.append(f"gate mismatch at {ref}.{pin}")
        result["passed"]=not issues
        add("motion",not issues,details=result)
        a=mech.read_json(BASE/"Checks/Mount-intent.json")
        b=mech.read_json(BASE/"Checks/Mount-from-drill.json")
        c=mech.compare(a,b)
        add("mechanics",c["passed"] and len(c["holes"])==4 and len(c["interfaces"])==37,
            holes=len(c["holes"]),ports=len(c["interfaces"]),differences=[r for r,q in {**c["holes"],**c["interfaces"]}.items() if not q["passed"]])
        metr=measure(layout)
        ref=read(BASE/"Documents/Route-comparison.json")["current"]
        add("routing",json.loads(json.dumps(metr))==ref,total=metr["total"],parallel=metr["parallel"])
        data=read(BASE/"Documents/Check-results.json")
        gerber=BASE/"Fabrication/RoboBridge-G4-S2-Gerber.zip"
        with ZipFile(gerber) as cam:
            n=len(cam.namelist())
            test=cam.testzip()
            npth=cam.read("Drill_NPTH_Through.DRL").decode("ascii").replace("\r","")
            match=re.search(r"^T(\d+)C3\.20000$",npth,flags=re.M)
            if match is None:
                raise ValueError("Mounting drill not found")
            group=npth.split("\nT"+match[1]+"\n")[1].split("\nT")[0]
            points=sorted(tuple(map(float,v)) for v in re.findall(r"X([.\d]+)Y([.\d]+)",group))
            saved=sorted(tuple(float(v) for v in h["center"]) for h in b["holes"].values())
        gold=data["cam"]["enig_estimate"]
        plating=100*(gold["exposed_outer_mm2"]+gold["wall_length_mm"]*1.6)/gold["face_area_mm2"]
        add("cam_snapshot",test is None and n==15 and points==saved and sha(gerber)==data["gerber"]["sha256"]
            and abs(plating-gold["nominal_pct"])<.001,files=n,area_estimate_pct=round(plating,3))
        with (BASE/"Assembly/BOM-Board.csv").open(encoding="utf-8-sig") as stream:
            entries=list(csv.DictReader(stream))
        ids=[r for line in entries for r in line["Designator"].split(",")]
        add("bom",sorted(ids)==sorted(expected) and len(entries)==77,refs=len(ids),codes=len({line["LCSC Part #"] for line in entries}))
        def csvdata(path):
            with (BASE/path).open(encoding="utf-8-sig",newline='') as fp:
                return list(csv.DictReader(fp))
        rear10={f'R{i}'for i in range(73,81)}
        rear47={f'R{i}'for i in range(81,139,3)}
        rear=rear10|rear47
        found={r for r,loc in layout['placements'].items() if loc[3]==2}
        bad=[]
        listed=csvdata('Assembly/Placement.csv')
        for row in listed:
            r=row['Designator']
            x,y,a,side=layout['placements'][r]
            if (row['Layer']!=('Top'if side==1 else 'Bottom') or abs(float(row['EDA_rotation_deg'])-a)>.001
              or math.dist((float(row['Origin_X_mm']),float(row['Origin_Y_mm'])),(x*.0254,y*.0254))>.001):
                bad.append(r)
            if r in rear:
                if row['Footprint']!='R_0805' or row['LCSC']!=('C17414' if r in rear10 else 'C17673'):
                    bad.append(r)
        add("assembly_sides",len(listed)==366 and {r['Designator']for r in listed}==set(expected) and not bad and rear==found,
            top=len(listed)-len(found),bottom=len(found),differences=bad+sorted(rear^found))
        bom_smt=csvdata('Assembly/BOM-SMT.csv')
        refs=[r for row in bom_smt for r in row['Designator'].split(',')]
        full=csvdata('Assembly/CPL-SMT.csv')
        top=csvdata('Assembly/CPL-Top.csv')
        bottom=csvdata('Assembly/CPL-Bottom.csv')
        places={p['Designator']:p for p in listed}
        ok_cpl=all(p['Layer']==places[p['Designator']]['Layer'] and float(p['Rotation'])==float(places[p['Designator']]['EDA_rotation_deg']) and
            all(abs(float(p[axis].removesuffix('mm'))-float(places[p['Designator']][field]))<.0006 for axis,field in [('Mid X','EDA_Mid_X_mm'),('Mid Y','EDA_Mid_Y_mm')])for p in full)
        add("placement_lists",ok_cpl and len(refs)==len(full)==len(set(refs))==344 and sorted(refs)==sorted(r['Designator']for r in full)
            and top==[r for r in full if r['Layer']=='Top'] and bottom==[r for r in full if r['Layer']=='Bottom'] and len(top)==316
            and {r['Designator']for r in bottom}==rear,top=len(top),bottom=len(bottom))
        records=(BASE/'Fabrication/RoboBridge-G4-S2.ipc').read_text(encoding="utf-8-sig").splitlines()
        ipc={}
        for row in records:
            if row[:3] not in ('317','327','367'):continue
            ref,pin=row[20:26].strip(),row[27:31].strip()
            if not ref or ref=='VIA':continue
            key=ref,pin
            if key in ipc:raise ValueError("duplicate pin")
            xy=re.search(r'X\s*(\d+)Y\s*(\d+)X',row)
            ipc[key]=(row[3:20].strip(),row[38:41],*[int(c)*.00254 for c in xy.groups()])
        bad=[]
        plist=csvdata('Documents/Pads.csv')
        for p in plist:
            r,k=p['Designator'],p['Pin']
            net,acc,x,y=ipc[r,k]
            side='Both' if float(p['Drill_mm'] or 0)>0 else 'Bottom' if r in rear else 'Top'
            if (side!=p['Copper_side'] or acc!={'Both':'A00','Top':'A01','Bottom':'A06'}[side] or
                net!=expected[r].get(k,'N/C') or net!=('N/C'if p['Net']=='NC'else p['Net']) or
                max(abs(x-float(p['X_mm'])),abs(y-float(p['Y_mm'])))>.0014):
                bad.append([r,k])
        lower=sum(1 for a in ipc.values()if a[1]=='A06')
        add("ipc_pad_sides",not bad and lower==56 and len(ipc)==len(plist)==1144,bottom_pads=lower,differences=bad)
        with ZipFile(gerber) as gz:
            gp=gz.read('Gerber_BottomPasteMaskLayer.GBP').decode('utf-8-sig')
            flashes=[(int(a)/1e5,int(b)/1e5)for a,b in re.findall(r'X([+-]?\d+)Y([+-]?\d+)D03\*',gp)]
        wanted_centres=[(float(s['X_mm']),float(s['Y_mm']))for s in plist if s['Copper_side']=='Bottom']
        add("bottom_paste",len(flashes)==len(wanted_centres)==56 and all(math.dist(a,b)<.0002 for a,b in zip(sorted(flashes),sorted(wanted_centres))),flashes=len(flashes))
        mon=read(BASE/"Documents/Monitor-tests.json")
        add("monitor_snapshot",all(sha(BASE/("BringUp/RBG4-S2-monitor."+e))==mon[e] for e in ["bin","elf"]),recorded_cases=len(mon["tests"]))
        if args.cli:
            cli=args.cli.resolve(strict=True)
            if cli.suffix.lower() in (".cmd",".bat"):
                raise ValueError("Use source/cli.py or the installed eda-wb executable")
            exe=[sys.executable,"-B",str(cli)] if cli.suffix.lower()==".py" else [str(cli)]
            for cmd in [["selftest"],["pins","pcb/PCB1.epcb2","Checks/S2-pins.json","--pcb","PCB1","--expect-sha256",wanted],
                        ["mechanics","Checks/Mount-intent.json","Checks/Mount-from-drill.json"]]:
                proc=subprocess.run([*exe,"--json",*cmd],cwd=BASE,capture_output=True,timeout=90)
                report=json.loads(proc.stdout)
                if report["schema"]!="easyeda-workbench/v1" or report["command"]!=cmd[0] or report["exit_code"]!=proc.returncode:
                    raise ValueError("Workbench protocol mismatch")
                if proc.returncode==2:raise ValueError(str(report.get("diagnostics")))
                ok=proc.returncode==0 and report["ok"]
                if cmd[0]=="pins":ok=ok and len(report["data"]["pins"])==1135 and report["data"]["input_pinned"]
                add("workbench."+cmd[0],ok,exit_code=proc.returncode)
        code=0 if all(t["passed"] for t in results) else 1
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError,RuntimeError,BadZipFile,ArithmeticError,subprocess.TimeoutExpired) as e:
        code=2
        add("read",False,error=str(e))
    print(json.dumps({"revision":"S2","ok":code==0,"exit_code":code,"scope":"offline design snapshot","checks":results},ensure_ascii=True,indent=2))
    return code
if __name__=="__main__":
    sys.exit(main())
