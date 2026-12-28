"""Machined subplates, removable plug-in tray and secondary power equipment.
Millimetres. Backplates are separate from the load-bearing frame and enclosure.
No STEP file represents installed mains wiring or a safety system.
"""
from .cabinet_layout import *
from .geometry import (Part,box,plate,rect,cyl,join,cut,valid,tube,move,offset,
    I,SOCKET,HEAD,TAPS,sub,op,BRepAlgoAPI_Common,props,bbox,socket,CLR,group)
from .export import export_step,silent,placed
from .rack import rail
from .projection import read_step
from functools import lru_cache
from collections import namedtuple,Counter
import json,sys,itertools
import ezdxf
from ezdxf import units
DARK='373F49';STEEL='ABBAC6';RUBY='9D1C2C';MAT='59636D';GOLD='BD8E49'
L=DEST/'STEP'
def pt(U,V,N=0.):return offset(U,-V,N)
Piece=namedtuple('Piece','id code shape color model')
class Panel:
    def __init__(self,k):
        self.k=k
        w,h,t=PANEL[k]
        self.base=Part(k,'配气侧板'if k=='CP02'else'直流安装板',rect(0,w,-h,0,8,-t,0),'6061-T6',STEEL)
        self.holes=[];self.contents={};self.stock={};self.screws=[];self.tools=[]
        for i,(x,y)in enumerate(mount(k),1):self.drill('FRAME-'+str(i),x,y,d=8.5)
    def drill(self,name,u,v,m=0,d=None):
        self.base.drill((u,-v),d,tap=m,start=0,depth=PANEL[self.k][2],through=True,note=name)
        self.holes.append([self.k,len(self.holes)+1,name,round(u,4),round(v,4),d or TAPS[m],('M'+fmt(m))if m else 'THRU'])
    def put(self,name,code,shape,color,transform,model='envelope'):
        assert name not in self.contents
        self.contents[name]=Piece(name,code,move(shape,transform),color,model)
    def fit(self,q,T=I,name=''):
        self.stock[q.code]=q
        self.put(name or q.code,q.code,q.solid,q.color,T,'machined')
    def bolt(self,ref,u,v,m,length,grip,kind='',hold=False):
        name=ref+'-'+str(1+sum(t[2]==ref for t in self.screws)).zfill(2)
        self.drill(name,u,v,m)
        engagement=length-grip;limit=PANEL[self.k][2]
        assert .85*m<=engagement<=limit,(name,engagement,m)
        self.screws.append([self.k,name,ref,round(u,3),round(v,3),'M'+fmt(m)+'×'+fmt(length),SOCKET[m],grip,
                      round(engagement,3),round(limit-engagement,3),'复测'if hold else '名义',kind])
        s=screw(m,length)
        self.put('SH-'+name,s.code,s.solid,'323841',pt(u,v,grip),'fastener')
    def finish(self):
        self.fit(self.base)
        self.check()
        return self
    def check(self):
        w,h,t=PANEL[self.k]
        for i,(k,j,n,u,v,d,kind)in enumerate(self.holes):
            D=d if kind=='THRU'else float(kind[1:])
            assert min(u,v,w-u,h-v)>D/2+2,(n,u,v)
            for row in self.holes[:i]:
                assert math.hypot(u-row[3],v-row[4])>(D+row[5])/2+1,(n,row)
        for a in self.contents.values():
            b,c=bbox(a.shape)
            back=10.1 if a.id.startswith(('SH-PS','SH-CA7'))else t
            assert b[0]>=-.0001 and c[0]<=w+.0001 and c[1]<=.0001 and b[1]>=-h-.0001 and b[2]>=-back-.001,(a.id,b,c)
    def world(self):
        return [(a.id,move(a.shape,TRANS[self.k]),a.color)for a in self.contents.values()]

@lru_cache(maxsize=None)
def screw(m,l):return socket(m,l)
def duct(k,direction,u,v,length):
    # Stock with lid. Render outer walls, clear channel and lid as one cut item.
    # Actual punch pattern and retention lips depend on the purchased duct.
    w=duct_width(k)/2
    shape=cut(box(0,length,-w,w,0,60),box(-1,length+1,-w+2,w-2,2,58))
    s=Part(k,'CD '+str(duct_width(k))+'×60 定尺 '+fmt(length),shape,'PVC','647079','切割')
    s.drill([(d,0.)for d in dpts(length)],4.5,start=2,depth=2,through=True)
    T=pt(u,v)@(rz(-90)if direction=='V'else I)@offset(x=-length/2)
    return s,T
