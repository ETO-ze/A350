"""A350 Q26 / customer envelope for the two *separate* supplier fit studies.

No pressure design. The new envelope is a readback of the tool FIT files,
minus the two OEM placeholders on each, plus the actual low feed on T1.
Use a single RFQ frame, in millimetres. Do not position by best fit.
"""
from dataclasses import replace,asdict
from pathlib import Path
from collections import Counter
import json,sys,shutil
import numpy as np
from . import qc_request as old
from .qc_request import RF,HEAD,Field,read,write,sha
from .dock import ARM,bounds,CASES,compare,PIVOT,MARGIN
from .geometry import move,sub,valid,bbox,offset,rx
from .export import adaptive_volume,export_step,silent
from .qc_solid import Solid
from .projection import read_step
from a350 import spec as s

PATH=RF.parent/'Q26'
HOME=PATH/'RFQ'
BASE=(*ARM,'Gauges','NoGo')
NEW=('T1','T2','Rack1','Rack2')
SETS=(*BASE,*NEW)
AUX='Low1'
REPLACE={'T1-stand.01','T1-stand.03'}
HERE=Path(__file__).resolve().parent


def fields():
    change={
        'T1':('分离面到 T1 的 Q26A 贴面',None),
        'T2':('分离面到 T2 的 Q26A 贴面',None),
        'TBASE':('两个工具盘外圆及单销定位是否经原厂认可','PCD40，45°。用外缘短止口配单销，中心 Ø25 H8 不定位'),
        'DUST':('原装盖、胶圈和检修要求','Q26A Ø26.60。B/C 退出后可达 Ø25.40。须书面确认移去执行器的检修方案，附原厂要求'),
        'M5T':('安装螺栓等级、可用深度、扭矩和锁固','12.9 级 M5×16 试配。明确最短有效牙长的量法及倒角损失'),
        'ELEC':('八芯模块、角度与接头','主公工具母，模块 A 面朝 −Z。T1 用 ET-8 静态定形，T2 为编码头。按实配 STEP 回传'),
        'MAP':('工具编码回路及 YT1 传感器','T1 只跨 1–2。T2 只跨 3–4。逐针回报。5–8 按 YT1 电气连接'),
    }
    data=[]
    for f in old.fields():
        if f.key in change:
            t,v=change[f.key];f=replace(f,title=t,target=v or f.target)
        data.append(f)
    def more(key,t,v,kind='文字'):
        data.append(Field('Q.'+key,'Q26',t,'mm'if kind=='三值'else'',str(v),kind))
    more('REV','回复适用版次、图号及认可状态','Q26。区分签署认可与询价假设')
    more('RIM','采用该外缘作基准及局部接触扇区','标准图未定义的特性。不同意时给出保留净通孔的原厂接口方案','确认')
    more('OD','完整包络直径，含形状及表面处理，避开模块平面',50,'三值')
    more('RUN','对安装基准和销孔的位置误差','报径向误差上限、同轴度、拟合方法、两端倒角、支承扇区')
    more('EDGE','有效配合高度及底部避空','贴面起 0.25 至 1.35 范围连续。−Z 方向在 −20.5 处让开模块','确认')
    more('DOWEL','定位销配合孔可用深度',5,'三值')
    more('PIN','Ø3 H7 对配边界、单销方案','唯一配合销 C=(0,−20)。销外伸 3。另一个定位特征仅限外缘','确认')
    more('FREE','中心通道及保护件处理顺序','按原厂服务规范核对。提供断能支承要求及作业限制')
    more('PIPES','工具侧支线、夹口和支架','ET 插拔空间、弯曲静态/动态限值、M8T 锁紧工具、各气路接头及动作顺序')
    more('DUTY','工况是否接受','取放、转腕和换具。列许可载荷、偏载、质心范围、锁后检测、失气与维护条件')
    assert len(data)==len({x.key for x in data}) and not any('M03'in str(r)or'M02'in str(r)for r in data)
    return data


def blank():
    target=HOME/'Return.csv'
    if target.exists() and any(len(r)!=len(HEAD)or any(r[6:])for r in read(target)[1:]):
        raise FileExistsError('回件已填写，禁止复写')
    write(target,HEAD,[f.blank()for f in fields()])
    head,*data=read(RF/'Stations.csv')
    pts=[]
    for row in data:
        row=['Q26A'if v=='M02'else v for v in row]
        if row[0]=='TP':
            pts.append(['OP','Q26A',0,60.5,0,159.5,'D50.10 x 1.5 socket','customer concept only / verify tool OD'])
            pts.append(['TH','Q26A',0,60.5,0,159.5,'D26.60 through','D25.40 access with cartridge off / confirm'])
        elif row[0]=='ET':
            row[-1]='actual T1 connector per STEP / T2 coding plug'
            pts.append(row)
        else:pts.append(row)
    assert not any('M03'in str(r)for r in pts)
    write(HOME/'Stations.csv',head,pts)


def file(k):
    if k in BASE:return RF/('Umbilical-C.step'if k=='Umbilical'else k+'.step')
    if k==AUX:return PATH/'Low/P0-Low.step'
    return HOME/(k+'.step')


