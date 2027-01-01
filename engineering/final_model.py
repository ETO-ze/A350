"""Headless Q26 rigid-body model. No device I/O, controls or contact shortcuts.

A separate MJCF exists for each attachment state. Loads latch at rest in the
source programme. Unattached tools are outside the load path. This is an
inertial model, not a CAD collision mesh. See final_contacts for local contact.
"""
from pathlib import Path
import json,csv,hashlib,math
import xml.etree.ElementTree as ET
from functools import lru_cache
import numpy as np
import mujoco as mj
from scipy.spatial.transform import Rotation

ROOT=Path(__file__).resolve().parents[1]
Q=ROOT/'mechanical/Interface/Q26'
OUT=ROOT/'verification/Final'
IN=OUT/'Inputs'
B=json.loads((IN/'Bodies.json').read_bytes())
DT=B['step_s']
G=9.80665
REF=np.array(B['reference_Nm'])
FACTOR=1.4
RATE=np.array(B['rate_deg_s'])
ACC=np.array(B['accel_deg_s2'])
LIM=np.array(B['limits_deg'])
GAS='Q26+S48'
BASE='Q26'
NAMES=tuple(B['paths'])
C6='6x50g'
EDGE='E-2+2-24'

def check(test,*msg):
    if not test:raise ValueError(msg)

def filehash(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()
def verify():
    for k,v in B['inputs'].items():check(filehash(ROOT/k)==v,'stale source',k)
    for k,v in B['paths'].items():check(filehash(IN/(k+'.npz'))==v['sha256'],'stale path',k)
    check(len(NAMES)==6 and DT==.01 and len(B['loads'])==22,'input set')
def number(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    raise TypeError(type(x))
def data(p,x):
    p=OUT/p;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,default=number,indent=2)+'\n',encoding='utf-8',newline='\n')
def table(p,rows):
    p=OUT/p;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def read(p):
    with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def vector(x):return ' '.join(format(float(k),'.16g')for k in x)
def num(x):return round(float(x),9)
def peak(x):return float(np.max(np.abs(x)))
def diff(x,dt=DT):return np.gradient(x,dt,axis=0,edge_order=2)

def path(name):
    with np.load(IN/(name+'.npz'),allow_pickle=False)as f:s=dict(f)
    m=B['paths'][name]
    n=len(s['q'])
    check(n==m['frames'] and s['q'].shape==(n,6)and s['cable'].shape==(n,12),name,'length')
    check(all(np.isfinite(v).all()and len(v)==n for v in s.values()),name,'invalid inputs')
    s.update(name=name,n=n,v=diff(s['q']),a=diff(diff(s['q'])),
             events=np.array(m['actions'])[s['action']])
    return s

def comp(x):
    return x['kg']*x.get('sgn',1),np.asarray(x['com_m']),np.asarray(x['inertia_kgm2'])*x.get('sgn',1)
def combine(items):
    components=[comp(x)for x in items]
    m=sum(x[0]for x in components)
    c=sum(z*v for z,v,_ in components)/m
    J=sum(I+z*((v-c)@(v-c)*np.eye(3)-np.outer(v-c,v-c))for z,v,I in components)
    return m,c,J
def body(parent,name,o,items,quaternion=None):
    kw={}if quaternion is None else {'quat':vector(quaternion)}
    b=ET.SubElement(parent,'body',name=name,pos=vector(o),**kw)
    m,c,J=combine(items)
    val,V=np.linalg.eigh(J)
    check(m>0 and val.min()>0 and val[0]+val[1]>=val[2]-1e-11,name,m,val)
    if np.linalg.det(V)<0:V[:,2]*=-1.
    w=np.roll(Rotation.from_matrix(V).as_quat(),1)
    ET.SubElement(b,'inertial',pos=vector(c),mass=repr(float(m)),quat=vector(w),diaginertia=vector(val))
    return b