def patch_variant():
    # R01-V preserves R01's 10 existing holes, faces and service datum.
    original=read_step(ROOT/'wiring/Rack/STEP/R01.step')
    p=Part('R01-V','柜装接线板',original,'6061-T6',DARK)
    p.drill(DRILL_V,4.5,start=4,depth=4,through=True)
    assert np.allclose(bbox(p.solid),[[-144,-180,0],[144,180,4]])
    return p
def receive(thickness=4):
    # Rear ledge and four relieved screw ways. Left edge is on -X.
    s=box(-51.5,51.5,-90,90,0,thickness)
    for x,y in dsrx():
        x-=DSR[0];y=DSR[1]-y
        d=1 if y>0 else -1
        s=cut(s,cyl(2.56,-1,thickness+1,x,y),box(x-2.56,x+2.56,min(y,y+5*d),max(y,y+5*d),-1,thickness+1))
    return join(s,box(-51.5,51.5,-80.,80.,thickness,26))
def resistor():
    # RH005. Body, tabs, terminals and clearance. Hole diameter 2.36.
    a=box(-7.62,7.62,-4.24,4.24,0,8.13)
    for k in [-1,1]:
        x=5.64*k;y=6.225*k
        a=join(a,box(x-1.98,x+1.98,min(0,y-1.98),max(0,y+1.98),0,1.65))
        a=cut(a,cyl(1.18,-1,3,x,y))
    # Flat tab end limits are +/-14.29, each insulated after termination.
    return join(a,box(-14.29,14.29,-.635,.635,2.745,4.015))

def front():
    f=Panel('CP01')
    for name,(l,r,v,holes)in RAILS.items():
        p=rail(name,0,r-l,0,holes);f.fit(p,pt(l,v))
        for dx in holes:f.bolt(name,l+dx,v,4,6,1,'1 厚导轨底，装器件前固定')
    for name,(direction,u,v,length,use)in DUCTS.items():
        p,pose=duct(name,direction,u,v,length)
        f.fit(p,pose)
        for h in p.holes:
            x,y,_=(pose@np.r_[h.p,1])[:3]
            f.bolt(name,x,-y,4,6,2,'仅固定底槽。按实际冲孔与底厚配作，先取下盖',True)
    for i,(x,y)in enumerate(LACE,1):
        a=cut(plate(15,18,4,2),cyl(1.7,-1,5))
        f.put('CA3-L'+str(i),'CA3',a,DARK,pt(x,y))
        f.bolt('CA3L',x,y,3,8,4.,'信号段扎线座，按实际底厚与孔型复测',True)
    for n,(r,code,u,v)in DIN.items():
        s=T[code]
        if code=='TG':
            # Base plus a projection for the removable component carrier.
            # Keep full DIN dimensions reserved, including the extraction side.
            body=join(box(-2.6,2.6,-42,42,7.5,36.5),box(-2.55,2.55,-12.1,12.1,36.,s.n))
        else:body=box(-s.w/2,s.w/2,-s.h/2,s.h/2,7.5,s.n)
        f.put(n,code,body,s.color,pt(u,v))
    f.put('DSR','DSR',receive(),'477985',pt(*DSR))
    for u,v in dsrx():f.bolt('DSR',u,v,4,10,4.,'以实物卡槽厚度、开度和头部压边为准',True)
    f.put('RD','RH005',resistor(),GOLD,pt(*RD))
    for u,v in rdx():f.bolt('RD',u,v,2,6,1.65,'先实测两耳孔径、厚度与方向，核对螺钉头',True)
    u,v,n=PATCH
    # Add only the changes to the patch tray here. Other 799 solids come from
    # the exact rack stack at its original datum and are checked separately.
    f.fit(patch_variant(),pt(u,v,n-12))
    sp=Part('CR7','隔套 10 / 4.5 × 11',tube(5,2.25,0,11),'6061-T6',GOLD,'车铣')
    for i,(x,y)in enumerate(DRILL_V,1):
        f.fit(sp,pt(u+x,v-y),'CR7-'+str(i))
        f.bolt('R01-V',u+x,v-y,4,20,15.,'贯穿底板与隔套，逐处见证')
    for tag,(panel,x,y,w,h,d,note)in PROVIDERS.items():
        if panel==f.k and w:f.put('SERVICE','EXT',plate(w,h,d,2.),'845567',pt(x,y),'reserve')
    return f.finish()

