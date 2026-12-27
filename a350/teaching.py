"""Fixture-based teaching, measurement records and guarded replay."""
from pathlib import Path
import csv,json,math,zlib
from . import spec
from .vision import image,read,inspect,observe,calibrate,fit,intrinsic,image_id
from .recipe import Recipe
from .fixtures import fixture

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
def reference_pixels(cal):
    return set(cal.get('setup_frames',[]))|set(cal.get('population',{}).get('reference_frames',[]))
def distinct(images,previous,record,where):
    seen=set(previous)
    for f in images:
        key=image_id(f)
        if key in seen:raise ValueError('repeated pixels in '+where)
        seen.add(key);record.append(key)
        yield f
def camera_images(paths,meta):
    for p in paths:
        if read(p.parent/'Camera.json')!=meta:raise ValueError('camera settings changed')
        yield image(p)
def fresh_burst(cam,cal,seen,count=5):
    # The camera also checks fresh transport block IDs. Exact pixel equality
    # catches a frozen scene buffer being repeatedly transferred under new IDs.
    if cam.meta()!=cal['camera']:raise ValueError('capture metadata changed')
    keys=[]
    images=list(distinct(cam.grab(count),seen,keys,'camera burst'))
    if len(images)!=count or cam.meta()!=cal['camera']:raise ValueError('incomplete or changed camera burst')
    seen.update(keys)
    return images
def measured_views(cal,paths):
    files=list(group(paths))
    if cal.get('source')!='measure':
        yield from map(image,files)
        return
    seen=reference_pixels(cal)|set(cal.get('checks',{}).get('holdout_frames',[]))
    yield from distinct(camera_images(files,cal['camera']),seen,[],'teaching')
def fingerprint(data):
    return f'{zlib.crc32(json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()):08x}'
def commissioned(checker,anchors,pitch=18.,fixture_name='P1'):
    names=list(group(checker));anchorlist=list(group(anchors))
    if not names or not anchorlist:raise ValueError("missing photos")
    info=read(names[0].parent/"Camera.json")
    if info.get("emulated")is not False or info["model"]!="acA2440-35uc"or not info.get("serial"):
        raise ValueError("measured camera required")
    keys=[]
    for _ in distinct(camera_images(names+anchorlist,info),set(),keys,'camera calibration'):pass
    cal=calibrate(names,info["serial"],pitch)
    cal["camera"]=info
    cal['setup_frames']=keys
    if fixture_name!="P1":cal["fixture"]=fixture_name
    layout=fixture(cal)
    for x in anchorlist:
        from .vision import detect
        if set(detect(image(x),layout))!=set(spec.MARKS)|set(layout.witness):
            raise ValueError("use empty nests for reference")
    result=fit(cal,frames(anchorlist))
    if inspect(result,frames(anchorlist))["status"]!="empty":raise ValueError("empty reference")
    return result
def holdout(cal,path):
    # Use separately measured images rather than training frames. No assumed accuracy.
    path=Path(path)
    counts={};worst=[0.,0.];seen=set();used=reference_pixels(cal);copies={}
    with path.open(encoding="utf-8-sig")as f:
        records=list(csv.DictReader(f))
    for row in records:
        k=row["tool"];station=row["station"]
        if k not in spec.PICK or station not in ("pick","drop"):raise ValueError(row)
        src=(path.parent/row["image"]).resolve()
        if read(src.parent/"Camera.json")!=cal["camera"]:raise ValueError("capture metadata")
        if (src,k)in seen:raise ValueError("repeat validation frame")
        seen.add((src,k))
        frame=image(src);key=image_id(frame)
        if key in used:raise ValueError("holdout image used for setup or board reference")
        if (key,k)in copies:raise ValueError("duplicate validation pixels for "+k)
        copies[key,k]=src
        item=observe(cal,frame)
        if k not in item['parts']:raise ValueError("missing validation piece "+k)
        layout=fixture(cal);i=('T1','T2').index(k)
        if (layout.inputs[i]in item['empty'])!=(station=='drop')or (layout.outputs[i]in item['empty'])!=(station=='pick'):
            raise ValueError('check opposite empty pocket '+k)
        if k=='T1'and len(layout.pair)>1:
            from .boardcheck import test
            test(cal,frame,item,station)
        px=item["parts"][k]
        truth=tuple(float(row[z])for z in ("x_mm","y_mm","yaw_deg"))
        nominal=(spec.PICK if station=="pick"else spec.DROP)[k]
        if not math.dist(truth[:2],nominal[:2])<1.1:raise ValueError("wrong fixture")
        a=math.dist(px[:2],truth[:2]);b=abs(px[2]-truth[2])
        if not (a<=.16 and b<=.22):raise ValueError(f"{k} holdout outside limits {a} mm {b} deg")
        key=k+"_"+station;counts[key]=counts.get(key,0)+1
        worst=[max(worst[0],a),max(worst[1],b)]
    if len(counts)!=4 or min(counts.values())<3:raise ValueError("three independent measurements of each tool at each end")
    return {**cal,"checks":{"counts":counts,"max_mm":worst[0],"max_deg":worst[1],
                            "holdout_frames":sorted({key for key,k in copies})}}

