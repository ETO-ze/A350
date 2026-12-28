"""MT4 · isolated probe fields, top view, mm from top left. No feeds and no tied returns."""
import os,sys,subprocess,json,math
from pathlib import Path
from collections import Counter
PARENT=Path(__file__).resolve().parent.parent
SUPPORT=PARENT.parent/'FIO'/'source'
WORK=Path(os.getenv('MT4_ROOT',PARENT.parents[1]/'build'/'mt4')).resolve()
assert WORK!=PARENT and not WORK.is_relative_to(PARENT)
os.environ['EV_A350']=str(WORK)
sys.path.insert(1,str(SUPPORT))
from fio import mil,rot,dump,read,ctext
PRJ='A350-MT4'
W,H=72.,48.
MOUNTS=[(x,y)for x in (4.,68.)for y in (4.,44.)]
G=Z=F=V=None # no planes
stock={
 'XT30-22':('XT30PB(2+2)-M','C3040128','AMASS','A，槽朝下，信号在右',2.13),
 'XT30-AW':('XT30AW-M.G.Y','C19268026','AMASS','B，带锁，斜边在左，+ 在右',4.00),
 'GH2':('BM02B-GHS-TBT(LF)(SN)','C161690','JST','B，锁扣朝上，编号 1 左下',.5382),
 'PROBE':('PCB ONLY','', 'A350','裸板测试孔，无采购件',0.)}
docs={
 'XT30-22':'https://datasheet.lcsc.com/datasheet/pdf/5f1674fd1db09ec4f5157c5e261dbc08.pdf?productCode=C3040128',
 'XT30-AW':'https://www.china-amass.com/public/upload/20240530/36ee77aa0c19633134b5fdf5179c5a85.pdf',
 'GH2':'https://datasheet.lcsc.com/datasheet/pdf/6c69dfd9744c15167b2bdb9469440f45.pdf?productCode=C161690',
 'PROBE':'https://github.com/ETO-ze/A350/tree/main/hardware/MT4'}
def ref_url(val):return docs[val]
parts={};pads={};bodies={};place={};choices={};notes={}
def package(r,key,loc,dim,layout,names,nets,side,order,pitch=800):
    x,y=loc;w,h,z=dim
    place[r]=(x,y,0)
    bodies[r]=(*loc,*dim)
    choices[r]=key
    notes[r]=stock[key][3]
    pin_names=names.split();ns=nets.split()
    assert sorted(order)==list(range(1,len(ns)+1))and len(pin_names)==len(ns)==len(layout)
    pins=[f'{i}:{pin_names[i-1]}:P:{side[i-1] if len(side)>1 else side}'for i in reversed(order)]
    holes=[]
    for i,(u,v,a,b,*d)in enumerate(layout,1):
        holes.append([i,mil(u),mil(-v),mil(a),mil(b),*[mil(t)for t in d]])
        pads[f'{r}.{i}']=(round(x+u,6),round(y+v,6),a,b,d[0] if d else 0.,ns[i-1])
    symbol=dict(name=key+'_'+r,designator=r[0],groups=[dict(pins=pins)],pitch=pitch,halfW=450)
    fp=dict(name='MT4_'+key,designator=r[0],pads=holes,outline=[mil(-w/2),mil(-h/2),mil(w/2),mil(h/2)])
    parts[r]=dict(id=r,name=key,value=key,symbol=symbol,footprint=fp,pins={str(i):v for i,v in enumerate(ns,1)},pinoutSource=docs[key])
# Coordinate origin at the approximate housing centre. The PCB hole offsets are authoritative.
# J1 symbols use RobStride functional numbers, not tiny mould cavity identifiers.
package('J1','XT30-22',(17.4,15.),(15.50,5.20,8.8),
    [(-4.25,0,3.3,3.3,1.90),(.75,0,3.3,3.3,1.90),(4.6,-1,1.7,1.7,1.2),(4.6,1,1.7,1.7,1.2)],
    'VBAT+ RETURN CAN_L CAN_H','A_POS A_NEG A_L A_H','R',[1,2,4,3])
package('J2','XT30-AW',(11.,33.),(10.20,5.60,10.70),
    [(2.5,0,3.3,3.3,1.90),(-2.5,0,3.3,3.3,1.90)],
    'VBAT+ RETURN','B_POS B_NEG','R',[1,2],400)
# JST GH top entry. Footprint in JST eGH p.2 rotated by 180 degrees.
# Body centre 3.175 from the signal end (0.30+4.25/2 from tab end). Pads 0.85 and 4.20 from signal end.
package('J3','GH2',(24.,33.),(5.75,4.25,4.20),
    [(-.625,2.325,.6,1.7),(.625,2.325,.6,1.7),(-2.475,-1.025,1.,2.8),(2.475,-1.025,1.,2.8)],
    'CAN_H CAN_L TAB_L TAB_R','B_H B_L NC NC','RRLL',[1,2,3,4],400)
for j,k in enumerate('AB'):
    package('X'+str(j+1),'PROBE',(50.,15.+18*j),(34.8,4.80,0.),
        [(x,0,4.80,4.80,1.10)for x in (-15,-5,5,15)],
        'POS NEG H L',' '.join(k+'_'+n for n in ('POS','NEG','H','L')),'L',[1,2,3,4])
def circuit():
    return {'name':PRJ,'schematic':'MT4','sheet':'Probes','sheets':1,'sheetNames':['Probes'],
      'board':{'width':mil(W),'height':mil(H),'layers':2},'parts':list(parts.values()),'powers':{},'expect':{'decoupling':True},
      'pcb':{'mode':'routed','place':{k:[mil(x),mil(H-y),a]for k,(x,y,a) in place.items()},
          'tracks':[],'vias':[],'rules':{'clearance':9,'trackWidth':10,'minDrill':11.8,'minRing':7.8,'minAngle':45,'edgeClearance':20}}}
def engine(*args):
    return subprocess.run(['node',str(Path(os.environ['EPRJ3_ENGINE'])/'scripts'/'build.js'),*map(str,args)],capture_output=True,encoding='utf8',cwd=WORK)
def geometry(d):
    dump(WORK/'circuit.json',d)
    q=engine('--design','circuit.json','--dir',WORK/'geo','--geometry')
    if q.returncode:raise ValueError(q.stderr[:900]+q.stdout[-350:])
    g=json.loads(q.stdout)
    dump(WORK/'geometry.json',g)
    return g
def statistics():
    print(len(parts),'symbols',len(pads),'pads',len(set(p[-1]for p in pads.values())-{'NC'}),'nets')
if __name__=='__main__':
    statistics()
    g=geometry(circuit())
    for r in g['parts']:print(r['ref'],[p.get('at',p.get('sheetAt')) for p in r['pins']])