def rack_rest():
    # Take every actual body and conductor, not just a cuboid.
    from . import rack
    A=rack.build();spines={};spec=rack.spec(spines)
    v,_,_=rack.solids(A,spec,spines)
    stubs,_=rack.split(A,spec)
    items=[(k,s,col)for k,s,col in placed(A,{'0':I},lambda a:a.name!='R01')]
    items += [(n,*pair)for n,pair in (v|stubs).items()]
    items += [(label+'-'+n,move(s,rack.board_transform(label)),col)
              for label in rack.LOCATION for n,s,col in rack.bodies(label)]
    assert len(items)==799,len(items)
    return [('Patch-'+name,move(s,pt(*PATCH)),col)for name,s,col in items]
def collisions(f,extra=()):
    # Boolean volume, not just a box test. Parts already validated in the
    # original patch do not need to be checked against one another here.
    data=[(n,s)for n,s,c in extra]+[(a.id,a.shape)for a in f.contents.values()]
    bs=np.array([bbox(s)for n,s in data])
    results=[];calls=0;tools=[]
    for j in range(len(extra),len(data)):
        n,b=data[j]
        sel=np.nonzero(np.min(np.minimum(bs[:j,1],bs[j,1])-np.maximum(bs[:j,0],bs[j,0]),axis=1)>.00001)[0]
        for i in sel:
            calls+=1
            m,a=data[i]
            inter=op(BRepAlgoAPI_Common,a,b)
            if any(True for _ in sub(inter)):
                v=abs(props(inter)[0])
                if v>1.e-4:results.append([n,m,round(v,5)])
    print(f.k,len(data),'bodies',calls,'common checks',len(results),'hits',results[:10],flush=True)
    assert not results,results
    return dict(parts=len(data),exact=calls,hits=results)

