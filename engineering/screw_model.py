"""Identify Drive screw axes from assembly STEP faces, then intersect two service tools.
All coordinates refer to the single archived Drive C6 pose. No torque specification.
"""
from pathlib import Path
import json,hashlib,re,math,zipfile,csv,sys,time
from collections import Counter
import numpy as np
from a350.spec import ROOT
from .geometry import (sub,props,bbox,HEAD,SOCKET,TopoDS,TopAbs_FACE,
                       gp_Pnt,gp_Dir,gp_Ax2,BRepPrimAPI_MakeCylinder,BRepAlgoAPI_Common)
from .workcell import labels,ref,labelname,load,document,silent
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.TopAbs import TopAbs_VERTEX
from OCP.BRep import BRep_Tool

DR=ROOT/'assembly'/'Drive'
OUT=DR/'Screws'
TMP=ROOT/'build'/'screws'
CUT=.0001

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,keys,rows):
    with path.open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(keys.split());w.writerows(rows)
def step():
    cfg=json.loads((DR/'Readback.json').read_bytes())
    f=TMP/'A350-Drive.step'
    old=ROOT/'build/stand'/f.name
    for p in (old,f):
        if p.is_file() and sha(p)==cfg['step_sha256']:return p
    with zipfile.ZipFile(DR/cfg['file'])as z:
        assert z.namelist()==[f.name]
        b=z.read(f.name)
    assert hashlib.sha256(b).hexdigest()==cfg['step_sha256']
    f.write_bytes(b);return f
def select(n,k):
    return (n==1 and '_SH'in k or n==3 and (k.endswith('-bolt')or k.startswith('S8-'))or
            n in (4,5)and(k.startswith('SH-')or k.startswith('Patch-')and '_SH'in k)or
            n==8 and k.startswith(('H-','J-'))and not k.endswith('-face')or
            n in (11,14,17)and '-M3-'in k)
def corners(sh):
    return np.unique(np.array([BRep_Tool.Pnt_s(TopoDS.Vertex_s(e)).Coord()for e in sub(sh,TopAbs_VERTEX)]).round(7),axis=0)
def cylinders(sh):
    for face in sub(sh,TopAbs_FACE):
        v=BRepAdaptor_Surface(TopoDS.Face_s(face))
        if v.GetType()!=GeomAbs_Cylinder:continue
        c=v.Cylinder();axis=c.Axis()
        p=np.array(axis.Location().Coord());a=np.array(axis.Direction().Coord())
        x=(corners(face)-p)@a
        yield round(c.Radius(),6),p+a*x.min(),p+a*x.max()
def recover(key,cy,pts):
    # The head outside face and the outermost end of the threaded shank
    # are distinct. Recover both ends even if the STEP axis is reversed.
    cy=sorted(cy,key=lambda r:-r[0])
    ext=bool(re.fullmatch(r'03/T[0-9]{2}-bolt',key))
    if ext:
        assert len(cy)==1
        r,u,v=cy[0]
        assert abs(r-4)<1e-6
        seat,tip=sorted((u,v),key=lambda p:p[2])
        a=(seat-tip)/np.linalg.norm(seat-tip)
        height=max((pts-seat)@a);m=8.;af=13.;rad=af/math.sqrt(3)
        assert abs(height-5.3)<.00001
    else:
        head,u,v=cy[0];assert len(cy)in(2,3)
        m,=[d for d,t in HEAD.items()if abs(2*head-t)<.00001]
        af=SOCKET[m];rad=head
        ends=np.array([p for r,x,y in cy[1:]for p in (x,y)])
        def dist(x):return np.linalg.norm(ends-x,axis=1)
        seat,cap=sorted((u,v),key=lambda x:min(dist(x)))
        height=np.linalg.norm(cap-seat);a=(cap-seat)/height
        assert abs(height-m)<.000001 and min(dist(seat))<.00001
        tip=ends[np.argmax(dist(seat))]
        assert np.all(np.linalg.norm(np.cross(ends-seat,a),axis=1)<.00001)
    # Verify six vertices at the top of the wrench flats independently of the head size.
    delta=pts-seat;z=delta@a
    ring=np.linalg.norm(np.cross(delta[abs(z-height)<.00001],a),axis=1)
    assert np.sum(abs(ring-af/math.sqrt(3))<.00002)==6,(key,ring)
    length=(seat-tip)@a
    assert abs(length-round(length))<.00001 and length>1 and abs(z.min()+length)<.00001
    return [m,int(round(length)),af,round(float(height),4),rad,*seat,*a]
