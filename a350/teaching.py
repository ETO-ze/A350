"""Fixture-based teaching, measurement records and guarded replay."""
from pathlib import Path
import csv,json,math,zlib
from . import spec
from .vision import image,read,inspect,observe,calibrate,fit,intrinsic
from .recipe import Recipe

def group(paths):
    for p in paths:
        d=Path(p)
        if d.is_file():yield d
        elif d.is_dir():
            names=sorted(x for x in d.iterdir()if x.suffix.lower()in {".png",".bmp",".tiff",".tif"})
            if not names:raise ValueError(f"empty capture {d}")
            yield from names
        else:raise FileNotFoundError(d)
def frames(paths):
    return (image(f)for f in group(paths))
def fingerprint(data):
    return f'{zlib.crc32(json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()):08x}'
def commissioned(checker,anchors,pitch=18.):
    names=list(group(checker));anchorlist=list(group(anchors))
    info=read(names[0].parent/"Camera.json")
    if info.get("emulated")is not False or info["model"]!="acA2440-35uc"or not info.get("serial"):
        raise ValueError("measured camera required")
    for path in names+anchorlist:
        if read(path.parent/"Camera.json")!=info:raise ValueError("changed camera or image geometry")
    cal=calibrate(names,info["serial"],pitch)
    cal["camera"]=info
    for x in anchorlist:
        from .vision import detect
        if set(detect(image(x)))!=set(spec.MARKS)|set(spec.WITNESS):
            raise ValueError("use empty nests for reference")
    result=fit(cal,frames(anchorlist))
    if inspect(result,frames(anchorlist))["status"]!="empty":raise ValueError("empty reference")
    return result
def holdout(cal,path):
    # Use separately measured images rather than training frames. No assumed accuracy.
    path=Path(path)
    counts={};worst=[0.,0.];seen=set()
    with path.open(encoding="utf-8-sig")as f:
        records=list(csv.DictReader(f))
    for row in records:
        k=row["tool"];station=row["station"]
        if k not in spec.PICK or station not in ("pick","drop"):raise ValueError(row)
        src=(path.parent/row["image"]).resolve()
        if read(src.parent/"Camera.json")!=cal["camera"]:raise ValueError("capture metadata")
        if (src,k)in seen:raise ValueError("repeat validation frame")
        seen.add((src,k))
        px=observe(cal,image(src))["parts"][k]
        truth=tuple(float(row[z])for z in ("x_mm","y_mm","yaw_deg"))
        nominal=(spec.PICK if station=="pick"else spec.DROP)[k]
        if not math.dist(truth[:2],nominal[:2])<1.1:raise ValueError("wrong fixture")
        a=math.dist(px[:2],truth[:2]);b=abs(px[2]-truth[2])
        if not (a<=.16 and b<=.22):raise ValueError(f"{k} holdout outside limits {a} mm {b} deg")
        key=k+"_"+station;counts[key]=counts.get(key,0)+1
        worst=[max(worst[0],a),max(worst[1],b)]
    if len(counts)!=4 or min(counts.values())<3:raise ValueError("three independent measurements of each tool at each end")
    return {**cal,"checks":{"counts":counts,"max_mm":worst[0],"max_deg":worst[1]}}

def learn(cal,frames_in):
    # During teaching a metrologically placed reference occupies each output.
    test=inspect(cal,frames_in,after=3)
    if any(abs(v[2])>.25 for v in test["parts"].values()):
        raise ValueError("align destination reference squares with the fixture axes")
    dst={k:v[:2]for k,v in test["parts"].items()}
    Recipe.from_poses({k:(*p[:2],0)for k,p in spec.PICK.items()},dst)
    return {"schema":"A350-teach-1","source":cal["source"],"fingerprint":fingerprint(cal),
            "serial":cal["serial"],"views":test["frames"],"destination":dst,
            "angular_check_deg":{k:v[2]for k,v in test["parts"].items()}}
def teaching(cal,record):
    if record.get("schema")!="A350-teach-1"or record["fingerprint"]!=fingerprint(cal)or record["serial"]!=cal["serial"]:
        raise ValueError("teaching belongs to another calibration")
    dst=record["destination"]
    if set(dst)!={"T1","T2"}:raise ValueError("both taught stations are required")
    Recipe.from_poses({k:(*p[:2],0)for k,p in spec.PICK.items()},dst)
    return dst
def check_live(cal,record,meta):
    intrinsic(cal)
    if cal.get("source")!="measure"or record.get("source")!="measure"or cal.get("camera")!=meta or meta.get("emulated")is not False:
        raise ValueError("measured camera, serial and ROI required")
    checks=cal.get("checks",{})
    if not (len(checks.get("counts",{}))==4 and min(checks["counts"].values())>=3 and
            0<=checks["max_mm"]<=.16 and 0<=checks["max_deg"]<=.22 and record.get("views",0)>=3):
        raise ValueError("incomplete validation or teaching")
    return teaching(cal,record)
def replay(cal,record,frames_in,scale=2):
    check=inspect(cal,frames_in,teaching(cal,record))
    if check["status"]=="empty":return check,None
    j=Recipe(check["recipe"]["index"],tuple(check["recipe"]["values"])).job(controller_scale=scale)
    check.update(controller_scale=scale,seconds_without_settling=round(j.seconds-.95,2),
                 peak_deg_s=j.vmax.round(4).tolist(),peak_deg_s2=j.amax.round(4).tolist())
    return check,j