def air_panel():
    from a350.kinematics import ry
    f=Panel('CP02')
    def shim(code,x,b,L,W,t,drill,D):
        q=Part(code,'安装垫板',plate(L,W,t,1.0),'6061-T6',MAT)
        q.drill([(a-x,b-y)for a,y in drill],D)
        f.fit(q,pt(x,b),code+'-'+str(sum(a.code==code for a in f.contents.values())+1))
    x,y=MAN
    h=[(x+7,y+33),(x+107,y+7)]
    shim('CA1',x+57,y+20,114.,40.,1.5,h,6.6)
    s=box(0,114,-40,0,1.5,31.5)
    for u,v in h:
        s=cut(s,cyl(3.3,1.,32,u-x,y-v),cyl(5.5,24.7,32,u-x,y-v))
        f.bolt('MAN',u,v,6,30,24.7,'原厂 6.8 深孔座，含 CA1 垫板，先配作',True)
    f.put('MAN','FR8',s,STEEL,pt(x,y))
    f.put('MAN-CAP','B38',cyl(11.5,0,6.),DARK,pt(x+114.,y+20.,16.5)@ry(90))
    for tag,(x,b,L)in VALVES.items():
        # X=0 references the outer end of the solenoid coil before fitting plug.
        # Working body H1=40.4, H3=5.8. Port positions are drawn separately.
        a=join(box(30.6,L,0,40.4,0,21.1),box(0,30.6,8,33.7,1.2,19.9))
        for u in (78.5,96.5):
            a=cut(a,cyl(2.2,-1,22,u,5.8))
            f.bolt(tag,x+u,b-5.8,4,25,21.1,'VUVS-L20 侧装孔位，槽孔居中，先比对实物',True)
        f.put(tag,'V52'if tag=='V1'else'V32',a,'4B555F',pt(x,b))
        f.put('PLUG-'+tag,'MSSD',box(-32,0,-17,15,1,23),DARK,pt(x,b-20.9))
    for tag,(x,b)in PRESS.items():
        vac=tag.startswith('PS6');H=98. if vac else 77.3;V=32. if vac else 18.5
        a=box(-15,15,0,H,0,30)
        for u in [-10.,10.]:
            a=cut(a,cyl(2.6,-1,31,u,V))
            # Rear screws end inside the retainer. No head or washer under
            # the DIN 43650 plug. These switches go on before hanging CP02.
            ref=tag+('-01'if u<0 else'-02')
            f.drill(ref,x+u,b-V,d=4.8)
            f.put('SH-'+ref,'SH4-40',screw(4,40).solid,'323841',pt(x+u,b-V,-6.)@rx(180),'fastener')
            f.screws.append([f.k,ref,tag,x+u,b-V,'M4×40',3,36,4,4,'复测','板背上钉，旋入正面 CA4。确认压条上缘至插座的实际间隙'])
        f.put(tag,'VPEV'if vac else'PEV',a,'5B8393',pt(x,b))
        cap=Part('CA4','压力开关正面压条',plate(29.8,12.,8.,1.),'304',GOLD)
        cap.drill([(-10.,3.25),(10.,3.25)],tap=4,face='-Z')
        f.fit(cap,pt(x,b-V+3.25,30.),'CA4-'+tag)
        # Stepped central interface and the outward gland. The mating-zone
        # lower edge is a drawing-based envelope, to be gauged on receipt.
        body=box(-15,15,V+3.6,H-11.,30.,63.)
        gland=box(-15,15,44 if vac else 14.,H if vac else 63.,55.,78.)
        f.put('PLUG-'+tag,'SOCKA',join(body,gland),DARK,pt(x,b))
    for tag,(x,b)in EJECT.items():
        h=[(x-6.9,b+dx)for dx in (25.,45.)]
        shim('CA2',x+.8,b+35.,26.2,51.,13.,h,4.5)
        a=join(box(9.5,60.5,0,26.2,13,27),box(0,9.5,5.8,18.8,13.5,26.5),
               box(28.5,41.5,26.2,35.7,13.5,26.5),
               move(cyl(6.9,0,42.4),offset(60.5,12.3,20)@ry(90)))
        for u,v in h:
            a=cut(a,cyl(2.15,12,28,v-b,5.4))
            f.bolt(tag,u,v,4,32,27.,'含 CA2，M4×35 修至 32。留出排气空间，紧固依原厂',True)
        f.put(tag,'VN07',a,'687F89',pt(x-12.3,b)@rz(-90))
    for tag,(x,y)in FILTER.items():
        # The actual body snaps into the supplied bracket after fastening.
        clip=box(5.8,39.1,-11.5,11.5,0,2.)
        for u in [15.7,29.2]:
            clip=cut(clip,cyl(2.25,-1,3,u,0))
            f.bolt(tag,x+u,y,4,6,2.,'按实际支架厚度选长，先锁支架再卡入滤芯',True)
        f.put(tag+'-B','ZFC-B',clip,MAT,pt(x,y))
        a=join(move(cyl(10.3,0,53.9),offset(0,0,20)@ry(90)),
               box(8,38,-11.5,-8.4,2.,24.),box(8,38,8.4,11.5,2.,24.),
               box(33,41,-4,4,28.,33.4))
        f.put(tag,'ZFC53',a,'91ADB0',pt(x,y))
    for name,u,v,n,d,length,diam,ref in nipples():
        R={'U':rx(-90),'D':rx(90),'L':ry(-90),'R':ry(90),'F':I}[d]
        # FR front and side fitting origins include the 1.5 mm spacer.
        f.put('PORT-'+name,ref,cyl(diam/2,0,length),'82939F'if ref in ('3568','2307')else STEEL,
              pt(u,v,n+(1.5 if name.startswith('MAN.')else 0.))@R)
    for tag,(x,y,d)in TEES.items():
        L=tee_end(d)
        # QST through holes transverse to the pipe plane per QS dimensional
        # table. Plates support both bosses, never hang the tee by the tubes.
        six=d==6
        r,b,h=(6.5,6.75,8.)if six else(5.,5.2,6.5)
        s=join(box(-r,r,-r,r,-r,r),move(cyl(r,-L,L),ry(90)),move(cyl(r,0,L),rx(90)),
               *(cyl(2.85,-b,b,i*h,-h)for i in [-1,1]))
        s=cut(s,*(cyl(1.6,-b-1,b+1,i*h,-h)for i in [-1,1]))
        t=TEE_N[tag]
        o=pt(x,y)@rz(TEE_R[tag])@offset(y=-h)
        f.put(tag,'QST'+fmt(d),s,'377D9D',pt(x,y,t)@rz(TEE_R[tag]),'inline')
        code='CA7'if six else 'CA5'if tag in ('TL','TU')else 'CA6'
        shoe=Part(code,'三通支座',plate(30. if six else 26.,2*h,t-b,1.),'6061-T6',MAT)
        centers=[(-h,0.),(h,0.)]
        if six:
            for face in ['+Z','-Z']:shoe.drill(centers,tap=3,depth=12.,face=face)
        else:shoe.drill(centers,3.4)
        f.fit(shoe,o,code+'-'+tag)
        for j,(u0,v0)in enumerate(centers,1):
            u,v=(o@np.array([u0,v0,0,1.]))[:2];v=-v
            if six:
                n='CA7-0'+str(j)
                f.drill(n,u,v,d=3.4)
                f.put('SH-'+n,'SH3-14',screw(3,14).solid,DARK,pt(u,v,-6.)@rx(180),'fastener')
                f.screws.append([f.k,n,'CA7',u,v,'M3×14',2.5,6.,8.,4.,'复测','背面穿 CP02 后旋入 CA7 底面，背面安装'])
                n='TE-0'+str(j)
                f.put('SH-'+n,'SH3-20',screw(3,20).solid,DARK,pt(u,v,t+b),'fastener')
                f.screws.append([f.k,n,'TE',u,v,'M3×20',2.5,13.5,6.5,5.5,'复测','TE 从正面旋入 CA7 前端，核凸台接触'])
            else:f.bolt(tag,u,v,3,25 if code=='CA5'else 30,t+b,'含 '+code+' 三通支座，先核凸台面，塑料件轻紧',True)
    for i,(x,y)in enumerate(STRAPS,1):
        a=cut(plate(15,18,4,2),cyl(1.7,-1,5))
        f.put('CA3-'+str(i),'CA3',a,DARK,pt(x,y))
        f.bolt('CA3',x,y,3,8,4.,'电缆用固定座，按采购底厚与孔型复测',True)
    return f.finish()

