"""Editorial map between 25 fps A350 laboratory film and the 100 Hz programme.

The 8 second opening is a dolly around a single pose. Every subsequent
shot advances by four 10 ms controller samples per 25 Hz picture. The
overlap between camera positions is an edit, never an arm command.
"""
from pathlib import Path
from math import sin,cos,radians,pi
import json,hashlib,csv,os
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'blender/A350-Q26-Cell.blend'
FILE=ROOT/'blender/A350-Lab.blend'
EXTRA=ROOT/'blender/A350-Lab-Full.blend'
REF=ROOT/'mechanical/Interface/Q26/Station'
DATA=ROOT/'simulation/data'
TMP=ROOT/'build/blender/Lab'
PATH=DATA/'cycle.csv'
VW,VH=1080,1440
BW,BH=1920,1080
FPS=25
FRAMES=2725
HEADER=200
BLEND=10
# Name / input tick / length in frames / chapter and optional closed caption.
TAKES=[
 ('Form',3520,HEADER,'红金与黑钛','A350   /   六轴桌面工作站  ·  数字样机'),
 ('Run',1612,71,'低位线束','左工具座下，22 条管线共用低位通道。'),
 ('Seat',1896,89,'取夹爪','腕部与左侧 T1 对接。'),
 ('Lift',2252,51,'离座','钩指、开关与分线板随工具一起离座。'),
 ('Arm',2504,94,'肩轴','S48 是选装助力机构。实际推力待测。'),
 ('Close',2984,86,'夹取','两侧钩指从横梁下方合拢。'),
 ('Grip',3328,70,'试提','先试提，再把六槽盒移出底座。'),
 ('Move',3608,77,'移送','线束跟随前臂与腕部转向。'),
 ('Drop',3996,83,'放置','落入左侧定位座，卸载后张开。'),
 ('Return',5100,93,'归还夹爪','把 T1 放回左侧支座，腕部沿轴线退出。'),
 ('Turn',5764,114,'转台','底座带动机械臂转向右侧。'),
 ('Lock',6740,94,'取吸具','接合右侧 T2，双吸盘朝下。'),
 ('Wrist',7172,89,'腕部','气管随腕部抬起，吸具转向试片。'),
 ('Touch',7972,74,'接触','两只吸盘落在平整试片的接触区。'),
 ('Vacuum',8268,64,'提片','吸附后试提。画面未模拟杯唇变形。'),
 ('Travel',8524,91,'转运','轻薄试片移向目标座。'),
 ('Settle',9040,88,'卸片','试片落座后释放。'),
 ('Release',10136,77,'工具复位','两套工具各自归位。'),
 ('End',10444,114,'工作站','回到待机位。整机尚待实物装配和负载验证。')]
TOTAL=sum(v[2]for v in TAKES)
STARTS=tuple(int(x)for x in np.cumsum([1,*[v[2]for v in TAKES]]))
assert STARTS[-1]==TOTAL+1 and 10444+113*4==10896
STAGES=('Line','Palette','Clay','Beauty')
STOPS=(1,42,83,124,HEADER+1)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def out_cache(full=False):
    p=EXTRA if full else FILE
    return Path(os.environ.get('A350_FRAME_CACHE',ROOT/'build'))/'Lab'/sha(p)[:14]
def take(f):
    assert 1<=f<=TOTAL
    i=int(np.searchsorted(STARTS,f,'right'))-1
    n,t,count,_,_=TAKES[i]
    k=f-STARTS[i]
    return i,n,(t if not i else t+4*k),k/(count-1)
def clips():
    return [take(f)[2]for f in range(1,TOTAL+1)]
def track():
    with PATH.open(encoding='utf-8-sig',newline='')as file:rows=list(csv.DictReader(file))
    assert [int(r['tick'])for r in rows]==list(range(10897))
    return rows
def source(f,index):
    if index=='Beauty':return 1<=f<=TOTAL
    i=STAGES.index(index)
    return max(1,STOPS[i]-BLEND)<=f<STOPS[i+1]+BLEND

