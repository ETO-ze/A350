"""Metric, fixed-camera inspection of registered P1 carriers.

Coordinates in mm. Camera extrinsics map station to OpenCV camera space.
Estimates intersect *different height planes* for each fiducial. A missing
item code is never by itself evidence that its pocket is empty.
"""
from dataclasses import asdict
import hashlib
import json,math
from pathlib import Path
import cv2 as cv
import numpy as np
from . import spec as s
from .recipe import Recipe,NAMES
from .fixtures import STANDARD,fixture
SIZE=(2448,2048)
PATTERN=(13,9)
PITCH=18.
ARUCO=cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_50)
def detector():
    p=cv.aruco.DetectorParameters()
    p.cornerRefinementMethod=cv.aruco.CORNER_REFINE_APRILTAG
    p.minMarkerPerimeterRate=.048
    p.maxMarkerPerimeterRate=.52
    p.errorCorrectionRate=.35
    return cv.aruco.ArucoDetector(ARUCO,p)

def image(path):
    im=cv.imdecode(np.fromfile(str(path),dtype=np.uint8),cv.IMREAD_GRAYSCALE)
    if im is None:raise ValueError(f"image not readable: {path}")
    return im

def read(path):return json.loads(Path(path).read_text(encoding="utf-8-sig"))
def write(path,data):
    dest=Path(path);dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
def gray(im):
    if not isinstance(im,np.ndarray)or im.dtype!=np.uint8 or im.shape[:2]!=SIZE[::-1]:
        raise ValueError("use original 2448 x 2048 8-bit frames, fixed ROI")
    if im.ndim==3:im=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
    if im.ndim!=2:raise ValueError("grayscale or BGR")
    return im
def edge_corners(gray_img,corners):
    """Fit all four edges using local greyscale profiles after decoding.

    ArUco's AprilTag detector puts the first pixel centre at (0.5, 0.5).
    Use that convention for all the output coordinates. Keep the unrefined
    code and reject poor edge support, do not infer missing corners/labels.
    """
    axis=np.roll(corners,-1,axis=0)-corners
    length=norm(axis)
    if min(length)<36.:raise ValueError('tag undersampled')
    side=axis/length[:,None]
    normal=np.c_[-side[:,1],side[:,0]]
    frac=np.linspace(.12,.88,33)
    dist=np.arange(-4.5,4.51,.5)
    grid=(corners[:,None,None,:]+axis[:,None,None,:]*frac[None,:,None,None]+
          normal[:,None,None,:]*dist[None,None,:,None]-.5)
    if grid.min()<0 or np.min(np.array(gray_img.shape[::-1])-grid)<1:
        raise ValueError('tag too close to boundary')
    profiles=cv.remap(gray_img,grid.astype('f').reshape(-1,len(dist),2),None,cv.INTER_LINEAR)
    profiles=profiles.astype(float).reshape(4,-1,len(dist))
    contrast=profiles[:,:,:3].mean(axis=2)-profiles[:,:,-3:].mean(axis=2)
    # Centroid across the falling edge. Lens blur affects both sides.
    weight=np.maximum(profiles[:,:,2:-3]-profiles[:,:,3:-2],0.)
    offset=(weight@((dist[2:-3]+dist[3:-2])*.5))/np.maximum(weight.sum(axis=2),1.)
    keep=(contrast>=25.) & (abs(offset-np.median(offset,1)[:,None])<.52)
    if min(keep.sum(1))<27:raise ValueError('insufficient straight-edge support')
    basis=np.column_stack([np.ones_like(frac),frac])
    M=basis[None]*keep[:,:,None]
    H=np.swapaxes(M,1,2)
    ab=np.linalg.solve(H@M,H@offset[:,:,None]).reshape(4,2)
    begin=corners+normal*ab[:,:1]
    line=axis+normal*ab[:,1:2]
    A=np.stack([line,-np.roll(line,1,axis=0)],axis=2)
    b=np.roll(begin,1,axis=0)-begin
    updated=begin+line*np.linalg.solve(A,b[:,:,None])[:,0,:]
    if max(norm(updated-corners))>1.4:raise ValueError('unstable tag edge')
    return updated

def image_id(im):
    """Detect reuse of identical pixel data even after copying or lossless recoding."""
    return hashlib.sha256(np.ascontiguousarray(gray(im))).hexdigest()

def detect(im,layout=STANDARD):
    img=gray(im)
    corners,ids,_=detector().detectMarkers(img)
    found={}
    for i,p in zip(() if ids is None else ids.flatten(),corners):
        k=int(i)
        if k not in layout.allowed:raise ValueError(f"unexpected code {k}")
        if k in found:raise ValueError(f"duplicate code {k}")
        q=p[0].astype(float)
        if not cv.isContourConvex(p) or cv.contourArea(p)<900:raise ValueError(f"bad quadrilateral {k}")
        found[k]=edge_corners(img,q)
    missing=set(s.MARKS)-set(found)
    if missing:raise ValueError(f"missing anchors {sorted(missing)}")
    return found