def access(f,rest):
    # Tool and screw removal paths after the panel has been assembled. The
    # original R01 cover-to-PCB/loom verification is in engineering.mating.
    seq=[(a.id,a.shape,bbox(a.shape))for a in f.contents.values()]
    extra=[(k,s,bbox(s))for k,s,c in rest]
    seq+=extra;allbox=np.array([b for _,_,b in seq])
    def candidates(b,touch=1.e-5):
        return np.flatnonzero(np.min(np.minimum(allbox[:,1],b[1])-np.maximum(allbox[:,0],b[0]),axis=1)>touch)
    rows=[]
    for _,n,ref,u,v,spec,af,g,e,p,status,rm in f.screws:
        m,l=map(int,spec.lstrip('M').split('×'))
        x,y=u,-v;rear=ref in PRESS or ref=='CA7'
        level=-PANEL[f.k][2]if rear else g+(85 if ref=='TE'else 0.)
        a=level-m if rear else level+m
        hits=[]
        for rad,dist,d in [(HEAD[m]/2+.05,l+2,'H'),(af/math.sqrt(3)+.05,75,'T')]:
            z=a-dist if rear else a+dist
            tool=cyl(rad,min(a,z),max(a,z),x,y)
            for j in candidates(bbox(tool)):
                tag,s,bb=seq[j]
                if tag=='SH-'+n:continue
                shape=op(BRepAlgoAPI_Common,s,tool)
                if any(True for _ in sub(shape))and abs(props(shape)[0])>1.e-4:
                    hits.append((tag,d))
        blockers=sorted(set(key for key,d in hits))
        mandatory=[]
        for b in blockers:
            if b in DIN and ref.startswith('CR'):continue
            if b in DUCTS and b==ref:continue
            if ref.startswith('FL') and b==ref:continue
            mandatory.append(b)
        assert not mandatory,(n,mandatory)
        rows.append([f.k,n,'背面'if rear else'正面',af,round(af/math.sqrt(3)+.05,3),round(HEAD[m]/2+.05,2),
          ' '.join(k for k,d in hits if d=='H'),' '.join(k for k,d in hits if d=='T'),
          '先拆卡装件'if blockers and not ref in DUCTS else '先开线槽盖'if blockers else '轴向无挡件'])
    covers=[]
    if rest:
        for label in ['E7','E8']:
            step=next(r for r in read('assembly/panel-steps.csv')if r[0]=='OP-'+label)
            names=set((step[3]+' '+step[4]).split())
            bodies=[b for n,s,b in extra if n.replace('Patch-','',1).split('_',1)[0]in names]
            assert len(bodies)==len(names)
            lo=np.min(np.asarray(bodies)[:,0],axis=0)
            hi=np.max(np.asarray(bodies)[:,1],axis=0)
            # New parts must also clear the continuous swept box of the cover.
            box3=np.array([lo,hi+[0.,0.,85.]])
            blocked=[seq[j][0]for j in candidates(box3)if j<len(f.contents)]
            assert not blocked,(label,blocked)
            covers.append(dict(group=label,objects=len(names),removed_mm=85.,
                         lower=lo.round(4).tolist(),upper=box3[1].round(4).tolist(),additional_blockers=blocked))
    return rows,covers