def smooth(x):return x*x*(3.-2.*x)
def spin(angle,delta):
    t=radians(angle);c,s=cos(t),sin(t)
    x,y,z=delta
    return np.array([x*c-y*s,x*s+y*c,z])
def view(fi,rows):
    i,n,t,u=take(fi)
    v=smooth(u)
    a=.36*u+.64*v
    r=rows[t]
    pos=np.array([float(r[k])for k in ('Xw','Yw','Zw')])
    yaw=float(r['J1'])
    def eye(p,at,lens,fstop,arc=0.,push=0.,follow=(0,0,0),bias=0.):
        target=np.array(at,dtype=float)
        ray=spin((a-.5)*arc,np.array(p)-target)*(1.-push*(a-.5))
        target+=np.array(follow)
        return target+ray,target,lens,fstop,np.linalg.norm(ray)+bias
    if n=='Form':
        aim=np.array([7.,96.,270.])+[0,6.*a,25.*(1.-a)]
        ray=spin(-52.+72.*a,(1385.-198.*a,0.,354.-173.*a))
        return aim+ray,aim,55.2,.235,np.linalg.norm(ray)-13.
    if n=='Run':return eye((-507,-473,118),(-273,-116,70),68.,.97,12.,.14,(0,0,28.*a),-5.)
    if n=='Seat':return eye((-553,201,114),(-267,-77,171),72.,.91,-10.,.093,(0,0,(pos[2]-304.)*.75))
    if n=='Lift':return eye((-58,-448,143),(-267,-101,100),58.,.81,8.,-.04,(0,0,(pos[2]-304.)*.83))
    if n=='Arm':
        # The camera axis stays on the outer side of J2 during the turn.
        at=spin(-yaw,(36.,29.,263.))
        ray=spin(-yaw-13.+24.*a,(759.,-395.,154.))*(1.+.15*a)
        return at+ray,at,58.5,.48,np.linalg.norm(ray)-45.
    if n=='Close':return eye((-357,454,129),(-58,218,83),73.,.90,-6.,.08,(0,0,(pos[2]-304.)*.47),-4.)
    if n=='Grip':return eye((-516,395,194),(-61,189,94),69.,.85,9.,-.1,(0,0,(pos[2]-304.)*.79))
    if n=='Move':return eye((1325,409,606),(-44,90,263),54.,.30,-12.,-.025,(0.,0.,18.*a),18.)
    if n=='Drop':return eye((-642,274,169),(-210,154,88),66.,.86,-11.,.018,(0,0,(pos[2]-304.)*.40))
    if n=='Return':return eye((-692,67,156),(-267,-77,156),77.,.72,12.,-.15,(0,0,(pos[2]-304.)*.53))
    if n=='Turn':return eye((1332,-843,713),(6,48,268),52.,.293,13.,.086,(0,0,-32.*a),-100.)
    if n=='Lock':return eye((675,114,115),(267,-73,155),76.,.92,10.,.10,(0,0,(pos[2]-304.)*.61))
    if n=='Wrist':
        at=pos+np.array([0.,-14.,-189.])
        ray=spin(-12.+25.*a,(419.,-305.,45.))
        return at+ray,at,57.,.79,np.linalg.norm(ray)-24.
    if n=='Touch':return eye((298,482,126),(55,238,77),65.,.84,7.,.083,(0,0,(pos[2]-265.)*.73))
    if n=='Vacuum':return eye((365,504,119),(55,239,75),71.,.91,5.,-.135,(0,0,(pos[2]-265.)*.79))
    if n=='Travel':return eye((1324,321,498),(40,115,277),55.,.292,16.,-.07)
    if n=='Settle':return eye((565,376,132),(214,155,81),67.,.88,-14.,.07,(0,0,(pos[2]-265.)*.47))
    if n=='Release':return eye((638,-374,167),(266,-52,143),76.,.79,11.,-.03)
    if n=='End':return eye((1433,-1583,696),(0,93,53),39.,.31,-11.,-.28,(0,0,-93.*a),-150.)
    raise KeyError(n)


def ranges(stage):
    if stage=='Beauty':return 1,TOTAL
    j=STAGES.index(stage)
    return max(1,STOPS[j]-BLEND),STOPS[j+1]+BLEND-1
