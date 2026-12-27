"""V2 cold routing for both masts. The third jaw supports the cable jacket.

The SM volume is an allowance, not a dimensioned supplier reproduction.
Grade "D" adds two M4 holes to the shorter pole. E includes the holes.
"""
from .geometry import *
from .optics import CAP
from .light_rest import install,RESTS,HEIGHTS as HEIGHT,mounts,US,ROOTS
from .station import camera
from .wrist_parts import contacts,get,common,distance
from .export import silent,export_step,writecsv,export_stl
from .arm_loom import reference
from .validation import internal,overlap,bolt_check,state
from a350 import dress,spec
from a350.vision import write
from dataclasses import replace
DEST=spec.ROOT/'wiring'/'Light'
CLIPS=['V07-3','V08-3','V08-3.01','V08-3.02',*RESTS]
SM=(16.,16.,36.)    # service check allowance only
ERROR=10.
RREF=28.8
OFFSET=300.
def pole(p):
    assert len(p.holes)==12 and p.code in ('V02','V02E')
    if p.code=='V02':
        p.code='V02D';p.desc='原高立柱增装第三对线夹'
    p.note+=' +Y 面追加线夹孔 13 / 14，基准同下端面。'
    p.drill([(x,HEIGHT[p.code]-12.)for x,_ in CAP],tap=4,face='+Y',depth=14.,note='上夹，螺纹有效 11')
    return p
def attach(A):
    if A.items['V02'].part.code=='V02':
        p=A.parts.pop('V02');part=pole(replace(p,holes=list(p.holes)))
        A.items['V02'].part=part;A.parts[part.code]=part
    assert len(A.items['V02'].part.holes)==14
    stage=A.stage;A.stage='13'
    try:
        for k in ('V07','V08'):
            a=A.put(A.parts[k],0,offset(y=430.,z=HEIGHT[A.items['V02'].part.code]),k+'-3')
        A.bolts(a,range(2),4,35,'V02',grip=26.,limit=11.,note='夹护套，避开灯线插头')
        install(A)
        for key in CLIPS:assert key in A.items
    finally:A.stage=stage

def plan(extended):
    label='E'if extended else'D'
    sh,z=(-22.5,12.)if extended else(0.,0.)
    points=dress.lamp_nodes(sh,z)
    P,R=dress.round_path(points,dress.LAMP_BEND,10)
    assert len(P)==52 and abs(R-36.)<1.e-7 and R>RREF
    row=[];at=0.;H=None;upper=None
    for i in range(6):
        a,b=P[i*10:i*10+2]
        L=float(np.linalg.norm(b-a))
        text='灯尾'if i==0 else'LDR-24'if i>=4 else''
        def record(k,u,v,at,L,r='',desc=''):
            row.append([label,k,*np.round(u,5),*np.round(v,5),round(at,5),round(L,5),r,desc])
        if i==4:
            assert at<OFFSET<at+L and np.allclose(a[:2],[6.5,449.])and np.allclose(a-b,[0.,0.,L])
            upper=a[2];H=a[2]-(OFFSET-at)
            text='直段，估算插接中心 S300、Z'+str(round(H,3))
        record('L'+str(i+1),a,b,at,L,desc=text)
        at+=L
        if i<5:
            A=P[i*10+1:i*10+11]
            dl=np.linalg.norm(np.diff(A,axis=0),axis=1)
            assert np.ptp(dl)<1.e-6
            d=2*R*float(np.arcsin(dl/(2*R)).sum())
            record('B'+str(i+1),A[0],A[-1],at,d,R)
            at+=d
    assert abs(P[40,2]-upper)<.001
    high=HEIGHT['V02'+label]
    seat_gap=[float((high-5)-(H+SM[2]*.5+ERROR)),float((H-SM[2]*.5-ERROR)-(568.+5))]
    to_turn=float(upper-high-5)
    assert min(seat_gap)>0 and to_turn>5. and H-SM[2]*.5-ERROR>580.
    return dict(mast='V02'+label,levels=[172.,568.,high],mm=round(at,5),envelope=list(SM),
        assumption_s_mm=OFFSET,take_up_mm=ERROR,min_radius_mm=R,straight_start_z=round(float(upper),5),
        centre_xyz=[6.5,449.,round(float(H),5)],gap_to_clips_mm=np.round(seat_gap,5).tolist(),
        upper_clip_to_bend_mm=round(to_turn,5)),row