def dxf(p):
    code=p.code
    d=DEST/'DXF';d.mkdir(exist_ok=True)
    doc=ezdxf.new('R2013',units=units.MM);m=doc.modelspace()
    for name,c in [('OUTLINE',7),('THRU',3),('TAP_M2',4),('TAP_M3',2),('TAP_M4',1),('TAP_M6',6)]:doc.layers.add(name,color=c)
    if code=='R01-V':
        source=ezdxf.readfile(ROOT/'wiring/Rack/DXF/R01.dxf')
        for e in source.modelspace():m.add_entity(e.copy())
    else:
        r=8 if code.startswith('CP')else 1.
        (x,y,z),(X,Y,Z)=bbox(p.raw)
        k=math.tan(math.pi/8.)
        v=[(x+r,y,0),(X-r,y,k),(X,y+r,0),(X,Y-r,k),(X-r,Y,0),(x+r,Y,k),(x,Y-r,0),(x,y+r,k)]
        m.add_lwpolyline(v,format='xyb',close=True,dxfattribs={'layer':'OUTLINE'})
    holes2=p.holes
    if code=='CA7':
        holes2=holes2[:2]
        doc.layers.add('TAP_M3_BOTH_D12',color=2)
        assert [h.p[:2] for h in p.holes[2:]]==[h.p[:2] for h in holes2]
    for h in holes2:
        layer='TAP_M3_BOTH_D12'if code=='CA7'else 'TAP_M'+str(h.tap)if h.tap else'THRU'
        m.add_circle(h.p[:2],h.diameter/2,dxfattribs={'layer':layer})
    file=d/(code+'.dxf')
    doc.saveas(file)
    chk=ezdxf.readfile(file)
    assert not chk.audit().errors and chk.units==units.MM
    model=chk.modelspace()
    outlines=list(model.query('LWPOLYLINE'));assert len(outlines)==1 and outlines[0].closed
    holes=list(model.query('CIRCLE'))
    assert len(holes)==len(holes2)+(10 if code=='R01-V'else 0)
    for h,e in zip(holes2,holes[-len(holes2):]):
        assert np.linalg.norm(np.array(e.dxf.center)[:2]-h.p[:2])<.00001
        assert abs(e.dxf.radius*2.-h.diameter)<.00001
        assert e.dxf.layer==('TAP_M3_BOTH_D12'if code=='CA7'else 'TAP_M'+str(h.tap)if h.tap else'THRU')
    line=outlines[0].get_points('xyb')
    x,y=np.ptp(np.array(line)[:,:2],axis=0)
    bulges=[e for e in line if e[-1]>0];assert len(bulges)==4
    radius=float(line[2][0]-line[1][0])
    area=x*y-(4.-math.pi)*radius**2-sum(math.pi*e.dxf.radius**2 for e in holes)
    z=np.ptp(bbox(p.raw),axis=0)[2]
    vol=props(p.solid)[0]
    if code=='CA7':area+=sum(math.pi*e.dxf.radius**2*(1.-24./z)for e in holes)
    assert abs(area*z-vol)<.001,(code,x,y,z,vol,area*z)
    return [file.name,len(holes),round(area,4),round(z,3),round(vol,4),round(area*z-vol,6)]
