"""Service immediately below W30-F. Fixed runs to the duct boundary, in world mm."""
from .stand import *
from .cabinet_runs import TAIL,PORT,USERLINK,GRID,WIRES,Grid,axis,extension,rectlen
from .cabinet_air import hoses,cables,arcs
from .loom_cad import bend_solid
from .geometry import axial
from functools import lru_cache
from dataclasses import dataclass
from a350.bench import PASS
from scipy.spatial import cKDTree
D=ROOT/'wiring'/'Transfer'
from a350.transfer_spec import GROUPS,anchors,machine,family,COL,spans
def radii(g):
    inner=GROUPS[g][-1]/2+.10
    outer=inner+(2 if g=='P0'else 1.8)
    return inner,outer,outer+.15,outer+.95
@lru_cache(None)
def saddle(g):
    w,b,r,xs,_=GROUPS[g]
    ri,re,rh,rf=radii(g);no={'P0':'1','D':'2','V':'3'}[g]
    z=cut(rect(-w/2,w/2,.25,18.,2.5,0.,14.),cyl(r,12.,15.),*[cyl(rh,-1.,16.,x)for x in xs])
    block=Part('H0'+no,'对合导向块 '+g,z,'POM-C',SHADOW,'CNC','一面沉避，中心在理论分缝处')
    block.drill([(-b,10.),(b,10.)],4.5)
    vol=join(tube(re,ri,-1.2,12.8),tube(rf,ri,-1.2,-.1),tube(rf,ri,12.1,12.8))
    ring=Part('H1'+no,'开口内衬 '+g,cut(vol,box(-rf-1,rf+1,-rf-1,.2,-2,14)),'TPU',COL[g],'FDM',
              '按实测外径调整。轴向受力由独立端固承担')
    return block,ring
@lru_cache(None)
def bridge(h):
    # Local Y runs along the cable, +Z normal to the table. Two halves are
    # relieved by .25 from the split, other dimensions in the cable frame.
    h=float(h)
    radius=radii('V')[2]
    channel=move(cyl(radius,-8,8),rx(-90))
    # Hard stops on both sides maintain the split even when the cap is seated.
    blank=cut(box(-16,16,-6,6,-10,.25),box(-6.75,6.75,-7,7,-.25,1))
    cap=Part('H06','吊夹下盖',cut(blank,channel),'POM-C',SHADOW,'CNC','槽两侧保留 0.5 高硬限位')
    cap.drill([(-10,0),(10,0)],4.5)
    top=join(box(-16,16,-6,6,.25,h-14),rect(-33,33,-6,6,2,h-14,h))
    body=Part('H04'if h>100 else'H05','视觉线吊夹 '+str(round(h)),cut(top,channel),'POM-C',SHADOW,'CNC')
    body.drill([(-25,0),(25,0)],4.5,start=h,depth=14,through=True)
    body.drill([(-10,0),(10,0)],tap=4,face='-Z',start=.25,depth=13,through=False,note='M4×0.7-6H 实牙至少 10.5')
    return body,cap
def cap_screws():
    for k,x,y,z,a in spans():
        for j,s in enumerate((-10,10),1):yield 'J-'+k+'-L'+str(j),(x+s*math.cos(a),y+s*math.sin(a),z-10)
def guides():
    items=[]
    disc=Part('HW4','ISO 7089 4.3×9×0.8',tube(4.5,2.15,0,.8),'钢',STEEL,'采购','200 HV 或以上')
    bolt=Part('HS4','ISO 4762 M4×20',join(socket(4,20).solid,cyl(2,-10.55,0)),'钢',INK,'采购','8.8 级')
    for k,(x,y,*_)in PASS.items():
        g=family(k);w,b,r,xs,_=GROUPS[g];block,ring=saddle(g)
        for side,rot in [('N',I),('S',rz(180))]:
            A=offset(x,y,-112)@rot
            label='Guide-'+k+'-'+side
            items.append(Placed(label,block,A,'guide'))
            for j,dx in enumerate(xs,1):
                items.append(Placed(label+'-in'+str(j),ring,A@offset(dx),'liner'))
    for k,x,y,z,a in spans():
        A=offset(x,y,z)@rz(math.degrees(a));upper,lower=bridge(-98-z)
        for i,block in enumerate([upper,lower]):
            items.append(Placed(k+'-keeper-'+str(i+1),block,A,'guide'))
            items.append(Placed(k+'-cuff-'+str(i+1),saddle('V')[1],A@offset(y=-6)@rx(-90)@rz(180 if not i else 0),'liner'))
    for ref,(x,y,z)in [(ref,(x,y,-112))for ref,(x,y)in anchors()]+list(cap_screws()):
        A=offset(x,y,z-.8)
        items.append(Placed(ref+'-face',disc,A,'guide-screw'))
        items.append(Placed(ref,bolt,A@rx(180),'guide-screw'))
    assert len(items)==74
    return items

