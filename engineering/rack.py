"""Low-voltage patch tray, installed underneath the dual console and sharing four screws."""
from .console import *
from a350.wiring import GROUPS,ENDS,RAIL_Y,terminals
from .loom_cad import solids,verify,spec,bend_solid
from .harness import bent
DEST=ROOT/'wiring'/'Rack'
RAILS=[('R02',-135.,135.,-RAIL_Y,(-125.,0.,125.)),
       ('R03',-67.,135., RAIL_Y,(-59.,0.,125.))]
MOUNT=[('S2',0,5),('S2',2,7),('FIO',1,14),('FIO',3,16)]
def pads():
    for x in (-132.,132.):
        for y in (-165.,165.):yield x,y

def terminal(part,name,w,h,z):
    # Dimensioned front/service envelope above the rail. Latch below flange omitted.
    raw=plate(w,h,z-7.5,.20,z=7.5)
    return Part(part,name,raw,'成品',CLOUD if part=='PT15'else GRAPHITE,'外购',
                '型材以上占位。尾钩在 35 mm 导轨上卡合。',.005)
def rail(code,a,b,y,xs):
    # NS35/7.5 unperforated steel. Roll radii omitted. Web entry from top.
    pts=[(-17.5,6.5),(-13.5,6.5),(-13.5,0.),(13.5,0.),(13.5,6.5),
         (17.5,6.5),(17.5,7.5),(12.5,7.5),(12.5,1.),(-12.5,1.),
         (-12.5,7.5),(-17.5,7.5)]
    p=Part(code,f'NS 35/7,5 定尺 {int(b-a)}',move(path(pts[0],pts[1:],0,b-a),XP),'钢',STEEL,'切割',
           '菲尼克斯 0801681 未打孔导轨定尺，按左端面定位钻底板。圆角与压筋以采购实物为准。')
    return p.drill([(x-a,0.)for x in xs],4.5,start=1,depth=1,through=True)
def install(A):
    A.stage='06 | 接线底板'
    for j in range(4):
        foot=A.items[f'Foot-{j+1}']
        foot.T=offset(*list(pads())[j],-12)
        foot.stage=A.stage
    targets=[]
    # Replace exactly four M3x8 under the outer corner posts with M3x20.
    p=Part('R01','可拆接线底板',plate(288.,360.,4.,10.),'6061-T6',DARK,'CNC','黑色阳极。背面安装脚垫。')
    for label,j,seq in MOUNT:
        n=f'E01.{seq:02}'
        old=A.items.pop(n)
        recv=f'Stand-{label}-45-{j}'
        assert np.allclose(A.items[recv].T[:2,3],old.T[:2,3])
        A.screws[:]=[s for s in A.screws if s['id']!=n]
        x,y=old.T[:2,3]
        targets.append(recv)
        p.drill((x,y),3.5,face='-Z',note='M3×20 加 8 厚隔套')
        A.put(Part('R04','隔套 Φ7/3.4 × 8',tube(3.5,1.7,0.,8.),'6061-T6',STEEL,'车铣','配磨，亦可外购同尺寸。'),
            T=offset(x,y,-8.),name=recv+'-riser')
    for _,_,_,y,xs in RAILS:p.drill([(x,y)for x in xs],4.5,note='导轨通孔')
    lower=A.put(p,T=offset(z=-12.))
    for j,name in enumerate(targets):A.bolts(lower,j,3,20,name,grip=16.,limit=4.8,note='替代 E01 对应短钉')
    A.stage='07 | 端子排'
    pts=circle(7./math.sqrt(3.),6,30)
    nt=Part('N04','M4 六角螺母',path(pts[0],pts[1:],-3.2,0.),'钢',STEEL,'紧固件').drill((0.,0.),tap=4)
    for code,a,b,y,xs in RAILS:
        run=A.put(rail(code,a,b,y,xs),T=offset(a,y,-8.))
        for j,x in enumerate(xs):
            z=A.put(nt,T=offset(x,y,-12.),name=code+'-nut'+str(j+1))
            A.allowed_exit[z.name]=1.8
            A.bolts(run,j,4,10,z.name,grip=5.,limit=5.,note='先锁导轨，螺母在 R01 背面，露出 1.8')
    end=terminal('PTE','D-PT 1,5/S 3208142',2.2,45.,32.)
    cli=terminal('PTC','CLIPFIX 35-5 3022276',5.2,48.6,37.1)
    wh=terminal('PT15','PT 1,5/S 3208100',3.5,45.,32.)
    for code,t in terminals().items():
        A.put(wh,T=offset(t['x'],t['y'],-8.),name=t['ref'])
    for bank,x,sign,names in GROUPS:
        width=3.5*sum(len(ENDS[k])for k in names)
        A.put(end,T=offset(x+width/2+1.1,sign*RAIL_Y,-8.),name=bank+'-end')
        for s in (-1,1):
            A.put(cli,T=offset(x+s*(width/2+2.6)+(2.2 if s==1 else 0.),sign*RAIL_Y,-8.),name=bank+'-stop'+str(s))
    return A