def model(file):
    doc,st=document()
    silent();load(file,doc)
    top,=labels(st);nodes={}
    for i,l in enumerate(labels(st,top),1):
        group=ref(st,l)
        assert labelname(group).startswith('D-%02d-'%i)
        # XDE may represent the identity by a non-empty chain of locations.
        T=st.GetLocation_s(l).Transformation()
        assert all(abs(T.Value(r,c)-int(r==c))<1.e-8 for r in (1,2,3)for c in (1,2,3,4))
        for lab in labels(st,group):
            name=labelname(ref(st,lab));path='%02d/'%i+name
            assert path not in nodes,path
            nodes[path]=st.GetShape_s(lab)
    assert len(nodes)==2054
    return doc,nodes

def axes(nodes):
    result={}
    for name,sh in nodes.items():
        n,k=name.split('/',1)
        if select(int(n),k):result[name]=recover(name,list(cylinders(sh)),corners(sh))
    assert Counter(k[:2]for k in result)=={'01':290,'03':44,'04':109,'05':46,'08':24,'11':2,'14':2,'17':2}
    return result

def access(nodes,coords):
    keys=list(nodes)
    boxes=np.array([bbox(nodes[k])for k in keys])
    hits=[];records=[];t=time.monotonic()
    for j,(key,v)in enumerate(coords.items(),1):
        m,length,af,h,rad,*pos=v
        seat=np.array(pos[:3]);n=np.array(pos[3:])
        hi=seat+n*h
        # Head-side axial probes. Socket AF13 is an external hex, use a 20 mm sleeve.
        shaft=10.0 if af==13 else af/math.sqrt(3)+.05
        # Pure axial translation. A screw must translate its full length to clear the stack.
        for kind,r,d in [('tool',shaft,75.),('head',rad+.05,float(length))]:
            bottom=hi+n*.01
            end=hi+n*d
            probe=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*bottom),gp_Dir(*n)),r,d-.01).Shape()
            off=r*np.sqrt(np.maximum(0,1-n*n))
            lower=np.minimum(bottom,end)-off
            upper=np.maximum(bottom,end)+off
            check=np.where(np.all((boxes[:,0]<upper+1.e-6)&(boxes[:,1]>lower-1.e-6),axis=1))[0]
            count=0;contact=[]
            for i in check:
                part=keys[i]
                if part==key:continue
                count+=1
                op=BRepAlgoAPI_Common(probe,nodes[part])
                assert op.IsDone(),(key,part)
                body=op.Shape()
                if not any(True for _ in sub(body)):continue
                vol=props(body)[0]
                assert vol>=-CUT,(key,part,vol)
                if vol<=CUT:continue
                hits.append((key,kind,part,round(vol,6)))
                contact.append(part)
            records.append([key,kind,round(2*r,5),d,count,len(contact),' | '.join(contact)])
        if j%40==0:print('axial',j,'of',len(coords),len(hits),'hits',round(time.monotonic()-t,2),'s',flush=True)
    assert len(records)==1038
    return records,hits

def main():
    OUT.mkdir(parents=True,exist_ok=True);TMP.mkdir(parents=True,exist_ok=True)
    file=step();t=time.monotonic()
    doc,nodes=model(file)
    print('Drive readback',len(nodes),round(time.monotonic()-t,1),flush=True)
    d=axes(nodes)
    write(OUT/'Axes.csv','step m length af height hex_or_head_r seat_x seat_y seat_z out_x out_y out_z',
          [[k,*np.round(v,9)]for k,v in d.items()])
    records,hits=access(nodes,d)
    write(OUT/'Probes.csv','step shape diameter travel bbox_candidates contacts bodies',records)
    write(OUT/'Hits.csv','step shape body common_mm3',hits)
    status=dict(step=sha(file),static_pose='T1, C6, +32 mm. Head-side only, geometric probes. Not service or torque approval.',
                bodies=len(nodes),screws=len(d),probes=len(records),bbox_pairs=sum(r[4]for r in records),
                contacts=len(hits),tool_blocked=len({r[0]for r in hits if r[1]=='tool'}),
                pull_blocked=len({r[0]for r in hits if r[1]=='head'}),
                blocked_either=len({r[0]for r in hits}),ignore_volume_mm3=CUT,
                start_above_head_mm=.01,diametral_allowance_mm=.10,external_AF13_socket_OD_mm=20)
    (OUT/'Geometry.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8',newline='\n')
    print(status,flush=True)
if __name__=='__main__':main()