@dataclass
class Lead:
    key:str
    cut:str
    start:str
    stop:str
    od:float
    radius:float
    color:str
    cps:list
    def __post_init__(self):
        self.curves,self.length,self.R,self.points=arcs(self.key,self.cps,self.radius)
        self.tree=cKDTree(self.points)
        self.shape=bend_solid(self.curves,self.od/2)
        assert abs(props(self.shape)[0]-math.pi*(self.od/2)**2*self.length)<.002
        assert np.allclose(self.points[0],self.cps[0])and np.allclose(self.points[-1],self.cps[-1])
        assert np.allclose(self.points[[1,-1],:2],self.points[[0,-2],:2])
        assert np.all(np.diff(self.points[:,2])<.00001)
        if self.stop.startswith('C8'):
            assert abs(self.points[-1,2]-(-179 if self.stop=='C81'else-194.5))<1e-7
        else:assert np.allclose(self.points[-1],USERLINK[self.cut][1])
    def row(self):return self.key,self.shape,self.color
def s_path(p,q,z,mid=None):
    return [p,(*p[:2],z),*([(*mid,z)] if mid else[]),(*q[:2],z),q]
def extensions(*,q1=False):
    # Positive Y half of P0, six independent pairs, return towards the centre.
    for i in range(6):
        for j in range(2):
            k='AX-%02d'%(2*i+2-j)
            p=(-510+(i-2.5)*2.80,-113.42+2.86*j,-126.)
            q=(-494.8+2.96*i,-17+5*j,-194.5)
            z=-167.7+4*j+1.63*i
            yield Lead(k,'48-'+str(i+1),'P0','C88',2.65,14.,'bf1e34'if j else '222630',s_path(p,q,z,(q[0],-70-.3*i+j)))
    # Negative Y half. CAN colours mark the pair, not the single cores.
    for k,u,v,d,x,z,r,dy,col in [
      ('SL7',-5.2,4.6,3.7,-459,-158,19,1,'596777'),
      ('C01-A',-3.9,8.35,3.2,-444,-154,24,-5,'2b70bc'),
      ('EM',0.,5.42,5.6,-452,-153,24,0,'1a2431'),
      ('C02-A',3.9,8.35,3.2,-436,-150.25,24,-10,'1e938b'),
      ('SL8',5.2,4.6,3.7,-428,-146,19,-5,'8499a9')]:
        if q1:
            from a350.wrist import OD
            d=OD.get(k,d)
            u,v,z,dy={
              'SL7':(-6.38,4.72,-159.25,0.),'C01-A':(-4.38,8.28,z,-7.75),
              'EM':(0.,5.65,z,0.),'C02-A':(4.38,8.28,z,-11.5),
              'SL8':(6.38,4.72,z,dy)}[k]
        p=(-510+u,-117-v,-126.);q=(x,-23.,-179.)
        yield Lead(k,k,'P0','C81',d,r,col,s_path(p,q,z,(x,p[1]+dy)))
    for k,X,Y in [('D1',-451,-13),('D2',-405,-12)]:
        p=TAIL[k][:3];q=(X,Y,-179)
        yield Lead(k,k,k,'C81',3.7,17.,'806a40',s_path(p,q,-145))
    for k,z,r,col in [('CAM-USB',-226.,44.,'242832'),('LDR-24',-174.,35.,'766644')]:
        label,q=USERLINK[k]
        yield Lead(k,k,label,'SITE',6.3,r,col,s_path(TAIL[label][:3],q,z))


def getrows(name):
    with (ROOT/'wiring'/'Cabinet'/(name+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.reader(f))[1:]
def wire_lengths(traces,*,arm=None):
    planning={r[0]:r for r in getrows('Cut')}
    ports=PORT.copy()
    for a in traces:
        if a.stop=='SITE':continue
        x,y,z=a.cps[-1]
        p=(x+540,-150-z,25-y)
        assert np.allclose(xyz('CP01',*p),a.cps[-1])
        ports['EL/'+a.key]=(p,(a.stop,axis(a.stop,p[0 if a.stop=='C81'else 1])),0)
    g=Grid(ports)
    detail=[];budget=[]
    for a in traces:
        cut=planning[a.cut]
        up,old,slack,prep=map(float,cut[5:9])
        up=(arm or {}).get(a.cut,up)
        legs=[]
        for w in getrows('WireList'):
            if w[4]!=a.cut or (a.stop=='C88'and w[0]!=a.key):continue
            if a.stop=='SITE':
                L,lane=0.,'SITE'
                port=w[3]
            else:
                port=next(t for t in w[2:4]if t in PORT)
                L,lane,_=g.path(port,'EL/'+a.key)
            assert lane==w[7]or lane=='SITE',(a.key,port,lane,w)
            total=up+TAIL[a.start][3]+a.length+L
            legs.append(total)
            detail.append([w[0],a.key,a.cut,w[2],w[3],lane,up,TAIL[a.start][3],round(a.length,2),round(L,2),round(total,2),int(prep),round(prep-total,2)])
        assert legs
        xmax=max(legs)
        budget.append([a.key,a.cut,len(legs),up,old,round(xmax-up,2),round(xmax-up-old,2),int(slack),
                 int(prep),round(prep-xmax,2),round(prep-slack-xmax,2)])
    return detail,budget