def rotate(x):
    a=math.radians(x)
    return np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
def square(xy,z,edge,yaw=0):
    two=np.array([[-1,1],[1,1],[1,-1],[-1,-1]],float)*(edge*.5)
    return np.column_stack((np.array(xy)+two@rotate(yaw).T,[z]*4))
def code_points(k,part=None,layout=STANDARD):
    if k in s.MARKS:return square(s.MARKS[k],.2,s.MARK_MM)
    if k in layout.witness:
        x,y,z=layout.witness[k];return square((x,y),z,12)
    t,edge,dx,dy,z=layout.pieces[k]
    if part is None:part=(*s.PICK[t][:2],0.)
    x,y,r=part
    return square(rotate(r)@[dx,dy]+[x,y],z,edge,r)
ANCHORS=np.vstack([code_points(k)for k in s.MARKS])
def norm(v):return np.linalg.norm(v,axis=-1)

def intrinsic(data):
    if not isinstance(data,dict)or data.get("schema")!="A350-cal-1"or data.get("shape")!=list(SIZE):
        raise ValueError("unknown camera record")
    K=np.array(data["matrix"],float);D=np.array(data["dist"],float)
    if K.shape!=(3,3) or D.shape!=(5,)or not np.all(np.isfinite(np.r_[K.ravel(),D])):
        raise ValueError("camera matrix")
    if not(2980<K[0,0]<3920 and 2980<K[1,1]<3920 and abs(K[0,0]/K[1,1]-1)<.012
           and abs(K[0,2]-1224)<185 and abs(K[1,2]-1024)<160
           and np.allclose(K[2],[0,0,1])and K[0,1]==K[1,0]==0):
        raise ValueError("wrong ROI, focal length or principal point")
    return K,D
def project(P,K,D,r,t):
    return cv.projectPoints(np.asarray(P,float),r,t,K,D)[0].reshape(-1,2)
def rays(P,z,K,D,r,t):
    A=cv.Rodrigues(r)[0]
    c=-(A.T@t).reshape(3)
    pix=cv.undistortPoints(np.asarray(P,float).reshape(-1,1,2),K,D).reshape(-1,2)
    v=np.column_stack((pix,np.ones(len(pix))))@A
    if not np.all(v[:,2]<-.85):raise ValueError("non-downward viewing ray")
    return (c+(z-c[2])/v[:,2:]*v)[:,:2]
def sweep_bounds(K,D,r,t,layout=STANDARD):
    allp=[code_points(k,layout=layout)for k in layout.allowed]
    allp.extend([code_points(k,(*s.DROP[u][:2],0),layout)for k,(u,*_)in layout.pieces.items()])
    if layout.name=='C6':
        # Include each 10 mm screw ROI and its positioning allowance.
        # Baseline V03 cuts off both -X heads at the drop pocket.
        for src in (s.PICK,s.DROP):
            x,y,_=src['T1']
            allp.append(square((x,y),29.5,105.6,0.))
            u,v,_=src['T2']
            allp.append(square((u,v+15.),26.,18.6,0.))
            allp.append(square((u,v),s.FLOOR['T2']-.05,16.,0.))
    uv=project(np.vstack(allp),K,D,r,t)
    return float(np.min([uv.min(),(np.array(SIZE)-uv).min()]))
def locate(data,found,*,baseline=False):
    K,D=intrinsic(data)
    observed=np.vstack([found[k]for k in s.MARKS])
    ok,r,t=cv.solvePnP(ANCHORS,observed,K,D,flags=cv.SOLVEPNP_ITERATIVE)
    if not ok:raise ValueError("station pose")
    err=norm(project(ANCHORS,K,D,r,t)-observed)
    rms=float(np.sqrt(np.mean(err**2)))
    if not(rms<.72 and err.max()<1.35):raise ValueError(f"anchor residual {rms:.3f}px, check target positions")
    A=cv.Rodrigues(r)[0];cam=-(A.T@t).reshape(3)
    if not(norm(cam[:2]-[0,230])<32 and 686<cam[2]<823 and A[2,2]<-.996):
        raise ValueError("camera pose outside bracket allowance")
    margin=sweep_bounds(K,D,r,t,fixture(data))
    if not margin>26:raise ValueError("marker too close to image boundary")
    if not baseline:
        ref=data.get("reference",{})
        refpx=np.asarray(ref.get("pixels",[]),float)
        if refpx.shape!=(16,2) or not (norm(refpx-observed).max()<1.65):
            raise ValueError("camera moved since commissioning")
    return K,D,r,t,{"origin_mm":cam.tolist(),"rms_px":rms,"worst_px":float(err.max()),
                    "edge_px":margin,"pixels":observed.tolist()}
