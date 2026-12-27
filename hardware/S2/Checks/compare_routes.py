"""Read-only comparison for the two saved RoboBridge PCB1 exports. Standard library only."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent
ALL_AXES = "XYZA"
FAMILIES = {
    "command": [a+"_"+s for a in ALL_AXES for s in ("STEP","DIR","EN")],
    "feedback": [a+s for a in ALL_AXES for s in ("A","B","Z","MIN","MAX")],
    "digital": ["DO"+str(i) for i in range(1,9)],
    "bus": ["CAN1H","CAN1L","CAN2H","CAN2L","A485","B485"],
    "usb": ["USB_DP","USB_DM","USB_DPC","USB_DNC"],
    "clock": ["HSE_IN","HSE_OUT"],
}
def parse_pcb(file):
    # LCEDA Pro 4.1.128 stores updates keyed by type and id. Keep the final value.
    data = Path(file).read_bytes()
    items = {}
    pcb = False
    identifiers = set()
    for row in data.decode("utf-8-sig").splitlines():
        if not row.strip():
            continue
        head, payload = row.split("||",1)
        header = json.loads(head)
        kind = header.get("type")
        if payload.endswith("|"):
            payload = payload[:-1]
        if kind == "DOCHEAD":
            doc = json.loads(payload)
            pcb = doc["docType"] == "PCB"
            if pcb:
                identifiers.add(doc["uuid"])
        elif pcb and kind in {"COMPONENT","ATTR","LINE","VIA"}:
            key = (kind,header["id"])
            if payload and payload != "null":
                items[key] = json.loads(payload)
            else:
                items.pop(key,None)
    if len(identifiers)!=1:
        raise ValueError("Expected one PCB document")
    name = {v["parentId"]:v["value"] for (k,_),v in items.items() if k=="ATTR" and v["key"]=="Designator"}
    poses, tracks, vias = {}, [], []
    for (kind,uid), entry in items.items():
        if kind=="LINE" and entry["layerId"] in (1,2,17):
            tracks.append([entry["netName"],entry["layerId"],entry["startX"],entry["startY"],entry["endX"],entry["endY"],entry["width"]])
        elif kind=="VIA":
            vias.append([entry["netName"],entry["centerX"],entry["centerY"]])
        elif kind=="COMPONENT":
            ref = name[uid]
            if ref in poses:
                raise ValueError("Repeated component "+ref)
            poses[ref] = [entry["x"],entry["y"],entry["angle"]%360,entry["layerId"]]
    if not all((tracks,vias,poses)):
        raise ValueError("Incomplete layout data")
    return {"sha256":hashlib.sha256(data).hexdigest(),"placements":poses,"lines":tracks,"vias":vias}

def per_net(data):
    # Retain component and tee splits. Distances are in mm. 10 nm tolerance handles unit serialization.
    nets = defaultdict(Counter)
    joins = defaultdict(list)
    for net,layer,x,y,u,v,_ in data["lines"]:
        length = math.hypot(u-x,v-y)*0.0254
        if length <= 0:
            raise ValueError("Empty segment on "+net)
        rec = nets[net]
        rec["segments"] += 1
        rec[{1:"top_mm",2:"bottom_mm",17:"L4_mm"}[layer]] += length
        rec["length_mm"] += length
        rec["under_025"] += length < .25-1e-5
        rec["under_050"] += length < .50-1e-5
        for a,b,c,d in ((x,y,u,v),(u,v,x,y)):
            joins[net,layer,round(.0254*a,5),round(.0254*b,5)].append(math.atan2(d-b,c-a))
    for (net,layer,x,y),vectors in joins.items():
        if len(vectors)!=2:
            continue
        angle=abs(math.degrees(math.remainder(vectors[0]-vectors[1],math.tau)))
        if abs(180-angle)>.01:
            nets[net]["bends"] += 1
            nets[net]["other_bends"] += abs(angle-135)>.01
    for v in data["vias"]:
        nets[v[0]]["vias"] += 1
    return nets

def summarize(nets,subset=None):
    if subset is None:
        subset=sorted(nets)
    fields = ("length_mm","top_mm","bottom_mm","L4_mm","segments","bends","under_025","under_050","vias","other_bends")
    return {k:round(sum(nets[n][k] for n in subset),4) for k in fields}

def parallel_runs(board):
    """Same-layer, unlike-net lines, aligned for >=5 mm with under 1 mm edge gap.

    Merge adjoining collinear intervals at a fixed width. Includes non-signal lines
    so callers can explicitly choose which groups to compare. Coordinates are
    top view from the lower-left. These are proximity measures, not SI results.
    """
    from itertools import combinations
    strips = defaultdict(list)
    for n, layer, x, y, u, v, w in board["lines"]:
        turn = round(math.atan2(v-y, u-x)*4/math.pi) % 4
        a, b = math.cos(turn*math.pi/4), math.sin(turn*math.pi/4)
        if abs((u-x)*b - (v-y)*a)*.0254 > .00001:
            raise ValueError("Expected 45-degree grid in the RoboBridge PCB")
        p, q = sorted([(x*a+y*b)*.0254,(u*a+v*b)*.0254])
        h = round((y*a-x*b)*.0254, 5)
        strips[layer,turn,n,h,round(w*.0254,5)].append((p,q))
    bundles = defaultdict(list)
    for (layer, turn, n, h, w), pieces in strips.items():
        spans = []
        for p,q in sorted(pieces):
            if spans and p <= spans[-1][1] + .00001:
                spans[-1][1] = max(q,spans[-1][1])
            else:
                spans.append([p,q])
        for p,q in spans:
            if q-p >= 5-.00001:
                bundles[layer,turn].append((h,p,q,w,n))
    out = []
    for (layer,t),spans in bundles.items():
        for (h1,p1,q1,w1,n1),(h2,p2,q2,w2,n2) in combinations(sorted(spans),2):
            gap = round(h2-h1-(w1+w2)*.5,5)
            if n1==n2 or gap>=1.0:
                continue
            start, stop = max(p1,p2), min(q1,q2)
            if stop-start < 5-.00001:
                continue
            h = (h1+h2)*.5
            a,b = math.cos(t*math.pi/4),math.sin(t*math.pi/4)
            out.append((gap,round(stop-start,4),n1,n2,{1:'L1',2:'L6',17:'L4'}[layer],w1,w2,
                        round(start*a-h*b,3),round(start*b+h*a,3),
                        round(stop*a-h*b,3),round(stop*b+h*a,3)))
    return sorted(out)

def spacing_metrics(board):
    rows = parallel_runs(board)
    def usb_pair(r):
        return r[2] in FAMILIES["usb"] and r[3] in FAMILIES["usb"]
    subset = [r for r in rows if not usb_pair(r)]
    counts = {str(t):sum(row[0]<.3 and row[1]>=t for row in subset) for t in (5,10)}
    groups = {}
    for key, signals in FAMILIES.items():
        selected = [r for r in rows if r[2] in signals and r[3] in signals]
        if selected:
            groups[key] = {"min_gap_mm":selected[0][0],"max_parallel_mm":max(r[1] for r in selected)}
    return {"pairs_lt1mm_ge5mm":len(rows), "non_usb_pairs_lt0_30mm_by_min_run_mm":counts,
            "in_group_ge5mm_lt1mm":groups}


def measure(data):
    nets = per_net(data)
    result = {"sha256":data["sha256"],"total":summarize(nets),
              "layers":dict(Counter(x[1] for x in data["lines"])),
              "parallel":spacing_metrics(data),"parts":len(data["placements"]),"ground_vias":nets["GND"]["vias"]}
    for fam,sub in FAMILIES.items():
        if not set(sub).issubset(nets):
            raise ValueError("Missing nets in "+fam)
        result[fam]=summarize(nets,sub)
    return result

def compare(a,b):
    old,new=a["placements"],b["placements"]
    if set(old)!=set(new):
        raise ValueError("Designator sets differ")
    if len(old)!=366 or sum(r.startswith("J") for r in old)!=41:
        raise ValueError("Use the 366-part RoboBridge G4 S1 and S2 projects")
    shifts={r for r in old if math.dist(old[r][:2],new[r][:2])*.0254>.0001}
    angles={r for r in old if old[r][2]!=new[r][2]}
    faces={r for r in old if old[r][3]!=new[r][3]}
    changes=shifts|angles|faces
    return {"previous":measure(a),"current":measure(b),
            "moved_xy":len(shifts),"rotated":len(angles),"layer_changed":len(faces),
            "changed":len(changes),"connector_changes":sorted(r for r in changes if r.startswith("J"))}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pcb",type=Path,default=BASE/"pcb/PCB1.epcb2")
    cli.add_argument("--before",type=Path,help="Optional S1 pcb/PCB1.epcb2")
    cli.add_argument("--check",action="store_true",help="Validate the fixed S2 hash and, if given, the S1 hash")
    args=cli.parse_args()
    try:
        current=parse_pcb(args.pcb)
        report=compare(parse_pcb(args.before),current) if args.before else {"current":measure(current)}
        ok=True
        if args.check:
            ref=json.loads((BASE/"Documents/Route-comparison.json").read_text(encoding="utf8"))
            ok=report["current"]["sha256"]==ref["current"]["sha256"]
            if args.before:
                ok=ok and report["previous"]["sha256"]==ref["previous"]["sha256"]
        print(json.dumps({"ok":ok,"hash_check":args.check,**report},indent=2))
        return 0 if ok else 1
    except (OSError,KeyError,ValueError,TypeError,IndexError) as exc:
        print(json.dumps({"ok":False,"error":str(exc)}))
        return 2
if __name__=="__main__":
    sys.exit(main())