def targets(cal,dst):
    from .seating import target
    p=Recipe.from_poses({k:(*v[:2],0)for k,v in spec.PICK.items()},dst)
    for k,i in (('T1',6),('T2',8)):
        target(fixture(cal).name,k,*p.values[i:i+2])

def learn(cal,frames_in):
    # During teaching a metrologically placed reference occupies each output.
    keys=[]
    measured=cal['source']=='measure'
    if measured:
        seen=reference_pixels(cal)|set(cal.get('checks',{}).get('holdout_frames',[]))
        frames_in=distinct(frames_in,seen,keys,'teaching')
    test=inspect(cal,frames_in,after=3)
    if measured and len(keys)<3:raise ValueError('teaching requires three new views')
    if any(abs(v[2])>.25 for v in test["parts"].values()):
        raise ValueError("align destination reference squares with the fixture axes")
    dst={k:v[:2]for k,v in test["parts"].items()}
    targets(cal,dst)
    return {"schema":"A350-teach-1","source":cal["source"],"fingerprint":fingerprint(cal),
            "serial":cal["serial"],"views":test["frames"],"destination":dst,
            **({"teaching_frames":keys} if measured else {}),
            "angular_check_deg":{k:v[2]for k,v in test["parts"].items()}}
def teaching(cal,record):
    if record.get("schema")!="A350-teach-1"or record["fingerprint"]!=fingerprint(cal)or record["serial"]!=cal["serial"]:
        raise ValueError("teaching belongs to another calibration")
    dst=record["destination"]
    if set(dst)!={"T1","T2"}:raise ValueError("both taught stations are required")
    targets(cal,dst)
    return dst
def check_live(cal,record,meta):
    intrinsic(cal)
    if cal.get("source")!="measure"or record.get("source")!="measure"or cal.get("camera")!=meta or meta.get("emulated")is not False:
        raise ValueError("measured camera, serial and ROI required")
    if meta.get('serial')!=cal.get('serial')or meta.get('model')!='acA2440-35uc':
        raise ValueError('calibration or camera identity changed')
    if len(fixture(cal).pair)>1:
        ref=cal.get('population',{})
        if ref.get('source')!='measure'or ref.get('layout')!=cal['fixture']or ref.get('serial')!=cal['serial']:
            raise ValueError('measured board references for this fixture required')
    checks=cal.get("checks",{})
    if not (set(checks.get("counts",{}))=={'T1_pick','T1_drop','T2_pick','T2_drop'} and min(checks["counts"].values())>=3 and
            0<=checks["max_mm"]<=.16 and 0<=checks["max_deg"]<=.22 and record.get("views",0)>=3):
        raise ValueError("incomplete validation or teaching")
    audit_captures(cal,record)
    return teaching(cal,record)
def audit_captures(cal,record):
    stages=[(cal.get('setup_frames',[]),18),(cal.get('checks',{}).get('holdout_frames',[]),6),
            (record.get('teaching_frames',[]),record.get('views',0))]
    if len(fixture(cal).pair)>1:stages.append((cal.get('population',{}).get('reference_frames',[]),12))
    seen=set()
    for group_ids,n in stages:
        if type(group_ids)is not list or len(group_ids)<n or any(type(k)is not str or len(k)!=64 for k in group_ids):
            raise ValueError('capture records incomplete')
        seen.update(group_ids)
    if len(seen)!=sum(len(g)for g,_ in stages):raise ValueError('setup, reference, holdout and teaching frames must differ')
    return seen
def replay(cal,record,frames_in,scale=2):
    check=inspect(cal,frames_in,teaching(cal,record))
    if check["status"]=="empty":return check,None
    j=Recipe(check["recipe"]["index"],tuple(check["recipe"]["values"])).job(controller_scale=scale)
    check.update(controller_scale=scale,seconds_without_settling=round(j.seconds-.95,2),
                 peak_deg_s=j.vmax.round(4).tolist(),peak_deg_s2=j.amax.round(4).tolist())
    return check,j