def export_stock(panels):
    seq=[];profiles=[];stock=[]
    for f in panels:
        for key,p in f.stock.items():
            seq.append(export_step([(key,p.solid,p.color)],L/(key+'.step')))
            s=bbox(p.solid)
            stock.append([key,p.desc,sum(r.code==key for r in f.contents.values()),p.material,
                         *np.diff(s,axis=0)[0].round(4),round(props(p.solid)[0],3)])
            if key in ('CP01','CP02','R01-V','CA1','CA2','CA4','CA5','CA6','CA7'):profiles.append(dxf(p))
    write('Fabricate.csv','件号 名称 数量 材料 X_mm Y_mm Z_mm 体积_mm3',stock)
    write('Profiles.csv','dxf holes area_mm2 depth_mm step_mm3 diff_mm3',profiles)
    return seq
def tables(panels):
    write('Panel-Holes.csv','板号 序号 安装对象 U_mm V_mm 孔或底孔_mm 牙型',[r for p in panels for r in p.holes])
    write('Panel-Screws.csv','板号 编号 入口 U_mm V_mm 规格 对边_mm 夹持_mm 名义旋入_mm 至背面_mm 状态 装法',[r for p in panels for r in p.screws])
    write_din()
    cuts=[]
    for n,(u,w,v,ds)in RAILS.items():
        cuts.append([n,'NS 35/7.5','U',u,v,w-u,' '.join(map(fmt,ds)),'4.5','底面定尺通孔'])
    for n,(d,u,v,l,note)in DUCTS.items():
        cuts.append([n,'CD '+str(duct_width(n))+'×60',d,u-l/2 if d=='U'else u,v-l/2 if d=='V'else v,l,
                     ' '.join(map(fmt,dpts(l))),'4.5','底槽。先核实物冲孔与盖口。'+note])
    write('Linear.csv','件号 型材 方向 起点U_mm 起点V_mm 长度_mm 从起端量孔位_mm 设计通孔_mm 安装',cuts)
    write('Panel-Items.csv','面板 位号 图号或代号 类型 U_min U_max V_min V_max N_min N_max',
          [[p.k,a.id,a.code,a.model,*[round(d,4)for d in [b[0],c[0],-c[1],-b[1],b[2],c[2]]]]
            for p in panels for a in p.contents.values()for b,c in [bbox(a.shape)]])
def make():
    silent();DEST.mkdir(exist_ok=True,parents=True)
    f=front();g=air_panel();rest=rack_rest()
    log={};tools=[];factories=[]
    for p,items in [(f,rest),(g,[])]:
        entry=collisions(p,items)
        r,c=access(p,items);tools.extend(r);entry.update(cover_pull=c)
        entry.update(screws=len(p.screws),spindle_paths=len(r),
                     occupied=sum(bool(a[6]or a[7])for a in r),holes=len(p.holes),
                     origin=TRANS[p.k][:3,3].tolist(),transform=TRANS[p.k].round(6).tolist())
        log[p.k]=entry
        print(p.k,len(p.holes),'panel holes',len(r),'screws',entry['occupied'],'restricted after fit',flush=True)
    if 'quick'in sys.argv:return
    tables([f,g])
    write('Access.csv','面板 螺钉 插入面 对边 刀杆半径 头部半径 拔出挡件 刀杆75挡件 紧固顺序',tools)
    seq=export_stock([f,g])
    k=f.world()+[(n,move(s,TRANS[f.k]),c)for n,s,c in rest];m=g.world()
    assert bbox(group([s for _,s,_ in k]))[1,1]<bbox(group([s for _,s,_ in m]))[0,1]
    for name,data in [('A350-DC',k),('A350-Air',m)]:
        seq.append(export_step(data,DEST/(name+'.step')))
        print(seq[-1],flush=True)
    write('StepReadback.csv','file items solids CAD_mm3 STEP_mm3 BREP',seq)
    (DEST/'Geometry.json').write_text(json.dumps(log,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':make()