def print_spec(serial,K,d,mode="measure"):
    return {"schema":"A350-cal-1","shape":list(SIZE),"serial":serial,
            "matrix":np.asarray(K).tolist(),"dist":np.asarray(d).reshape(-1).tolist(),"source":mode}
def fit(data,frames):
    # Capture with a fixed head, no retuning between calibration and inspection.
    records=[]
    for fr in frames:
        f=detect(fr,fixture(data))
        records.append(locate(data,f,baseline=True)[-1])
    if len(records)<3:raise ValueError("at least three independent anchor images")
    pts=np.array([n["pixels"]for n in records]);mean=pts.mean(axis=0)
    if not norm(pts-mean).max()<.7:raise ValueError("station or camera moved during setup")
    data=dict(data,reference={**records[0],"pixels":mean.tolist(),"frames":len(records)})
    return data

def checker_objects(pitch):
    X,Y=np.meshgrid(np.arange(PATTERN[0]),np.arange(PATTERN[1]))
    return np.column_stack((X.ravel(),Y.ravel(),np.zeros(X.size))).astype(np.float32)*pitch

def calibrate(files,serial,pitch_mm=PITCH):
    if not 17.95<=pitch_mm<=18.05 or not str(serial).strip():raise ValueError("printed pitch or serial")
    obj=checker_objects(pitch_mm);points=[];names=[]
    for name in files:
        ok,c=cv.findChessboardCornersSB(gray(image(name)),PATTERN,flags=cv.CALIB_CB_NORMALIZE_IMAGE)
        if not ok:raise ValueError(f"checker not found in {name}")
        points.append(c);names.append(Path(name).name)
    if len(points)<15:raise ValueError("minimum 15 different checker views")
    allp=np.asarray(points).reshape(-1,2)
    if not(np.all(allp.min(axis=0)<.16*np.array(SIZE))and np.all(allp.max(axis=0)>.84*np.array(SIZE))):
        raise ValueError("cover corners of frame")
    result,K,D,R,T=cv.calibrateCamera([obj]*len(points),points,SIZE,None,None,
                                     flags=cv.CALIB_FIX_K3)
    errs=[float(np.sqrt(np.mean(norm(project(obj,K,D,r,t)-p.reshape(-1,2))**2)))
          for p,r,t in zip(points,R,T)]
    normals=np.array([cv.Rodrigues(r)[0][:,2]for r in R])
    if not(np.all(np.ptp(normals[:,:2],axis=0)>.33)and result<.38 and max(errs)<.62):
        raise ValueError("insufficient angular diversity or calibration residual too high")
    data=print_spec(str(serial),K,D)
    intrinsic(data)
    data.update(rms_px=result,checker_pitch_mm=pitch_mm,
                frames=[dict(name=n,rms_px=x)for n,x in zip(names,errs)])
    return data

def rigid(q,edge):
    centre=q.mean(axis=0)
    vx=(q[1]+q[2]-q[0]-q[3])*.5
    vy=(q[0]+q[1]-q[2]-q[3])*.5
    yaw=math.degrees(math.atan2(vy[0]-vx[1],vx[0]+vy[1]))
    residual=norm(q-square(centre,0.,edge,yaw)[:,:2]).max()
    if not residual<.26:raise ValueError("measured square scale or skew")
    return centre,yaw
def dual_pose(pair,observed,layout):
    # The 48 mm baseline carries more yaw information than either 12 mm code.
    # Require both full squares to agree with one rigid transform.
    pts=np.vstack([observed[k]for k in pair])
    local=np.vstack([code_points(k,(0,0,0),layout)[:,:2]for k in pair])
    a=local-local.mean(axis=0);b=pts-pts.mean(axis=0)
    yaw=math.degrees(math.atan2((a[:,1]*b[:,0]-a[:,0]*b[:,1]).sum(),(a*b).sum()))
    shift=pts.mean(axis=0)-rotate(yaw)@local.mean(axis=0)
    residual=norm(pts-(local@rotate(yaw).T+shift)).max()
    if residual>=.22:raise ValueError("B99 marker separation or alignment")
    return (*map(float,shift),yaw)