def breakout(w,tbl):
    # Bare conductor centres at the end of the bundle. Triangular lay for three cores.
    for (k,pin),t in tbl.items():
        x0,y0,z0=w[k]['p'][-1]
        sg=1. if t['y']>0 else -1.
        n=len(ENDS[k]);thick=k.startswith('P')
        r=.88 if thick else .57
        if n==3:
            x0+=(pin-2)*.65;z0+=.755 if pin==2 else -.38
        else:x0+=(pin-1.5)*(2.02 if thick else 1.32)
        # Wires rise clear of the housing as it approaches, then enter the top.
        xp=t['x'];yp=t['y']-sg*15.2
        lift=37.+abs(xp-x0)*.14
        nodes=[(x0,y0,z0),(x0,y0+sg*2.6,z0),(x0+(.65*(pin-(n+1)/2))+.21*(xp-x0),y0+sg*7.3,z0+1.7),(xp,yp-sg*8.,lift),(xp,yp,lift),(xp,yp,24.)]
        geom=[]
        pts,rad=bent(nodes,8.,.30,geom)
        yield k,pin,t,r,pts,rad,geom

def plate_dxf(A):
    import ezdxf
    p=A.parts['R01']
    dest=DEST/'DXF'
    dest.mkdir(exist_ok=True,parents=True)
    f=dest/'R01.dxf'
    doc=ezdxf.new('R2013',units=ezdxf.units.MM);m=doc.modelspace()
    doc.layers.add('OUTLINE',color=7);doc.layers.add('THRU',color=3)
    k=math.tan(math.pi/8.)
    b=[(-134,-180,0),(134,-180,k),(144,-170,0),(144,170,k),(134,180,0),(-134,180,k),(-144,170,0),(-144,-170,k)]
    m.add_lwpolyline(b,format='xyb',close=True,dxfattribs={'layer':'OUTLINE'})
    for q in p.holes:m.add_circle(q.p[:2],q.diameter/2,dxfattribs={'layer':'THRU'})
    doc.saveas(f)
    read=ezdxf.readfile(f)
    assert not read.audit().errors
    assert list(read.modelspace())[0].closed
    area=288.*360.-(4-math.pi)*100.-sum(math.pi*q.dxf.radius**2 for q in read.modelspace() if q.dxftype()=='CIRCLE')
    assert abs(area*4-p.data[0])<.001
def split(A,rows):
    from .pinlist import colours
    shade=dict(zip('红黑白棕黄蓝',('ab1222','20232a','ebebea','74371e','edbe43','2364ab')))
    out={};legs=[]
    for k,pin,t,r,pts,rad,G in breakout(rows,terminals()):
        s=bend_solid(G,r)
        length=props(s)[0]/(math.pi*r*r)
        legs.append((k,pin,t['ref'],round(length,3),round(rad,3),r*2,round(t['x'],4),round(pts[-1,1],4)))
        out[k+'-'+str(pin)]=(s,shade[colours(k)[pin-1]])
    return out,legs
def build():return install(setup())
def main():
    silent()
    A=build();F={'0':I}
    assert len(bolt_check(A,F))==46
    assert not internal(A)
    assert not overlap(A,F)
    spines={};rows=spec(spines)
    v,plugs,straps=solids(A,rows,spines)
    stubs,legs=split(A,rows)
    checks=verify(A,dict(**v,**stubs),rows)
    print(len(A.items),'bodies',len(legs),'wires',checks,flush=True)
    if checks['conflicts']or 'quick'in sys.argv:
        assert not checks['conflicts']
        return
    DEST.mkdir(parents=True,exist_ok=True)
    plate_dxf(A)
    # Console part models stay in enclosure/. Store this variant's full installed quantities.
    stock(A,F,DEST)
    report=[]
    for key in ('R01','R02','R03','R04'):
        p=A.parts[key]
        report.append(export_step([(key,p.solid,p.color)],DEST/'STEP'/(key+'.step')))
    items=list(placed(A,F))+[(n,*pair) for n,pair in (v|stubs).items()]
    extra=[(label+'-'+n,move(s,board_transform(label)),col)for label in LOCATION for n,s,col in bodies(label)]
    report.append(export_step(items+extra,DEST/'A350-Patch.step'))
    writecsv(DEST/'StepReadback.csv','file instances solids CAD_mm3 STEP_mm3 BREP'.split(),report)
    writecsv(DEST/'Fanout.csv','id pin terminal length_mm bend_mm od_mm terminal_X terminal_Y'.split(),legs)
    print(report[-1],flush=True)
    checks.update(installed_parts=len(A.items),wire_ends=len(stubs),terminal_blocks=44,
           note='Terminal and wire entry locations are service envelopes. Dress to the actual clamp. Nominal paths stop on the console side of the terminals.')
    (DEST/'Checks.json').write_text(json.dumps(checks,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
