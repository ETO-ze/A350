"""Synthetic perspective targets for repeatable tests. No hardware connection."""
import math,sys
from pathlib import Path
import cv2 as cv
import numpy as np
from a350 import spec as s
from a350.vision import (ARUCO,SIZE,inspect,fit,write,code_points,print_spec,
    project,rotate,calibrate,image,observe)
from a350.recipe import Recipe
OUT=s.ROOT/"vision"/"example"
TEMP=s.ROOT/"build"/"optical"
K=np.array([[3510.,0.,1228.],[0.,3511.,1019.],[0.,0.,1.]])
D=np.array([-.025,.004,.00025,-.00018,0.])
def tilt(u,v,z=0.):
    return cv.Rodrigues(np.radians(np.array([u,v,z],float)))[0]
R=tilt(.38,-.21,1.3)@np.diag([1.,-1.,-1.])
EYE=np.array([2.,229.,750.])
def model(eye=EYE):
    return K,D,cv.Rodrigues(R)[0],-R@eye
def setup():
    return print_spec("sim-350",K,D,"synthetic")
def poses(where):
    return {k:(*v[:2],0.)for k,v in where.items()}
def layout(loc,drop=False):
    codes=[(k,code_points(k))for k in s.MARKS]
    for i,k in enumerate(("T1","T2"),1):
        if drop or k not in loc:codes.append((30+i,code_points(30+i)))
        if not drop or k not in loc:codes.append((20+i,code_points(20+i)))
        if k in loc:codes.append((10+i,code_points(10+i,loc[k])))
    return codes
def render(codes,seed=0,eye=EYE):
    # Independent high-resolution rasterization of the 36 projected cells.
    # Background is an intentionally featureless test target, not a camera photo.
    rng=np.random.default_rng(seed)
    W,H=SIZE
    frame=np.full((H,W),139,dtype='uint8')
    S=8
    params=model(eye)
    for code,xyz in codes:
        grid=cv.aruco.generateImageMarker(ARUCO,code,6)
        a=xyz[0];vx=(xyz[1]-a)/6;vy=(xyz[3]-a)/6
        points=np.array([[a+vx*(j-1)+vy*(i-1)for j in range(9)]for i in range(9)])
        uv=project(points.reshape(-1,3),*params)
        x0,y0=np.floor(uv.min(axis=0)-3).astype(int)
        x1,y1=np.ceil(uv.max(axis=0)+3).astype(int)
        if x0<0 or y0<0 or x1>=W or y1>=H:raise ValueError(f"target outside field {code}")
        patch=np.full(((y1-y0)*S,(x1-x0)*S),139,dtype='uint8')
        xy=np.rint((uv-[x0,y0])*S-.5).astype(np.int32).reshape(9,9,2)
        def tile(i,j,h,ink):
            p=np.asarray([xy[i,j],xy[i,j+h],xy[i+h,j+h],xy[i+h,j]])
            cv.fillConvexPoly(patch,p,ink)
        tile(0,0,8,237)
        for i,j in zip(*np.nonzero(grid==0)):tile(i+1,j+1,1,19)
        cut=cv.resize(patch,(x1-x0,y1-y0),interpolation=cv.INTER_AREA).astype(float)
        cut=cv.GaussianBlur(cut,(5,5),.73)
        cut+=rng.normal(0,1.2,cut.shape)
        frame[y0:y1,x0:x1]=np.clip(cut,0,255).astype('uint8')
    return frame
def chess(name,u,v,z,dx,dy,dist):
    # Draw individual projected board cells and blur at camera scale.
    im=np.full(SIZE[::-1],225,np.uint8)
    r=tilt(u,v,z)
    t=np.array([dx,dy,dist],float)
    pts=[[[(j-7)*18.,(i-5)*18.,0.]for j in range(15)]for i in range(11)]
    uv=project(np.reshape(pts,(-1,3)),K,D,cv.Rodrigues(r)[0],t)
    assert np.all(uv.min(axis=0)>1) and np.all(uv.max(axis=0)<np.array(SIZE)-1)
    xy=np.rint(uv.reshape(11,15,2)*256).astype(np.int32)
    for i in range(10):
        for j in range(14):
            if (i+j)%2==0:
                quad=np.array([xy[i,j],xy[i,j+1],xy[i+1,j+1],xy[i+1,j]])
                cv.fillConvexPoly(im,quad,21,lineType=cv.LINE_AA,shift=8)
    im=cv.GaussianBlur(im,(7,7),1.)
    assert cv.imwrite(str(name),im)