def model_text(gas,state,label):
    """state 0 bare, 1 T1, 2 T2, 3 T1 carrying, 4 T2 carrying. SI units."""
    check(state in range(5),'state',state)
    root=ET.Element('mujoco',model='A350 Q26.1 '+('S48'if gas else'Drive')+' '+str(state))
    ET.SubElement(root,'compiler',angle='radian',inertiafromgeom='false',fusestatic='false')
    ET.SubElement(root,'option',gravity=vector([0,0,-G]),timestep='0.001',jacobian='dense',integrator='Euler')
    w=ET.SubElement(root,'worldbody')
    links=[w]
    for i in range(1,7):
        k=str(i);parts=[B['links'][k]]
        if gas:parts+=[x for x in B['extra']if x['frame']==k]
        obj=body(links[-1],'link'+k,np.array(B['offset_mm'][i-1])/1000.,parts)
        # Screen limits explicitly outside the engine. No stop reaction is
        # permitted to hide a required motor torque.
        ET.SubElement(obj,'joint',name='J'+k,type='hinge',axis=vector(B['axis'][i-1]),limited='false')
        links.append(obj)
    j6=links[-1]
    for name,Y in [('Wrist',0.),('Seam',B['seam_mm']),('T1',B['tcp_mm']['T1']),('T2',B['tcp_mm']['T2'])]:
        ET.SubElement(j6,'site',name=name,pos=vector([0,Y*.001,0]),size='.001')
    if state:
        tool='T1' if state in (1,3)else'T2'
        mount=body(j6,'tool',[0]*3,[B['links'][tool]])
        if state>=3:
            load=B['loads'][label if state==3 else 'sheet']
            check((load['rig']=='T2')==(state==4),'tool mass')
            body(mount,'payload',[0,B['tcp_mm'][tool]/1000.,0],[load],[2**-.5,2**-.5,0,0])
    if gas:
        # The two followers are independent hinges. Their constrained
        # angles and the virtual-work reduction are applied by the solver.
        x,y,z,h,r=B['shoulder_mm']
        for part,parent,offset in [('U',2,[x,r,0]),('L',1,[x,y,z+h])]:
            b=body(links[parent],part,np.asarray(offset)*.001,[t for t in B['extra']if t['frame']==part])
            ET.SubElement(b,'joint',name='hinge'+part,type='hinge',axis='1 0 0',limited='false')
    ET.indent(root)
    return ET.tostring(root,encoding='unicode')+'\n'

@lru_cache(None)
def get_model(gas,state,label=''):
    if state!=3 and label:return get_model(gas,state,'')
    s=model_text(gas,state,label)
    model=mj.MjModel.from_xml_string(s)
    n=8 if gas else 6
    check(model.nq==model.nv==n and model.nu==0,'model size')
    check([model.joint(i).name for i in range(n)]==['J'+str(k)for k in range(1,7)]+(['hingeU','hingeL']if gas else []),'axes')
    return model
def write_models():
    out=OUT/'MJCF';out.mkdir(parents=True,exist_ok=True)
    for gas in [False,True]:
        for i,name in enumerate(['Wrist','T1','T2','T1-C6','T2-Sheet']):
            p=out/(('S48-'if gas else'Drive-')+name+'.xml')
            p.write_text(model_text(gas,i,C6),encoding='utf8',newline='\n')
            m=mj.MjModel.from_xml_path(str(p))
            check(m.nv==6+2*gas and m.ngeom==0,p)
            check(peak(m.body_mass-get_model(gas,i,C6).body_mass)<1e-12,p,'inertias')
def shoulder(q2):
    """Linkage kinematics and generalized gas force, lengths in mm."""
    _,y,z,_,r=B['shoulder_mm']
    Y,Z=r*np.cos(q2),r*np.sin(q2)
    ey,ez=Y-y,Z-z
    d=np.hypot(ey,ez)
    beta=np.arctan2(-ey,ez)
    ratio=(ey*Y+ez*Z)/(d*d)
    lever=(Y*ez-Z*ey)/d
    return beta,ratio,d,lever
def gas_force(q2,qd):
    # Same proposed force curves as engineering.assist_load. No measured spring data.
    _,_,d,m=shoulder(q2)
    static=85*(1+.275*(168-d)/50)
    low=80*(1-.0034*10)*(1+.2*(165.5-d-.30)/50.5)-5
    high=90*(1+.0034*15)*(1+.35*(170.5-d+.30)/49.5)+25+5
    return {'nominal':(static+20*(qd*m<-.00001))*m*.001,'static':static*m*.001,
            'weak':low*(m-.45)*.001,'strong':high*(m+.45)*.001,'length':d}
def expanded(s,gas):
    q=s['q']
    if not gas:return q,s['v'],s['a'],None
    beta,k,d,m=shoulder(q[:,1])
    x=np.column_stack((q,beta-q[:,1],beta))
    # Differentiate the two constrained angles at exactly the sample times.
    return x,diff(x),diff(diff(x)),k

if __name__=='__main__':
    verify();write_models()
    print('MuJoCo',mj.__version__,len(get_model(False,3,C6).body_mass),'bodies with world')