def observe(data,frame,*,projection=None):
    layout=fixture(data)
    ids=detect(frame,layout)
    K,D,r,t,diag=locate(data,ids)
    if projection is not None:projection.extend((K,D,r,t))
    poses={};empty=[];double={}
    for k,q in ids.items():
        if k in s.MARKS:continue
        if k in layout.witness:
            x,y,z=layout.witness[k]
            centre,yaw=rigid(rays(q,z,K,D,r,t),12.)
            if not(norm(centre-[x,y])<.48 and abs(yaw)<1.6):raise ValueError(f"empty witness {k} out of place")
            empty.append(k)
        else:
            tool,w,dx,dy,z=layout.pieces[k]
            world=rays(q,z,K,D,r,t)
            centre,yaw=rigid(world,w)
            if tool=='T1'and len(layout.pair)==2:
                double[k]=world
                continue
            xy=centre-rotate(yaw)@[dx,dy]
            poses[tool]=(*map(float,xy),yaw)
    if double:
        if set(double)!=set(layout.pair):raise ValueError("incomplete B99 marker pair")
        poses['T1']=dual_pose(layout.pair,double,layout)
    return {"ids":sorted(ids),"empty":sorted(empty),"parts":poses,"rms_px":diag["rms_px"],
            "edge_px":diag["edge_px"],"origin_mm":diag["origin_mm"]}

def inspect(data,frames,drops=None,*,after=0):
    layout=fixture(data)
    obs=[];results=[]
    for f in frames:
        params=[];o=observe(data,f,projection=params)
        if layout!=STANDARD and 'T1'in o['parts']:
            from .boardcheck import test
            results.append(test(data,f,o,'drop'if after else'pick',projection=params))
        obs.append(o)
    result=_occupancy(layout,obs,drops,after)
    if results:
        def scores(index):
            block=[row for decision in results for row in decision[index:index+4]]
            if len(block)!=4*len(results):raise ValueError('missing windows')
            return {'windows_per_frame':4,'frames':len(results),'lowest_match':min(r[0]for r in block),
                    'least_advantage_over_empty':min(r[2]for r in block)}
        if layout.name=='C6':
            result['lid_check']=scores(0)
            result['screw_head_check']=scores(4)
            result['unobserved']=['weight','contents','thread engagement','preload']
        else:result['board_check']=scores(0)
    return result
def _occupancy(layout,obs,drops=None,after=0):
    if not obs:raise ValueError("missing frames")
    if any(x["ids"]!=obs[0]["ids"]for x in obs):raise ValueError("inconsistent occupancy")
    empty=set(obs[0]["empty"]);present=set(obs[0]["parts"]);poses={}
    if after and (after not in NAMES or present!=set(NAMES[after])):
        raise ValueError("delivered piece identification mismatch")
    for i,k in enumerate(("T1","T2"),1):
        if k in present:
            pos=np.asarray([o["parts"][k]for o in obs]);p=np.median(pos,axis=0)
            if not (norm(pos[:,:2]-p[:2]).max()<.19 and abs(pos[:,2]-p[2]).max()<.30):
                raise ValueError("unstable part pose "+k)
            poses[k]=tuple(map(float,p))
            if after and not(norm(p[:2]-s.DROP[k][:2])<.72 and abs(p[2])<.8):
                raise ValueError("delivery out of tolerance "+k)
            if after and drops is not None and not norm(p[:2]-np.asarray(drops[k])[:2])<.72:
                raise ValueError("delivery misses taught position "+k)
        should_input=bool(after) or k not in present
        should_output=not after or k not in present
        if (layout.inputs[i-1]in empty)!=should_input:raise ValueError("input not positively identified "+k)
        if (layout.outputs[i-1]in empty)!=should_output:raise ValueError("output not positively identified "+k)
    plan=Recipe.from_poses(poses,drops)if present and not after else None
    from .seating import seat,require,OBSERVED,target
    margins={}
    for k in sorted(poses):
        loc=(s.DROP if after else s.PICK)[k]
        name=seat(layout.name,k)
        def side(q):
            u,v,a=map(float,q)
            return require(name,(u-loc[0],v-loc[1],a),OBSERVED,'delivered' if after else 'input')
        # Check every exposure and the coordinate-wise median independently.
        margin=min([side(poses[k]),*[side(o['parts'][k])for o in obs]])
        margins[k]={'seat':name,'observed_lower_mm':margin}
        if plan:
            i=6 if k=='T1'else 8
            margins[k]['planned_drop_lower_mm']=target(layout.name,k,*plan.values[i:i+2])
    return {"seat_screen":margins,**({"fixture":layout.name}if layout!=STANDARD else {}),"status":"delivered"if after else "ready"if plan else "empty",
            "recipe":asdict(plan)if plan else None,"parts":poses,"frames":len(obs),
            "ids":obs[0]["ids"],"max_rms_px":max(o["rms_px"]for o in obs),
            "min_edge_px":min(o["edge_px"]for o in obs)}
