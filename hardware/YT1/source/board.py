"""A350 YT1. mm viewed from component face. Released only with the Q26 bracket."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
SUPPORT=ROOT.parent/'FIO'/'source'
HERE=Path(os.getenv('YT1_ROOT',ROOT.parents[1]/'build'/'yt1')).resolve()
if HERE==ROOT or HERE.is_relative_to(ROOT):raise ValueError('build outside original project')
os.environ['EV_A350']=str(HERE)
sys.path.insert(1,str(SUPPORT))
import fio
from fio import *
PRJ='A350-YT1'
PARENT=ROOT
V=G=F=Z=None
W=34.
H=30.
MOUNTS=[(x,y)for x in (3.,31.)for y in (4.,26.)]
URL='https://www.jst-mfg.com/product/pdf/eng/ePA-F.pdf'
BOSSES=[]
for n in (3,4,8):
    key=f'PA{n}'
    stock[key]=(f'S{n:02d}B-PASK-2(LF)(SN)','','JST',f'PA 2 mm 卧式直插，{n} 回路，带防反插锁扣',3. if n<5 else 5.)
    datasheets[key]=URL

def connector(j,n,x,y,ang,net,label,note):
    # JST PA p3,p9 top view. Pin 1 is on RIGHT with the mating face pointing up.
    name=f'J{j}'
    pads=[(k+1,n-1-2*k,0.,1.4,1.4,.75)for k in range(n)]
    fp=('PA_SIDE_'+str(n),pads,2*n+2,11.7,7.7,0.,-2.35)
    fio.region='Q26 / T1'
    put(name,'PA'+str(n),net,fp,x,y,ang,names=label,note=note)
    if j==1:parts[name]['symbol']['groups'][0]['pins'].reverse()
    for sign in (-1,1):
        a,b=rot((n+.5)*sign,-2.1,ang)
        BOSSES.append((name,round(x+a,4),round(y+b,4)))

connector(1,8,17.,8.2,0,'ID1 ID1 NC NC TS24 CLOSE OPEN TS0',
          'ID_IN ID_OUT ISO3 ISO4 TS24 CLOSE OPEN TS0','8 芯 ET，按 M8 脚号顺接。3、4 单独悬空。')
connector(2,3,11.2,21.8,180,'TS0 CLOSE TS24','BU BK BN','闭爪磁开关 DSC。蓝、黑、棕。')
connector(3,4,22.8,21.8,180,'TS0 OPEN TS24 NC','BU BK BN KEY','张爪磁开关 DSO。蓝、黑、棕，四号腔留空。')

def circuit():
    return {'name':PRJ,'schematic':'YT1','sheet':'Jaw','sheets':1,'sheetNames':['Jaw'],
      'board':{'width':mil(W),'height':mil(H),'layers':2},'parts':list(parts.values()),
      'powers':{},'expect':{'decoupling':True},
      'pcb':{'mode':'routed','place':{k:[mil(x),mil(H-y),a]for k,(x,y,a) in place.items()},
            'tracks':[],'vias':[],'rules':{'clearance':7.5,'trackWidth':8,'minDrill':11.8,
            'minRing':5.85,'minAngle':45,'edgeClearance':15}}}

def engine(*args):
    e=Path(os.environ['EPRJ3_ENGINE'])/'scripts'/'build.js'
    return subprocess.run(['node',str(e),*map(str,args)],capture_output=True,encoding='utf8',cwd=WORK)
def geometry(d):
    dump(WORK/'circuit.json',d)
    q=engine('--design','circuit.json','--dir',WORK/'geo','--geometry')
    if q.returncode:raise ValueError(q.stderr[:900]+q.stdout[-300:])
    g=json.loads(q.stdout)
    dump(WORK/'geometry.json',g)
    return g
def statistics():
    print(PRJ,len(parts),'headers',len(pads),'PTH',len(MOUNTS)+len(BOSSES),'NPTH')
if __name__=='__main__':
    statistics()
    g=geometry(circuit())
    print(str(g)[:255])
