"""Wrist Q1. Continuous harness proposal through the split guide to CP01.

Station and world coordinates are unchanged. Do not apply a second length
allowance in the moving spans. Read spare as slack before final termination.
"""
import csv,hashlib,math,sys
from pathlib import Path
import numpy as np
from a350.vision import write
from a350 import wrist as w,spec as s,flex
from . import transfer_shop as shop
from .transfer import guides,extensions,getrows
from .export import export_step,writecsv
from .arm_loom import reference
from .cabinet_runs import electrical

D=s.ROOT/'wiring'/'Wrist'
C=s.ROOT/'wiring'/'Cabinet'
def read(path):
    with path.open(encoding='utf-8-sig')as f:return list(csv.reader(f))
def save(file,head,rows):
    writecsv(D/(file+'.csv'),head.split(),rows)

def reference_arm():
    rows,solids,ticks=reference(flex.paths)
    save('Route','id connection body OD_mm ref_mm R_mm_or_999 X0 Y0 Z0 X1 Y1 Z1',rows)
    save('Centreline','line node X_mm Y_mm Z_mm',ticks)
    # Project branch endpoints to the arc-length coordinate used by the
    # original cut list. Actual SQ connectors are downstream of this joint.
    def curve(key):return np.array([t[2:] for t in ticks if t[0]==key])
    L={r[0]:r[4] for r in rows}
    old={r[0]:r for r in read(s.ROOT/'wiring'/'Cell'/'Breakouts.csv')[1:]}
    p=curve('P6');d=np.diff(p,axis=0);a=np.linalg.norm(d,axis=1)
    mid=sum(L['P'+str(i)]for i in range(6))
    sub=[];data={}
    for k in [*w.OD,'AH5','AH3','AH4','AHLOCK','AHUNLOCK']:
        z=curve(k)[-1]-p[:-1]
        f=np.clip((d*z).sum(axis=1)/(a*a),0.,1.)
        dist=np.linalg.norm(f[:,None]*d-z,axis=1)
        i=dist.argmin();st=(a[:i].sum()+f[i]*a[i])*L['P6']/a.sum()
        assert dist[i]<8.4+dict((r[0],r[3]/2)for r in rows)[k]
        if k in w.OD:assert 39<=st<=111
        length=round(float(mid+st+L[k]),1)
        if k not in ('SL7','SL8','AH5'):assert abs(float(old[k][-1])-length)<.11
        sub.append([k,round(float(st),3),round(float(dist[i]),3),round(float(mid+st),3),L[k],length,
                    float(old[k][-1]),round(length-float(old[k][-1]),1)])
        data[k]=length
    save('Breakouts','id P6站位_mm 支路末端偏距_mm 主束站长_mm 外露_mm 合计_mm 原版_mm 增量_mm',sub)
    items=[]
    for lead in w.LEADS:
        p,_=w.dress.round_path(lead.nodes,20.,181)
        # Connector positions on the straight, not on the virtual turn vertex.
        t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        j=np.where((abs(p[:,0]-w.PLUG_U)<1.e-6)&(abs(p[:,1]-lead.plug_d)<1.e-6))[0]
        h,l=p[j[0],2],p[j[-1],2]
        assert h>=w.PLUG_HI+2.9 and l<=w.PLUG_LO-2.
        near=t[j[0]]+h-w.PLUG_HI;far=t[j[0]]+h-w.PLUG_LO
        items.append([lead.tag,lead.switch,lead.exit_d,lead.plug_d,*np.round(
            [h,l,near,far,t[-1]-far,t[-1],h-w.PLUG_HI,w.PLUG_LO-l],3)])
    assert abs(items[0][6]-items[1][6])<.01
    save('Plugs','id SQ d出口 d对接 直段起v 直段末v 至近端_mm 至远端_mm 远端至合束_mm 全段_mm 前直_mm 后直_mm',items)
    return data,export_step(solids,D/'A350-Q1-Dress.step')

