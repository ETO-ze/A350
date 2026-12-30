"""108.96 s of independent studio samples. Camera cuts at integer frames."""
import json
import math
from pathlib import Path
import numpy as np
from drive_story import TAKES as DRIVE,spin,REF,END

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'mechanical/Interface/Q26/Station'
CACHE=ROOT/'build/blender/Q26/cell'
FILE=ROOT/'blender/A350-Q26-Cell.blend'
PRIMARY=FILE.parent/'A350-S48.blend'
# The released night film includes exact actor transforms for clean checkouts.
RIG=(json.loads((CACHE/'ref.json').read_bytes()) if (CACHE/'ref.json').is_file()
     else json.loads((ROOT/'simulation/data/LabRig.json').read_bytes())['rig'])
HUB='Q26   /   Programme'
FRAME_COUNT=2725
WIDTH,HEIGHT=1600,900
# Eye, aim, focal length and native frame for optional stills.
CARDS={
    'Q26Cell':((-1545,-1253,848),(-17,87,245),59,880),
    'Q26Side':((1462,-927,705),(21,77,236),61,874),
    'Q26Low':((-455,-400,135),(-274,-115,59),69,1),
    'Q26Lift':((-521,-310,190),(-254,-91,155),63,575),
    'Q26Lines':((-491,-611,267),(-271,-120,34),51,879),
    'Q26Carry':((-460,-69,232),(-66,190,149),59,887),
    'Q26Suction':((403,404,171),(58,239,70),66,2060),
    'Q26Cabinet':((-1904,-3250,1250),(0,91,-54),36,880),
    'Q26End':((1503,-1770,1021),(0,91,216),61,2271),
    'Q26Hero':((1521,637,705),(0,121,257),55,881),
    'Q26Hand':((-537,137,201),(-65,161,130),60,879),
    'Q26Up':((1546,80,783),(27,100,266),49,911),
    'Q26Gold':((1513,-516,735),(17,105,278),54,916),
    'Q26Step':((-1590,516,738),(-58,76,261),53,911),
    'Q26Tray':((953,1270,542),(0,97,249),50,897),
    'Q26Grasp':((-374,494,168),(-56,202,90),66,869),
    'Q26Base':((96,-616,291),(-237,-92,72),66,19),
    'Q26Bench':((-671,-836,354),(-205,-25,142),57,479)}
# Program camera. The alternate locked overview is available in the scene.
REPLACE={
    'Cell':(36,(-1914,-3440,1126),(0,92,-45),6,.06,''),
    'Y21':(63,(-581,-684,307),(-286,-117,58),7,.09,''),
    'Park':(56,(1340,-1330,831),(0,84,241),-9,.07,''),
    'Approach':(55,(-1278,-1223,788),(-128,35,213),6,.095,''),
    'T1Seat':(64,(-594,-412,246),(-267,-89,138),-6,.105,''),
    'T1Out':(56,(-1340,-1241,737),(-116,34,241),9,-.035,''),
    'WristLoop':(61,(-495,-155,137),(-54,164,106),5,.035,'6'),
    'Fingers':(56,(-468,-130,196),(-66,179,95),6,.05,''),
    'Land':(52,(-667,368,242),(-224,148,103),-8,.046,''),
    'T2Release':(59,(585,-505,219),(267,-60,155),-6,.062,''),
    'Carry':(53,(1521,637,705),(0,121,272),-4,-.035,''),
    'T1Release':(67,(-572,-393,226),(-267,-95,137),8,.05,''),
    'Withdraw':(59,(-1261,-1173,594),(-107,50,232),-7,-.11,''),
    'Yaw':(53,(126,-651,321),(-4,-40,122),9,.07,''),
    'Turn':(60,(1295,-1010,700),(56,91,223),-7,.09,''),
    'Transfer':(60,(1570,-761,725),(73,85,245),4,.048,''),
    'Whole':(36,(-1444,-3786,1105),(0,98,-53),5,-.05,'')}
CUTS=[(t,{'Y21':'Low run','WristLoop':'YT1 follow'}.get(n,n),*REPLACE.get(n,args))
      for t,n,*args in DRIVE]
# Hold shots of service access and of the shoulder; no change to machine timing.
CUTS.extend([(1512,'Station',59,(-85,-437,137),(-269,-105,93),5,.018,''),
             (4704,'Lifted',65,(-609,-369,182),(-264,-102,207),6,-.06,''),
             (5560,'Shoulder',76,(709,-170,387),(42,12,232),5,.015,'Y12')])
CUTS.sort()
assert all(a[0]%4==0 for a in CUTS)
def shot(t):
    i=max(j for j,row in enumerate(CUTS)if row[0]<=t)
    return i,(CUTS[i+1][0]if i+1<len(CUTS)else END)
def camera_at(t,Q,bases):
    i,e=shot(t)
    s,name,lens,p,a,turn,push,tag=CUTS[i]
    x=(t-s)/(e-4-s)
    f=x*x*(3.-2.*x)
    az=0.
    v=np.array(a,float)
    ray=np.array(p,float)-v
    if name in ('Fingers','Land','T1Release','T2Release'):
        gain={'Fingers':.72,'Land':.64,'T1Release':.66,'T2Release':.63}[name]
        head='T2'if name.startswith('T2')else'T1'
        v[2]+=gain*(bases[head][t,2,3]-304.)
    if tag:
        az=14.4702941*(-1.)-Q[t,0]
        if tag=='Y12':v=spin(az,v)
        else:v=bases[tag][t,:3,3]+spin(az,v-np.array(REF[tag]))
    return i+1,name,v+spin(az+f*turn,ray)*(1.-f*push),v,lens

def build_camera(sc,c):
    from core import V,camera
    from arm_scene import key
    from drive_scene import scalar
    with np.load(CACHE/'cell.npz')as data:
        q=data['q']
        anchors={k:data['F'+k]for k in ('6','T1','T2')}
    with np.load(ROOT/'build/blender/Drive-Check.npz')as data:anchors['L22']=data['L22']
    t=np.arange(0,len(q),4)
    assert len(t)==sc.frame_end==FRAME_COUNT
    v=[camera_at(i,q,anchors)for i in t]
    cam=camera(HUB,v[0][2],v[0][3],c,v[0][4])
    cam.rotation_mode='QUATERNION'
    p=np.array([V(x[2])for x in v])
    r=np.array([(V(x[3])-V(x[2])).to_track_quat('-Z','Y')for x in v])
    for i in range(1,len(r)):
        if r[i-1]@r[i]<0:r[i]*=-1.
    for j in range(3):key(cam,'location',j,t/4+1,p[:,j])
    for j in range(4):key(cam,'rotation_quaternion',j,t/4+1,r[:,j])
    scalar(cam.data,'lens',np.repeat([x[4]for x in v],4)[:len(q)])
    # Hold at editorial cuts. Prevent a lens flying through the machine
    # during subframe evaluation. The robot itself remains continuous.
    jumps={x[0]//4 for x in CUTS[1:]}
    for owner in (cam,cam.data):
        a=owner.animation_data
        for f in a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves:
            for pt in f.keyframe_points:
                if int(pt.co[0])in jumps:pt.interpolation='CONSTANT'
    for j,(tick,name,*_)in enumerate(CUTS):
        sc.timeline_markers.new(f'Q{j+1:02}   |   '+name,frame=1+tick//4)
    cam.data.passepartout_alpha=1.
    return cam
