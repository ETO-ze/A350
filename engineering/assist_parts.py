"""S48 part transfers, front-face geometry and a non-duplicating option list."""
from collections import Counter,defaultdict
from pathlib import Path
import math
import json

import numpy as np
import ezdxf
from ezdxf import zoom

from .assist_model import D,build,armset,REPLACED,EXTRA,axis,STUD,STOP,POSTS
from .assist_sweep import save
from .assist_load import rows,n,digest
from .geometry import (cut,move,props,valid,bbox,cyl,tube,box,plate,SOCKET,HEAD)
from .export import export_step,export_stl,writecsv
from .profiles import section,read_profile
from .projection import read_step
from .strand_path import carrying

STEP=D/'STEP'
DXF=D/'DXF'
CUT=('K11B','S48-G','S48-V')
SLEEVES=('S48-P','S48-S','S48-T')
ORDER=('A11B','A21B','K11B','K12B','S48-L','S48-U','S48-P','S48-T','S48-F','S48-V','S48-S','S48-G')
INTENT={
    'A11B':'替换 A11。保留 B06、A13、RS03 的孔群，新增上下限位与支座。',
    'A21B':'替换 A21。窗间 12 宽腹板上新增两牙一销，保留双端孔群。',
    'K11B':'替换 K11。凹口朝向 J45 的 N2 托块。',
    'K12B':'替换 K12。双罩之间的空窗留给上座。',
    'S48-L':'固定端，侧铣 R2 肋根，球销从外侧穿入。',
    'S48-U':'上臂动端，螺钉穿过两个开口槽，球销从外侧穿入。',
    'S48-P':'低、高位各一。Ø16 圆柱直接接触梁边，Ø10 定位段传递侧力。',
    'S48-T':'六方柱对边 10，柱长 56，背端另留 M4×8 外牙。',
    'S48-F':'酒红色观察框。三处沉孔配隔柱，十处通牙配金边。',
    'S48-V':'透明 PC，禁脆性替代。孔内留伸缩量。',
    'S48-S':'车制限高套，十件配磨，套长比实测透片厚 0.10 至 0.25。',
    'S48-G':'薄压圈，前面香槟金。去尖边，校平后与窗口核对。'}
TRADE={
    'S48-N6':'全金属防松螺母，对边 10，厚度包络 6，实际件按拧入有效长度及厂家文件选配。',
    'S48-N4':'每个 C3.5 配一枚，对边 7，实测外形须匹配工具。确认随件数量后补缺。',
    'S48-W6':'平垫内径 6.4，外径 12，厚 1.6。位于 A11B 后面。',
    'S48-D':'公称 Ø3×8，h6 圆柱销。双盲孔轴向限位。装配前核对销长、端部倒角、销窝清洁及实际突出量。',
    'GS-B':'GS-12-50 基型，询配 C3.5 ×2，目标 F1 85 N，实测筛选。不可把基型当作完整订货号。',
    'GS-L':'计入 GS-B 整支，确认两端均为 C3.5。','GS-U':'计入 GS-B 整支。','GS-R':'计入 GS-B 整支。'}
COAT={'A11B':'石墨灰','A21B':'浅灰','K11B':'香槟金','K12B':'深红','S48-U':'香槟金',
      'S48-L':'石墨灰','S48-F':'酒红','S48-G':'香槟金','S48-V':'透明','S48-T':'石墨灰'}
BLANK={
 'A11B':'126×141×12','A21B':'295×104×10','K11B':'130×52×1.5','K12B':'按 SLS 实体',
 'S48-L':'38×37×40','S48-U':'37×31×22','S48-P':'Ø18×30','S48-T':'六方 S10×68',
 'S48-F':'178×212×8','S48-V':'130×148×2','S48-S':'Ø6 棒，按套长配磨','S48-G':'130×148×1.5'}


def normal(v):return ('+' if max(v)>0 else '-')+'UVN'[int(np.argmax(np.abs(v)))]


def readcode(k):
    if k=='GS-B':return 'GS-12-50 + 2 C3.5'
    return k