def terminals():
    # Current lengths charge the entire lead + connector to the free cable
    # assembly. Supplier pigtail length is unknown. Retain its length again as
    # spare in the cabinet; never stuff excess into a moving joint.
    wires=getrows('WireList')
    hints={'SL7':['棕','白','绿'],'SL8':['棕','白','绿'],'EM':['白','棕','绿','黄','灰','粉','蓝','红']}
    out=[];pins=set()
    for n,g,a,b,k,spec,stock,lanes,note in wires:
        if k not in hints:continue
        peer={'SL7':'LS7','SL8':'LS8','EM':'MT'}[k]
        end,port=(a,b)if a.startswith(peer+'.')else (b,a)
        assert end.startswith(peer+'.') and stock=='5000' and end not in pins
        pins.add(end)
        i=int(end.split('.')[1]);idx=([1,3,4]if k!='EM'else list(range(1,9))).index(i)
        block=port.split('.')[0]
        assert block in ('BT','B8','X41','X51')
        code='3208100'if block.startswith('X')else '3273014'
        out.append([k,peer,i,n,hints[k][idx],spec,port,code,lanes,note,'','',''])
    assert len(out)==14
    save('Termination','线束 设备 针号 线号 Q1指定延长芯色 原端标 柜端 端子订货号 经槽 功能 实际芯色 通断 相邻绝缘',sorted(out))
    d=electrical(jacket=w.OD)[-1]
    prev,*before=read(C/'Duct-Fill.csv')
    for a,b in zip(before,d,strict=True):
        assert a[0]==b[0]and a[8]==b[8]
        change=sum(math.pi/4*(od**2-(5.6 if k=='EM'else 3.7)**2)for k,od in w.OD.items()if k in a[8].split())
        assert abs(float(b[5])-float(a[5])-change)<.002
    writecsv(D/'Duct-Fill.csv',prev,d)
    return {r[0]:r[7]for r in d if any(k in r[8].split()for k in w.OD)}

def report(arm):
    nominal={r[0]:r for r in getrows('Cut')}
    budget={r[0]:r for r in read(D/'Reserve.csv')[1:]}
    changes=[]
    for tag in ['SL7','SL8','EM','C01-A','C02-A','AH5']:
        line=nominal[tag]
        above=arm.get(tag,float(line[5]))
        below=float(budget[tag][5])if tag in budget else float(line[6])
        spare=float(line[7]);qty=int(line[8])
        assert qty>=above+below+spare+1,(tag,qty,above,below,spare)
        proposal={'EM':'CF98.PLUS.01.08 端头定制','SL7':'CF98.PLUS.01.03 端头定制',
                  'SL8':'CF98.PLUS.01.03 端头定制'}.get(tag,line[4])
        changes.append([tag,*line[1:3],proposal,above,below,int(spare),qty,
                        round(qty-above-below-spare,2),line[9]])
    save('Delta','编号 柜端 臂端 Q1询价 上部_mm 柜侧含穿台_mm 预留_mm 采购不变_mm 预留以外_mm 类别',changes)

def main():
    D.mkdir(parents=True,exist_ok=True)
    arm,check=reference_arm()
    print('arm',arm,check,flush=True)
    p=guides();leads=list(extensions(q1=True))
    fill=shop.bodies(leads,D)
    counts=shop.documents(p,leads,D,arm=arm,blob_name='transfer-q1')
    ducts=terminals()
    report(arm)
    print('bench',fill,counts,ducts,flush=True)
    fit=shop.geometry(p,leads,'--cache'in sys.argv,D)
    h=export_step([r.row()for r in p+leads],D/'A350-Q1-Transfer.step')
    save('StepReadback','file instances solids CAD_mm3 STEP_mm3 status',[check,h])
    fit.update(p0_diameter_mm=23.,p0_geometric_fill_percent=fill,duct_fill_percent=ducts,**counts)
    fit['inputs']={k:hashlib.sha256((C/k).read_bytes()).hexdigest()for k in ['WireList.csv','Cut.csv','Duct-Fill.csv']}
    write(D/'Check.json',fit)
    print('Q1 transfer',fit['lead_pairs'],fit['errors'],h,flush=True)
if __name__=='__main__':main()
