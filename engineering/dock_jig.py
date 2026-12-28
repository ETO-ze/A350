"""Bench tools for cold pre-fit of loose M02 rings and M03 sleeves.

These tools do not connect to the changer. Local X,Y,Z = u,v,75.3-Y_RFQ.
No pressure, race, lock or contact parts are included. Millimetres.
"""
import json
from itertools import combinations
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from .geometry import (cyl,box,cut,join,rect,plate,path,op,BRepAlgoAPI_Common,props,
                       Part,offset,rx,YP,move,STEEL,EDGE,CLOUD,BRASS,bbox,sub,socket)
from .export import export_step,export_stl
from .projection import read_step
from .qc_request import ROOT,RF,write,read,sha
from .dock import OUT
from .tooling import QC_HOLES

BRASS_RED='9C252F'
WORK=OUT/'STEP'
D=ROOT/'mechanical'/'STEP'
POS={'TM'+str(i):q for i,q in enumerate(QC_HOLES,1)}
REF={'R1':(20.,0.),'R2':(0.,20.),'R3':(-20.,0.)}
SLEEVE={'P1':(11.,0.),'P2':(0.,11.),'P3':(-11.,0.),'P4':(0.,-11.)}
WITNESS=POS|{'TD':(0.,-20.)}|SLEEVE|REF
WIDTH={k:(8. if k.startswith('TM')else 5.5 if k=='TD'else 3.5 if k.startswith('P')else 4.)for k in WITNESS}
PICKUP=[(-11.2,0.),(11.2,0.)]
def detail():
    """JG1 plane B z=0. JG2 end pad z=0. JG3 seating plane z=0. JG4 nose z=0."""
    # B seats M02. The centre step catches the loose pilot on inversion.
    # Annular corner relief outside R26.5 prevents false readings on burrs.
    base=cut(cyl(33.,-2.5,10.),cyl(27.08,-3.,0.),cyl(12.7,-1.,4.),cyl(8.,-1.,11.),
             cut(cyl(27.08,-.2,.3),cyl(26.5,-1.,1.)))
    b=Part('JG1','四孔测量桥',base,'6061-T6',BRASS,'车铣','以 B 面到顶面各孔局部实测高度为准。')
    for name,p in WITNESS.items():
        b.drill(p,WIDTH[name],start=10.,depth=6. if name.startswith('P')else 10.,through=True,note=name)
    # Front profile on XZ, constant width. The .50 seating lip is a circle
    # of diameter 25.60 clipped by the two planar sides, not a rounded box.
    d=2*(1-math.sqrt(.5))
    profile=path((-16.,.5),[(16.,.5),(16.,4.5),(8.,4.5),
          (6.+d,4.5+d,6.,6.5),(6.,24.),(6.-d,26.-d,4.,26.),(-4.,26.),
          (-6.+d,26.-d,-6.,24.),(-6.,6.5),(-6.-d,4.5+d,-8.,4.5),(-16.,4.5)],-5.,5.)
    lip=cut(cyl(12.8,0.,.65), box(-14,14,-14,-5.,-1,1), box(-14,14,5.,14,-1,1))
    body=join(move(profile,YP),lip)
    tab=Part('JG2','定位套手提片',body,'6061-T6',BRASS_RED,'铣削','仅在松脱试件上沿轴线手提。禁用作解锁工具。')
    tab.drill(PICKUP,2.4,start=4.5,depth=4.5,through=True,note='配 M2×8，螺长实测')
    # One SLS print with two through-access sides. No tapped plastic.
    top=cut(plate(88.,74.,10.,6.,z=-7.5),cyl(27.35,0.,3.),cyl(24.5,-8.,1.))
    stand=join(top,*[rect(x-4.,x+4.,-33.,33.,2.,-64.,-7.)for x in (-38.,38.)],
               *[rect(x-7.,x+7.,-37.,37.,3.,-68.,-63.5)for x in (-37.,37.)])
    holder=Part('JG3','敞口托座',stand,'PA12',EDGE,'SLS','只承接散件，台面找平。禁止作机器支架。')
    push=Part('JG4','平端顶杆',join(cyl(3.2,-17.1,0.),cyl(7.,-41.,-17.)),
              'POM-C',CLOUD,'车铣','平端顶住单颗螺钉头的外圈，不嵌入六角孔。')
    return {j.code:j for j in (b,tab,holder,push)}