def allowance(info,stack=False):
    x,y,z=info['centre_xyz'];w,d,h=SM
    if stack:h+=2*ERROR
    return cut(plate(w,d,h,1.5,cx=x,cy=y,z=z-h*.5),cyl(3.40,z-h,z+h,x,y))

USB=(27.,13.5,48.)
IO=(6.2,7.7,6.9)
def camera_ends(extended):
    x,z=(-22.5,808.3)if extended else(0.,796.3)
    # +Y = lower mounting face. Looking along -Z from behind the
    # camera, both package axes are reversed w.r.t. the Basler print.
    w,d,h=USB
    b=plate(w,d,h,1.4,cx=x,cy=236.9,z=z)
    b=cut(b,cyl(3.4,z-.25,z+h+.25,x,236.9))
    io=cyl(6.95,z,z+IO[2],x-IO[0],230.-IO[1])
    return [('USB_CLEARANCE_ONLY',b,'413F45'),('IO_UNUSED',io,'858489')]

def survey(A,extended):
    from . import c6_optics as opt
    from .c6_rise import wires
    flag='E'if extended else'D'
    if not extended:attach(A)
    elif A.items['V02'].part.code=='V02':opt.place(A)
    info,ctl=plan(extended)
    ends=camera_ends(extended)
    shape=allowance(info,True)
    if extended:r,items,ticks=wires()
    else:
        def both(q,F):
            a=dress.routes(q,F);return {k:a[k]for k in ('V1','V2')}
        r,items,ticks=reference(both)
    v1,v2=items
    assert abs(float(r[1][4])-info['mm'])<.006 and r[1][5]==info['min_radius_mm']
    assert float(r[0][5])>41.
    s=opt.unit(A);parts=[(k,get(s,k),v.part.color)for k,v in s.items.items()]
    assert len(parts)==57
    assert len(internal(s))==0
    assert not overlap(s,state(),min_volume=.0001)
    clash=contacts(items,parts)+contacts(items[:1],items[1:])+contacts([('SM',shape)],parts+items)
    clash+=contacts(ends,items+parts)+contacts(ends[:1],ends[1:])
    assert not clash,clash
    gap=distance(v1[1],shape)
    assert gap>1.
    joint=allowance(info)
    solids=parts+items+ends+[('SM_CLEARANCE_ONLY',joint,'524F47')]
    lead=[v[2:]for v in ticks if v[0]=='V1']
    off=float(lead[1][2]-lead[0][2])
    assert off>USB[2]+5.
    info.update(USB_footprint_mm=USB,USB_first_tangent_mm=round(off,5),
        USB_IO_min_gap_mm=round(distance(ends[0][1],ends[1][1]),5),
        USB_V04_min_gap_mm=round(distance(ends[0][1],get(A,'V04')),5))
    result=export_step(solids,DEST/('Light-'+flag+'.step'))
    info.update(checked_solids=len(solids),USB_to_SM_mm=round(gap,5),readback=result,volume_hits=clash,
       geometry_scope='Static, 16 x 16 x 36 SM clearance proxy. Probe extended +/-10 along Z. Jackets OD <=6.3, no nominal sag. Verify actual length, housing and bend at both leads.')
    return info,ctl,r,ticks