def inventory(A):
    selected=armset(A)
    used=Counter(x.part.code for x in selected.values())
    custom={k for k in used if A.parts[k].custom}
    assert custom==set(ORDER)
    bill=[]
    drawing=[]
    location=[]
    drill=[]
    bench=[]
    match=[]
    for k in list(ORDER)+sorted(set(used)-custom):
        p=A.parts[k]
        v,c,b,m=p.data
        weight=n(m*1000,4)
        dims=' × '.join('%g'%n(x,4)for x in b[1]-b[0])
        inst=' '.join(t for t,q in selected.items()if q.part.code==k)
        mode=p.method
        desc=p.desc
        if k=='GS-B':desc='整支助力弹簧（两球头）'
        qty=used[k] if k not in ('GS-L','GS-U','GS-R') else 0
        detail=INTENT.get(k,TRADE.get(k,p.note))
        bill.append([k,desc,qty,used[k],p.material,mode,COAT.get(k,''),weight,n(weight*used[k],4),
                     BLANK.get(k,''),dims,inst,detail])
        if k not in custom:continue
        f=STEP/(k+'.step')
        res=export_step([(k,p.solid,p.color)],f)
        src=read_step(f)
        delta=np.max(abs(bbox(src)-b))
        assert delta<.001 and len(res)==6
        match.append([*res,n(delta),digest(f)])
        if k=='K12B':
            ff=D/'STL'/(k+'.stl')
            count,vol=export_stl(p,ff)
            save('Print',dict(name=ff.name,faces=count,reference_mm3=n(v),stl_mm3=n(vol),sha256=digest(ff)))
        drawing.append([k,p.desc,used[k],p.material,p.method,dims,*np.round(b.ravel(),6),len(p.holes),
                        n(v,4),weight,p.note])
        for i,h in enumerate(p.holes,1):
            tool=('M%g'%h.tap if h.tap else 'D%g'%h.diameter)
            drill.append([k,i,normal(h.normal),*np.round(h.p,7),tool,h.diameter,h.tap or '',
                         h.depth,int(h.through),h.cb or '',h.cb_depth or '',h.note])
        print(k,len(p.holes),dims,flush=True)
    assert len(selected)==57 and len(drawing)==12
    assert len(drill)==sum(len(A.parts[k].holes)for k in ORDER)
    # Do not reorder or double-count K12.01 ... K12.04 already in S039.
    for k,x in selected.items():
        location.append([k,x.part.code,x.group,x.stage,*np.round(x.T[:3,:].ravel(),9)])
    for row in A.screws:
        if row['id']not in selected:continue
        args=['id','part','target','grip','engagement']
        entry=[row[v] for v in args]
        if row['m']==6:
            # 10.9 is free projection from *washer*, not 10.9 thread engagement.
            entry[-1]='6 max'
        bench.append([*entry,SOCKET[row['m']],HEAD[row['m']],row['note']])
    assert len(bench)==21
    writecsv(D/'BOM.csv','code name order_qty model_qty material process colour model_each_g model_total_g blank_mm bbox_mm labels note'.split(),bill)
    writecsv(D/'Parts.csv','code name qty material process dimensions u0 v0 n0 u1 v1 n1 drill_features volume_mm3 each_g note'.split(),drawing)
    writecsv(D/'Drill.csv','part index face u_mm v_mm n_mm feature bore_mm tap_M depth_mm through counter_mm counter_depth_mm detail'.split(),drill)
    writecsv(D/'Instances.csv','id code frame stage r11 r12 r13 tx_mm r21 r22 r23 ty_mm r31 r32 r33 tz_mm'.split(),location)
    writecsv(D/'Screws.csv','id part target grip_mm engagement_mm hex_AF_mm head_mm note'.split(),bench)
    writecsv(D/'ReadParts.csv','file instances solids CAD_mm3 STEP_mm3 status max_BB_delta_mm SHA256'.split(),match)
    for k,row in zip(ORDER,drawing):assert row[0]==k
    return dict(parts=len(drawing),models=len(selected),custom_instances=sum(used[k]for k in custom),
                lines=len(bill),drill=len(drill),fasteners=len(bench),order_units=sum(t[2]for t in bill))


def axial(p,items):
    s=p.raw
    for h in items:
        assert h.normal[2]
        s=cut(s,cyl(h.diameter/2,-2.,42.,*h.p[:2]))
    return s


def blanks(A):
    for k in CUT:
        yield k,A.parts[k].solid,'成形平板，按实厚。孔径和边缘计入表面处理'
    for k in ('A11B','A21B','S48-F'):
        p=A.parts[k]
        yield k+'-pilot',axial(p,[h for h in p.holes if h.normal[2] and h.through]),'主面通孔参考。忽略盲孔、沉孔、侧钻和螺纹大径，攻牙孔仅底孔'
    yield 'S48-P-body',tube(8.,3.3,0.,17.5),'限位柱工作段截面，另有 Ø10 g6 定位段'
    yield 'S48-P-pilot',tube(5.,3.3,0.,9.7),'限位柱定位段截面，和工作段一体车削'
    yield 'S48-S',A.parts['S48-S'].solid,'限高套端面，随透片厚度配磨'
    for k,t0,t1 in [('S48-U',0.,3.99),('S48-L',0.,3.99)]:
        p=A.parts[k]
        # Actual flange section through the pilot pocket, for registration only.
        f=box(0.,142.,-90.,90.,t0,t1)
        from .geometry import op,BRepAlgoAPI_Common
        yield k+'-seat',op(BRepAlgoAPI_Common,p.solid,f),'支座贴合面一侧 3.99 截面，含销孔，立体肋和悬耳见 STEP'


def profiles(A):
    DXF.mkdir(exist_ok=True,parents=True)
    check=[]
    for key,s,detail in blanks(A):
        z0,z1=bbox(s)[:,2]
        loops,full=section(s,(z0+z1)*.5)
        path=DXF/(key+'.dxf')
        doc=ezdxf.new('R2010',units=ezdxf.units.MM)
        doc.header['$MEASUREMENT']=1
        layout=doc.modelspace()
        for item in loops:layout.add_lwpolyline(item,format='xyb',close=True)
        for center,r in full:layout.add_circle(center,r)
        zoom.extents(layout)
        doc.saveas(path)
        fitted,cnt=read_profile(path,z0,z1)
        v=props(s)[0]
        dv=abs(props(fitted)[0]-v)
        omitted=abs(props(cut(s,fitted))[0])
        excess=abs(props(cut(fitted,s))[0])
        assert max(omitted,excess,dv)<.002 and valid(fitted),(key,v,dv,omitted,excess)
        check.append([key,cnt,n(z0),n(z1-z0),n(v),n(dv),n(omitted),n(excess),detail])
        print(key,cnt,flush=True)
    writecsv(D/'Profiles.csv','code contours start_mm section_mm volume_mm3 delta_mm3 omitted_mm3 excess_mm3 role'.split(),check)
    return len(check)


def main():
    a=build()
    r=inventory(a)
    r['profiles']=profiles(a)
    save('Transfer',r)
    print(r)


if __name__=='__main__':main()