def ring():
    # Retrieve the real loose ring, locating dowel and screws from
    # both indexed assemblies. Validate both before using a common jig.
    rows=read(RF/'Index-C.csv')[1:]
    placed=[]
    for tool in ('T1','T2'):
        bodies=list(sub(read_step(RF/(tool+'.step'),one=False)))
        rec=[r for r in rows if r[0]==tool]
        m={label.split('_')[0]:move(b,rx(-90.)@offset(y=-75.3))for (_,label,*_),b in zip(rec,bodies,strict=True)}
        r={'M02':m[tool+'-S'],'M03':m[tool+'-pilot'],'QDP':m[tool+'-D']}
        r.update({k:m[tool+f'-S.{i:02d}'] for i,k in enumerate(POS,1)})
        placed.append(r)
    for k,obj in placed[0].items():
        for ref in ([placed[1][k],read_step(D/(k+'.step'))] if k in ('M02','M03')else [placed[1][k]]):
            if (abs(props(obj)[0]-props(ref)[0])>1e-4 or
                abs(bbox(obj)-bbox(ref)).max()>1e-5 or
                abs(common(obj,ref)-props(ref)[0])>.0001):
                raise ValueError(k+' differs from master')
    return placed[0]

def common(a,b):
    return abs(props(op(BRepAlgoAPI_Common,a,b))[0])

def check(key,parts):
    facts=[]
    for (a,x),(b,y) in combinations(parts.items(),2):
        dist=BRepExtrema_DistShapeShape(x,y)
        if not dist.IsDone():raise ValueError((key,a,b))
        d=dist.Value()
        v=common(x,y) if d<.00001 else 0.
        if v>.00001:raise ValueError((key,a,b,v))
        facts.append([key,a,b,round(d,7),round(v,8)])
    return facts
def plate_scene(p,base,selected):
    x,y=POS[selected]
    return {k:v for k,v in base.items()if k in ('M02','QDP',selected)}|{
        'JG1':move(p['JG1'].solid,offset(z=14.8)),
        'JG3':p['JG3'].solid,'JG4':move(p['JG4'].solid,offset(x,y,1.55))}
def extract_scene(p,base,s):
    # Negative local Z is outward at rear face. M5 screws already removed.
    return {k:v for k,v in base.items()if k in ('M02','QDP')}|{
        'JG1':move(p['JG1'].solid,offset(z=14.8)),
        'M03':move(base['M03'],offset(z=s)),
        'JG2':move(p['JG2'].solid,offset(z=s)@rx(180.)),
        **{'EX'+str(i):move(socket(2,8).solid,offset(x,y,s-4.5)@rx(180.))
           for i,(x,y)in enumerate(PICKUP,1)}}
def pilot_scene(p,base):
    # On a ground plate, not on the open (JG3) stand.
    return {k:v for k,v in base.items()if k in ('M02','M03','QDP')}|{
        'JG1':move(p['JG1'].solid,offset(z=14.8)),
        'REF_SURFACE':plate(96.,80.,8.,4.,z=-8.)}

def probe(p,scene):
    matches=[]
    for name,(x,y) in WITNESS.items():
        if name in POS:
            a=plate_scene(p,scene,name)
            v=22.55;k=name
        else:
            a=pilot_scene(p,scene)
            v,k= (17.8,'QDP')if name=='TD'else(17.,'M03')if name in SLEEVE else (14.8,'M02')
        rod=cyl(.5,v,41.,x,y)
        result=check('probe-'+name,a|{'PROBE':rod})
        points=[s[1]for s in result if s[2]=='PROBE'and s[3]<.00001]
        if points!=[k]:raise ValueError((name,points))
        space=min(s[3]for s in result if s[2]=='PROBE'and s[1]!=k)
        matches.append([name,k,*[round(t,5)for t in (x,y)],WIDTH[name],10.,round(24.8-v,4),round(v-14.8,4),space])
    return matches