def checks(A,alt):
    m=A.items['V02'].part.code
    heads=[k for k,v in A.items.items() if v.stage=='13']
    rows=[];seats=[];holes=[];sizes=[]
    objs=[(k,get(A,k)) for k in heads]
    for b in A.screws:
        if b['base']not in US and not b['base'].startswith('V08-'):continue
        H=A.items[b['id']]
        assert b['id']in heads and b['m']==4
        # Driver axis all the way down to head seat. Remove target screw.
        axis=move(cyl(4.,0.,120.),H.T)
        hits=contacts([('axis',axis)],[(k,t)for k,t in objs if k!=b['id']])
        assert not hits,hits
        rows.append([m,b['id'],b['part'],b['base'],b['target'],b['grip'],b['engagement'],
            *np.round(H.T[:3,3],4),*np.round(H.T[:3,2],4),8.,120.,'PASS'])
    assert len(rows)==10
    for j,(k,(T,tip,ang,straight))in enumerate(mounts(alt).items()):
        seats.append([m,k,'V'+str(j+1),*tip.round(5),round(ang,5),round(float(straight),4)])
        h,spin=ROOTS[k]
        z=T@rz(spin)
        # Across the slot. Also check nominal padded cable segment along
        # the crown and a 60 mm radial insertion of the jacket.
        strap=move(box(-20.,20.,-2.5,2.5,h-9.15,h-7.65),z)
        sleeve=move(cyl(3.85,-7.,7.),z@offset(z=h)@YP)
        sweep=move(box(-3.25,3.25,-7.,7.,h,h+60.),z)
        hits=contacts([('strap',strap),('sleeve',sleeve),('fit',sweep)],objs)
        assert not hits,hits
    for tag in ('V02','V03','V09','V10'):
        p=A.items[tag].part
        if alt and tag in ('V09','V10'):continue
        for j,h in enumerate(p.holes,1):
            holes.append([p.code,j,*np.array(h.p).round(5),*h.normal,h.diameter,h.depth,'M'+str(h.tap)if h.tap else'',
                '通'if h.through else'盲',h.note])
        sizes.append([p.code,p.desc,p.method,p.material,1,*np.ptp(p.data[2],axis=0).round(5),
            round(1000*p.data[3],4),p.note])
    return rows,seats,holes,sizes

def main():
    from .c6_rise import fitted
    silent();DEST.mkdir(parents=True,exist_ok=True)
    vals=[];routes=[];starts=[];circuits=[]
    axes=[];rests=[];drills=[];sizes=[];check=[];stl=[]
    for alt in (False,True):
        a=fitted()
        data,rows,vectors,ticks=survey(a,alt)
        assert len(bolt_check(a,state()))==290
        vals.append(data);routes.extend(rows)
        starts.extend([[data['mast'],*r]for r in ticks])
        circuits.extend([[data['mast'],*r]for r in vectors])
        ax,rs,hs,sz=checks(a,alt)
        axes.extend(ax);rests.extend(rs);drills.extend(hs);sizes.extend(sz);check.append(data['readback'])
        if not alt:
            for key in ('V02D','V03D','V09','V10'):
                p=a.parts[key]
                check.append(export_step([(key,p.solid,p.color)],DEST/(key+'.step')))
                if key in US:
                    n,v=export_stl(p,DEST/(key+'.stl'))
                    stl.append([key,n,round(float(v),5),round(float(p.data[0]),5),'PASS'])
    writecsv(DEST/'Drill.csv','件号 孔 X Y Z nx ny nz 底孔直径 整径深 螺纹 贯通 说明'.split(),drills)
    writecsv(DEST/'Saddles.csv','立柱 件号 线号 X Y Z XY线向_deg 两端最小直段_mm'.split(),rests)
    writecsv(DEST/'Parts.csv','件号 名称 工艺 材料 每种配置数量 长 宽 高 单重_g 说明'.split(),sizes)
    writecsv(DEST/'Access.csv','mast screw sku base target grip engagement X Y Z nx ny nz D L checked'.split(),axes)
    writecsv(DEST/'Readback.csv','file instances solids CAD_mm3 STEP_mm3 BREP'.split(),check)
    writecsv(DEST/'Mesh.csv','part faces STL_mm3 CAD_mm3 volume'.split(),stl)
    assert len(drills)==64 and len(axes)==20 and len(sizes)==6 and len(check)==6
    writecsv(DEST/'Lamp.csv','版本 顺序 X0 Y0 Z0 X1 Y1 Z1 起始S 段长 半径 说明'.split(),routes)
    writecsv(DEST/'Route.csv','mast lead from_to frame OD_mm length_mm radius_mm X0 Y0 Z0 X1 Y1 Z1'.split(),circuits)
    writecsv(DEST/'Centreline.csv','mast lead point X Y Z'.split(),starts)
    write(DEST/'Light.json',dict(FCB2_ref_mm=RREF,Basler_2200000621_fixed_radius_mm=28.,cases=vals))
    for v in vals:print(v,flush=True)
if __name__=='__main__':main()