def fixture(k):
    x,y,z=s.DOCKS[k]
    return rx(90.)@offset(-x,-y,s.HUB-z)


def world(k,part,f):
    raw=read_step(part,one=False)
    name=k+'-seated'
    labels=[r for r in read(PATH/'Fit/Index.csv')[1:] if r[0]==name]
    for (pose,key,code,group,*d),v in zip(labels,sub(raw),strict=True):
        assert abs(bbox(v).flatten()-np.array(d[:6],float)).max()<.00011,key
        if group=='reference'or key in REPLACE:continue
        assert group!='rest'
        dst='Rack'+k[1] if group=='rack'else k
        yield dst,key+'_'+code,move(v,f),'B78335'if group=='fixed'else '8C9299'if group=='rack'else'B43233'


def low():
    for (name,*_),v in zip(read(PATH/'Low/Pipes.csv')[1:],sub(read_step(file(AUX),one=False)),strict=True):
        yield AUX,name,move(v,fixture('T1')),'435569'


def construct():
    silent();HOME.mkdir(exist_ok=True,parents=True)
    blank()
    sources=[r for r in read(RF/'Index-C.csv')[1:]if r[0]in BASE]
    batches={k:[]for k in NEW}
    for k in ('T1','T2'):
        for group,*row in world(k,PATH/'Fit'/(k+'-seated.step'),fixture(k)):
            batches[group].append(tuple(row))
    labels=['Q26L','Q26M','Low-Base-1','Low-Base-2']+['Low-Cap-'+str(j)for j in range(1,5)]
    for key,v in zip(labels,sub(read_step(PATH/'Low/P0-Saddle.step',one=False)),strict=True):
        batches['Rack1'].append((key,move(v,fixture('T1')),'526676'))
    check=[]
    for k,b in batches.items():
        assert len(b)==dict(T1=84,T2=36,Rack1=21,Rack2=15)[k]
        print(k,len(b),flush=True)
        check.append(export_step(b,file(k),adaptive=True))
        for key,v,_ in b:sources.append([k,key,*bbox(v).flatten().round(6),round(adaptive_volume(v),6)])
    for k,key,v,_ in low():sources.append([k,key,*bbox(v).flatten().round(6),round(adaptive_volume(v),6)])
    assert len(sources)==238
    write(HOME/'Index.csv','assembly instance Xmin Ymin Zmin Xmax Ymax Zmax mm3'.split(),sources)
    write(HOME/'Readback.csv','file items bodies volume_mm3 reread_mm3 check'.split(),check)


def reference():
    silent()
    rows=read(HOME/'Index.csv')[1:]
    groups={}
    assert len(rows)==len({tuple(k[:2])for k in rows})==238
    for k in (*SETS,AUX):
        src=[r for r in rows if r[0]==k]
        solids=(sub(read_step(file(k),one=False))if k!=AUX else (y[2]for y in low()))
        out=[]
        for (_,key,*d),v in zip(src,solids,strict=True):
            a=Solid.body(k+'/'+key,v)
            if (abs(a.bound.flatten()-np.array(d[:6],float)).max()>.00012 or
                    abs(a.vol-float(d[6]))>max(.001,.00001*a.vol) or not valid(v)):
                raise ValueError('index vs STEP '+a.name)
            out.append(a)
        groups[k]=out
    assert sum(map(len,groups.values()))==238
    return groups


def assess(g):
    """Conservative swept bounds of *customer* hardware. Supplier pair not fitted."""
    def envelope(key):return {s.name:bounds(s.bound.flatten())for k in key for s in g[k]}
    arm=envelope(ARM)
    assert len(arm)==48
    results=[];clip=[]
    for label,keys in [('T1',('T1','Rack1',AUX)),('T2',('T2','Rack2'))]:
        side=envelope(keys)
        for h in CASES:
            v=sorted(compare(h,arm,side))
            obs=sum(r[0]<=0 for r in v)
            results.append([h.case,label,len(v),obs,*v[0][:3]])
            clip.extend([[h.case,label,*r]for r in v[:max(obs,12)]])
            print(*results[-1],flush=True)
    write(HOME/'Stroke.csv','case tool pairs unseparated lower_mm arm parked'.split(),results)
    write(HOME/'Nearest.csv','case tool lower_mm arm parked box_X_mm box_Y_mm box_Z_mm'.split(),clip)
    report=dict(geometry='A61. X=u, Y=d-99, Z=v. Withdraw the robot to -Y. Low1 is kept in W01 in its STEP and transformed here by fixture(T1).',
        groups={k:len(v)for k,v in g.items()},read=sum(map(len,g.values())),stroke_mm=[0.,16.],pivot_Y=PIVOT,
        bound_pad_mm=MARGIN,tests=[asdict(v)for v in CASES],total=sum(r[2]for r in results),
        unresolved=sum(r[3]for r in results),scope='Customer envelope. No OEM mechanism, seals, dynamic cables or release inference.',
        files={file(k).relative_to(PATH.parent).as_posix():sha(file(k))for k in g},order=False,motion=False)
    (HOME/'Stroke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    return report


if __name__=='__main__':
    if 'read'not in sys.argv:construct()
    assess(reference())