def files(g,states):
    entries=[]
    for k,p in g.items():
        entries.append(export_step([(k,p.solid,p.color)],WORK/(k+'.step')))
    stl=export_stl(g['JG3'],OUT/'JG3.stl')
    fixtures={'M02':'D7D9DB','QDP':STEEL,'M03':'8C929B','REF_SURFACE':'A5BCC2'}
    for name,items in states.items():
        mat=offset(z=24.8)@rx(180.) if name=='Lift'else offset(z=68.)if name=='Screw'else offset(z=8.)
        block=[(k,move(v,mat),g[k].color if k in g else fixtures.get(k,'515963'))for k,v in items.items()]
        entries.append(export_step(block,WORK/(name+'.step')))
    write(OUT/'Readback.csv','file items solids mm3 reopen_mm3 status'.split(),entries)
    return entries,stl

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    a=ring();g=detail()
    hold=.08
    results=[];states={}
    for k in POS:
        trial=plate_scene(g,a,k)
        results.extend(check(k,trial))
        if k=='TM1':states['Screw']=trial
    states['Pilot']=pilot_scene(g,a)
    results.extend(check('flush',states['Pilot']))
    for s in [hold,.0,-.25,-1.,-2.2,-5.,-10.,-14.72,-17.,-20.]:
        trial=extract_scene(g,a,s)
        facts=check(f'pull{s:.2f}',trial)
        if s==hold:
            states['Lift']=trial
            assert any(set(i[1:3])=={'M03','JG1'} and i[3]<1e-6 for i in facts)
        results.extend(facts)
    readouts=probe(g,a)
    write(OUT/'Pairing.csv','position A B distance_mm interference_mm3'.split(),results)
    write(OUT/'Probe.csv','id contact x y opening H_ref depth projection other_gap'.split(),readouts)
    entries,stl=files(g,states)
    parts=[]
    for code,p in g.items():
        v,m=props(p.solid)
        lo,hi=bbox(p.solid)
        w,h,d=hi-lo
        parts.append([code,p.desc,1,p.material,p.method,w,h,d,round(v,4),p.note])
    parts.append(['EX','手提片随件螺钉',2,'钢','外购','','','','','M2×8 内六角圆柱头，装入手提片后伸出 3.5 实配。'])
    write(OUT/'Kit.csv','件号 名称 套用量 材料 工艺 X Y Z 净体积_mm3 备注'.split(),parts)
    allfiles=[WORK/x[0]for x in entries]+[OUT/'JG3.stl',OUT/'Probe.csv',OUT/'Kit.csv',OUT/'Pairing.csv']
    report=dict(frame='Fixtures in M02 local X,Y,Z = u,v,75.30-Y_RFQ. Lift exported upright, spun 180 deg about X.',
        scope='Bench tools only. STEP nominal contacts and dry-fit positions. Excludes OEM hardware, thread form, hand force, burrs and uncertainty.',
        tools=4,step_files=len(entries),reopened_solids=sum(x[2]for x in entries),
        tapped_shank='reduced to clear tap drill',identical_part_sets=['T1','T2'],
        configurations=len(set(r[0]for r in results)),pairs=len(results),
        intersection_max_mm3=max(r[4]for r in results),datum_checks=len(readouts),
        probe_diameter_mm=1.,pilot_free_mm=hold,projection_range_mm=[2.2,2.28],
        rod_to_stand_mm=min(row[3]for row in results if row[1:3]==['JG3','JG4']),
        pull_tab_to_ring_mm=min(row[3]for row in results if row[1:3]==['M02','JG2']),
        stl={'code':'JG3','faces':int(stl[0]),'volume_mm3':round(float(stl[1]),4),'watertight':True},
        hashes={p.relative_to(OUT).as_posix():sha(p)for p in allfiles})
    (OUT/'Jigs.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print({k:v for k,v in report.items()if k not in ('hashes','scope','frame')},flush=True)
if __name__=='__main__':main()