def calibration_test():
    files=[]
    for n in range(18):
        theta=math.tau*n/18
        f=TEMP/f"checker_{n:02}.png"
        chess(f,17*math.cos(theta+.8),14*math.sin(theta*2),9*math.sin(theta*3),
              89*math.cos(theta),86*math.sin(theta),748+42*math.sin(theta))
        files.append(f)
    data=calibrate(files,"test-serial")
    data['source']="synthetic"
    return data

def simulate(perform_fit=True):
    cv.setNumThreads(3)
    TEMP.mkdir(exist_ok=True,parents=True);OUT.mkdir(exist_ok=True,parents=True)
    d=setup()
    p1={"T1":(-55.832,216.895,.182),"T2":(54.876,239.109,-.23)}
    board=layout(p1);empty=layout({})
    images=[render(empty,j) for j in [1,2,3]]
    d=fit(d,images)
    write(OUT/"Synthetic.json",d)
    scan=[render(board,j)for j in [4,5,6]]
    delivered=[render(layout(poses(s.DROP),True),j)for j in [7,8,9]]
    for file,im in [("Empty",images[0]),("Input",scan[0]),("Output",delivered[0])]:
        assert cv.imwrite(str(OUT/(file+".png")),im)
    before=inspect(d,scan);print("pick",before,flush=True)
    after=inspect(d,delivered,after=3);print("after",after,flush=True)
    assert inspect(d,images)["status"]=="empty"
    assert before["recipe"]["index"]==3
    dev=np.asarray([before["parts"][k]for k in p1])-np.asarray(list(p1.values()))
    e=np.linalg.norm(dev[:,:2],axis=1)
    assert e.max()<.17 and abs(dev[:,2]).max()<.2,dev
    for n,key in enumerate(p1,1):
        one=[render(layout({key:p1[key]}),j)for j in [7,8,9]]
        assert inspect(d,one)["recipe"]["index"]==n
    tests={}
    def blocked(name,images,after=0):
        try:inspect(d,images,after=after)
        except ValueError as e:tests[name]=str(e)
        else:raise AssertionError(name+" was accepted")
    for id in [1,2,3,4,11,12,21,22]:
        blocked("hidden_"+str(id),[render([(k,p)for k,p in board if k!=id])])
    blocked("occluded_empty",[render([(k,p)for k,p in empty if k!=31])])
    blocked("occupied_output",delivered)
    blocked("not_yet_placed",scan,3)
    blocked("drift",[render(board,eye=EYE+[1.,0.,0.])])
    blocked("double_code",[render(board+[(11,code_points(11,(-135.,244.,0)))])])
    blocked("spare_tag",[render(board+[(10,code_points(11,(-135.,244.,0)))])])
    blocked("offset",[render(layout({**p1,"T1":(-55.,217.,0.)}))])
    blocked("angle",[render(layout({**p1,"T2":(55.,239.,2.)}))])
    blocked("unstable",[scan[0],render(layout({**p1,"T1":(-56.4,217.,0.)}))])
    blocked("interrupted",[scan[0],images[0]])
    blocked("bad_shape",[scan[0][1:,:]])
    report={"scope":"synthetic planar targets with lens distortion, quantization and noise",
            "input":before,"delivered":after,"translation_error_mm":e.tolist(),
            "yaw_error_deg":dev[:,2].tolist(),"negative_cases":tests}
    if perform_fit:
        cal=calibration_test()
        rel=abs(np.diag(np.array(cal["matrix"])-K)[:2]/np.diag(K)[:2])
        assert rel.max()<.01
        print("intrinsic",cal["rms_px"],rel)
        df=fit(cal,images)
        report["checker_fit"]={"views":len(df["frames"]),"rms_px":df["rms_px"],
            "relative_focal_error":rel.tolist(),"rescan":inspect(df,scan)}
    return report
if __name__=="__main__":
    stats=simulate("quick"not in sys.argv)
    print(len(stats["negative_cases"]),"negative cases")
    if "quick"not in sys.argv:write(s.ROOT/"verification"/"Vision.json",stats)
