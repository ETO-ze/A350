"""Parametric tubing fixture expressed in CP02 front coordinates.

Model circular bends, tangency at push-in sockets and fixed support points.
Stationary envelopes. No claim about the shape a free PU tube takes.
"""
from .cabinet_runs import *
from scipy.spatial import cKDTree
from itertools import combinations
def norm(a):return float(np.linalg.norm(a))
def unit(d):return d/norm(d)
DIR={k:np.array(p,float) for k,p in {'U':(0,-1,0),'D':(0,1,0),'L':(-1,0,0),'R':(1,0,0),'F':(0,0,1)}.items()}
def endpoints():
    d={}
    def pin(k,p,t,l,diam,owner):d[k]=(np.array(p)+l*DIR[t],DIR[t],diam,owner)
    for k,u,v,n,t,l,D,code in nipples():
        if code in ('2307','3568'):continue
        od={'186095':4,'186096':6,'186100':8}[code.split('+')[-1]]
        pin(k,(u,v,n+(1.5 if k.startswith('MAN')else 0)),t,l,od,'PORT-'+k)
    for tag,(x,y)in FILTER.items():
        pin(tag+'.IN',(x+53.9,y,20.),'R',0,4,tag)
        pin(tag+'.OUT',(x,y,20.),'L',0,4,tag)
    for tag,(x,y,od)in TEES.items():
        t={'TL':'DRU','TU':'DRU','TV3':'LRD','TV4':'LRD','TE':'LUR'}[tag]
        for key,o in zip(['IN','A','B'],t):pin(tag+'.'+key,(x,y,TEE_N[tag]),o,tee_end(od),od,tag)
    return d
EP=endpoints()
def physical_air():
    out=[]
    for k,a,b,s,z,t in AIR:
        if k in ('AV3A','AV4A'):
            f='FL'+k[2]
            out.extend([[k,a,f+'.OUT',s,'过滤器净端至喷射器'],[k[:3]+'F',f+'.IN',b,s,'三通支路到滤器脏端']])
        else:out.append([k,a,b,s,z])
    count=Counter(e for row in out for e in row[1:3])
    assert max(count.values())==1 and all(count[p]==1 for p in EP)
    assert len(out)==37
    return {k:(a,b,s,z)for k,a,b,s,z in out}
HOSE=physical_air()
def corners():
    yield 'AA05',[(158.5,69,88),(199.,178,88),(233,178,88),(233,178,15)]
    yield 'AA06',[(135.5,69,110),(155.5,126,110),(155.5,126,10.55)]
    yield 'AA07',[(112.5,69,94),(112.5,185,94),(155.5,268,94),(155.5,268,10.55)]
    yield 'AA08',[(89.5,69,92),(89.5,348,92),(155.5,399,92),(155.5,399,10.55)]
    yield 'AP1A',[(166.7,267,10.55),(260,267,9),(300,267,15)]
    yield 'AP1B',[]
    yield 'AP2A',[(144.2,286,10.55),(144.2,286,54),(380,286,54),(380,286,15)]
    yield 'AP2B',[]
    yield 'AE1',[(144.2,574,10.55),(144.2,574,TEE_N['TE'])]
    yield 'AE3',[(241,502,TEE_N['TE']),(224,313,TEE_N['TE']),(268,237,TEE_N['TE']),(268,237,20)]
    yield 'AE4',[(345,574,TEE_N['TE']),(345,424,TEE_N['TE']),(268,424,TEE_N['TE']),(268,424,20)]
    for j,y in [(3,330),(4,517)]:
        yield 'AV'+str(j)+'A',[]
        yield 'AV'+str(j)+'F',[]
        yield 'AV'+str(j)+'B',[(420,y+(96 if j==3 else 74),20),(420,y+(96 if j==3 else 74),62),(215,y+(109 if j==3 else 74),62),(215,y+(109 if j==3 else 74),15)]
    for i,(k,x,v)in enumerate([('AH5',144.2,407.),('AHLOCK',345.,192.),('AHUNLOCK',428.,192.),('AH3',466.,330.),('AH4',477.,517.)]):
        # Circular cross section at the P0 split. Leave the electrical
        # conductors in the remaining area of the existing 23 mm sleeve.
        a,b,s,z=HOSE[k];p=EP[a][0]
        n=191.+4.5*i
        yield k,[(x,v,p[2]),(x,v,n),(x,-26.,n),(636.,-26.,n),(636.,34.,n),(697.,34.,n)]
def p0(k,w):
    n=w[-1][2]
    xyz0=TAIL['P0'][:3];q=xy('CP02',xyz0)
    assert np.allclose(q,[697.,-24.,200.])
    q[2]=n
    assert abs(n-200.)+2<=11.5
    return q
def arcs(name,raw,R):
    pts=np.array(raw,float);v=np.diff(pts,axis=0)
    units=np.array([unit(d)for d in v])
    out=[];L=0.;points=[pts[0]];prev=pts[0];rmin=999
    for i,B in enumerate(pts[1:],1):
        a=units[i-1];end=i==len(pts)-1
        if end:A=B
        else:
            b=units[i];angle=math.acos(np.clip(a@b,-1,1))
            assert angle>1.e-5 and angle<math.pi-.000001,(name,i,angle)
            step=R*math.tan(angle/2.)
            A=B-step*a;C=B+step*b
        h=(A-prev)@a
        if h<.01:raise ValueError((name,i,round(h,3),A,prev))
        out.append((prev,A));L+=h
        points.extend(np.linspace(prev,A,int(math.ceil(h/.45))+1)[1:])
        if not end:
            t=unit(b-a*(b@a))
            center=A+R*t
            def vec(w):return center-R*t*math.cos(w)+R*a*math.sin(w)
            assert norm(C-vec(angle))<1.e-5
            out.append((A,vec(.5*angle),C))
            prev=C;L+=R*angle;rmin=R
            points.extend([vec(w)for w in np.linspace(0,angle,math.ceil(R*angle/.45)+1)[1:]])
    return out,float(L),rmin,np.array(points)
def ends(k,route):
    a,b,s,z=HOSE[k];p,t,d,_=EP[a]
    assert int(s)==d,(k,d,s)
    if k.startswith('AH'):
        q=p0(k,route);u=DIR['D']
    else:
        q,u,dd,_=EP[b];assert dd==d
    return a,b,d,p,t,q,u
@dataclass
class PathData:
    key:str
    diam:int
    cps:list
    curve:list
    L:float
    least:float
    points:np.ndarray
    straight:float
    def world(self):
        return [tuple(airpoint(*x)for x in p)for p in self.curve]
def hoses():
    h={}
    for k,w in corners():
        a,b,d,p,t,q,u=ends(k,w)
        raw=[p,*w,q]
        assert np.allclose(unit(raw[1]-p),t)and np.allclose(unit(raw[-2]-q),u),(k,p,q,t,u)
        r=17.5 if d==4 else 27.
        c,l,m,x=arcs(k,raw,r)
        gap=norm(p-q)if len(c)==1 else min(norm(c[0][1]-p),norm(c[-1][0]-q))
        h[k]=PathData(k,d,raw,c,l,m,x,gap)
    assert len(h)==22
    return h
def boxes():
    out={}
    for panel,tag,t,kind,*v in read(DEST/'Panel-Items.csv'):
        if panel!='CP02':continue
        x=np.array(v,float).reshape(3,2)
        out[tag]=x
    return out
def screen(h,cutoff=2.):
    Q={k:cKDTree(g.points)for k,g in h.items()}
    items=boxes()
    data=[]
    for k,w in h.items():
        p=w.points
        skip=[EP[e][3]for e in HOSE[k][:2]if e in EP]if k in HOSE else ['PLUG-'+k[3:]]
        if w.straight<9:print('short',k,round(w.straight,3))
        for tag,v in items.items():
            if tag in skip:continue
            x=np.maximum(v[:,0]-p,p-v[:,1])
            d=np.linalg.norm(np.maximum(x,0),axis=1)
            i=d.argmin();g=d[i]-w.diam/2
            if g<cutoff:data.append((k,tag,round(g,2),p[i].round(1).tolist()))
        for n,z in h.items():
            if n<=k:continue
            d,_=Q[n].query(p,distance_upper_bound=12.)
            i=d.argmin();g=d[i]-(w.diam+z.diam)*.5
            if g<cutoff:data.append((k,n,round(g,2),p[i].round(1).tolist()))
    return data
def tube_color(k):
    if k.startswith('HA-'):return '25272B'if k.startswith('HA-V')else '536071'
    if k.startswith(('AV3','AH3')):return '8DABB5'
    if k.startswith(('AV4','AH4')):return '536573'
    if k.startswith('AP1')or k=='AHLOCK':return 'E4A62B'
    if k.startswith('AP2')or k=='AHUNLOCK':return 'BB273C'
    if k=='AH5':return '388ECC'
    return '3B688F'if k.startswith('AA')else '347C79'
def check_sweeps(h):
    from .geometry import sub,props,bbox,BRepAlgoAPI_Common,op,valid
    from .export import export_step
    from .projection import read_step
    from .loom_cad import bend_solid
    items=[];shapes=[]
    for k,p in h.items():
        s=bend_solid(p.world(),p.diam*.5)
        V=props(s)[0]
        assert abs(V-p.L*math.pi*(p.diam/2)**2)<.005,(k,V)
        shapes.append((k,s,tube_color(k)))
    fixture=['A350-DC','A350-Air','A350-Bench']
    for f in fixture:
        src=(CE/'Bench'if f.endswith('Bench')else DEST)/(f+'.step')
        stock=list(sub(read_step(src,one=False)))
        items.extend((f+' #'+str(i),s)for i,s in enumerate(stock))
    shared=0
    rows=[];calls=0;hits=[]
    for i,(n,s,col)in enumerate(shapes):
        b=np.array([bbox(a)for k,a in items])if i==0 else b
        lo,hi=bbox(s)
        # Tangencies matter only if the volumes intersect. Include mating
        # envelopes. All cuts end at the face of the socket, before insertion.
        idx=np.flatnonzero((np.minimum(hi,b[:,1])-np.maximum(lo,b[:,0])).min(axis=1)>1.e-5)
        for j in idx:
            other,a=items[j]
            inter=op(BRepAlgoAPI_Common,s,a)
            v=abs(props(inter)[0])if any(True for _ in sub(inter))else 0.
            if v>1.e-4:hits.append((n,other,round(v,4)))
            calls+=1
            if other in h:shared+=1
        w=h[n]
        rows.append([n,w.diam,round(w.L,3),w.least,round(w.straight,3),len(idx),round(props(s)[0],3),col])
        items.append((n,s))
        b=np.concatenate([b,[np.array([lo,hi])]])
    print('pipe envelopes',len(h),'exact',calls,'pairs',shared,'hits',hits,flush=True)
    assert not hits
    seq=export_step([x for x in shapes if x[0] in HOSE],DEST/'A350-Tubing.step')
    fields=export_step([x for x in shapes if x[0] not in HOSE],DEST/'A350-Field.step')
    write('TubeReadback.csv','file items solids CAD_mm3 STEP_mm3 BREP',[seq,fields])
    write('TubeGeometry.csv','id OD_mm axis_mm minR_mm end_straight_mm common_checks solid_mm3 colour',rows)
    records=[]
    for k,w in h.items():
        for i,arc in enumerate(w.curve,1):
            for j,p in enumerate(arc):
                records.append([k,i,'arc'if len(arc)==3 else'line',j+1,*[round(v,4)for v in (*p,*airpoint(*p))]])
    write('TubePath.csv','id segment type point U_mm V_mm N_mm X_mm Y_mm Z_mm',records)
    (DEST/'TubeCheck.json').write_text(json.dumps(dict(inputs=fixture,obstructions=len(items)-len(h),solids=len(h),exact=calls,
        tube_pairs_exact=shared,hits=hits,endpoint='socket face or gland, HA ends at C81 outer slot',coordinate='world mm, shares A350-Station base'),indent=2)+'\n',
        encoding='utf8',newline='\n')
    print(seq,fields)
def save_air(h,lengths):
    tubes=[]
    for k,(a,b,s,z)in HOSE.items():
        if k.startswith(('EX','AA0'))and k not in h:
            c='排气留空'if k.startswith('EX')else'供气站配作'
            tubes.append([k,a,b,s,'—','—','—','—',c,z]);continue
        d=int(s)
        spec='PUN-H-'+('4×0.75'if d==4 else'6×1')
        if k.startswith('AT'):
            data=BASE[k];r=next(t for t in read(CE/'ToolTubes.csv')if t[0]==k)
            desk=float(r[3]);F=0.;R=float(r[4]);prep=int(data[7]);stock=int(data[8])
            note='夹具内配作，复核接头插深和夹持间隙'
        else:
            q=h[k];R=q.least
            assert R>={4:16.,6:26.}[d] and q.straight>=10,(k,q)
            desk,tail=(float(BASE[k][5]),TAIL['P0'][3])if k.startswith('AH')else(0.,0.)
            F=q.L+tail
            prep=120+ceil5(.04*F)if desk else 45 if d==4 else 50
            stock=ceil5(F+desk+prep)
            note='经 P0 到主盘，一根到底'if desk else'实测两端插深后修整'
            if q.least==999:note='直段，两端与管件一起预装'
        lengths[k]=[k,a,b,1,spec,round(desk,2),round(F,2),prep,stock,'毛坯',note,z]
        tubes.append([k,a,b,s,round(desk,2),round(F,2),'直'if R==999 else fmt(R),stock,note,z])
    write('TubeList.csv','管号 口A 口B OD_mm 臂上或工具_mm 柜侧含穿台_mm 半径_mm 毛坯_mm 备料 用途',tubes)
    # Gas volume for occupied lines, before allowing for sockets and valves.
    # Estimate only. The tool changer and its passages are not part of AH.
    data=[]
    for k,r in lengths.items():
        if k not in HOSE:continue
        od=int(HOSE[k][2]);bore=2.6 if od==4 else 4.
        data.append([k,od,bore,round(r[5]+r[6],2),r[8],round((r[5]+r[6])*math.pi*bore*bore/4000,3)])
    write('Volumes.csv','管号 OD_mm ID_mm 轴线_mm 毛坯_mm 轴线段容积_mL',data)
    assert len(data)==25
    write('Cut.csv','下料号 起点 终点 根或芯数 规格 上部_mm 柜侧含穿台_mm 预留_mm 备料每根_mm 形式 说明 备注',lengths.values())
    assert not set(BASE)-set(lengths)
    issued=Counter(r[4]for r in read(DEST/'WireList.csv')if r[1]!='EQ')
    assert set(issued)|set(HOSE)&set(lengths)==set(lengths)
    for n,v in issued.items():
        k=lengths[n]
        if n.startswith('HA-'):assert v==2 and k[3]==3
        if n.startswith('48-'):assert v==int(k[3])==2
        if n.startswith(('EM','SL','D1','D2')):assert v==int(k[3])
    return tubes
def cabinet_tags():
    from .tags import print_tags
    conductors=read('wiring/Conductors.csv')
    can={r[2]:r[0]for r in conductors if r[0].startswith('C0')}
    endpoints=[(r[0],r[2],r[8],'E','')for r in conductors if r[2]not in can]
    endpoints.extend((n,a,b,'E',can.get(a,''))for n,g,a,b,c,*_ in WIRES)
    endpoints.extend((k,a,b,'P','')for k,(a,b,_,_)in HOSE.items()if not k.startswith('EX'))
    assert len(endpoints)==len(set(r[0]for r in endpoints))==261
    assert Counter(i[4]for i in endpoints if i[4])==Counter(can.values())
    print_tags(DEST,'A350-Cabinet-Tags.pdf',endpoints,'CP','柜装版线标')
def make():
    h=hoses();x=screen(h|cables(),.45)
    assert not x,x
    L=save_electrical()
    tubes=save_air(h,L);cabinet_tags()
    print('links',len(WIRES),'pneumatic',len(tubes),'items',len(L),'curves',len(h),flush=True)
    import sys
    if 'tables'not in sys.argv:check_sweeps(h|cables())
def field_paths():
    # From gland face to exit slot of the upper slotted duct. A separate
    # breakout in C81 goes to the X51 terminal pair and protective interface.
    for k,(x,b,_)in VALVES.items():
        j=digits(k)-1
        u=35.-8.*j;v=b-35.9
        n=ENTRY_N[k]
        yield k,5.1,25.,[(x-16.,v,12.),(x-16.,v-24.,12.),(u,v-64.,12.),
            (u,90.,12.),(u,90.,n),(u,-25.,n),(585.,-25.,n),(585.,29.,n)]
    for k,(x,y)in PRESS.items():
        n=ENTRY_N[k]
        if not k.startswith('PS6'):
            j=digits(k)
            v=-35.+11.*j
            pts=[(x,y-63.,66.5),(x,v,66.5),(420.,v,66.5),(522.,v,n),(585.,v,n),(585.,29.,n)]
        else:
            u=438. if k=='PS6A'else 450.
            v=y-76.
            pts=[(x+15.,v,66.),(279.,v,66.),(393.,v,n),(u,v,n),(u,-27.,n),(585.,-27.,n),(585.,29.,n)]
        yield k,7.,33.,pts
def cables():
    h={}
    for k,d,r,pts in field_paths():
        key='HA-'+k
        a,l,m,x=arcs(key,pts,r)
        gap=norm(a[0][1]-a[0][0])
        h[key]=PathData(key,d,pts,a,l,m,x,gap)
        assert np.allclose(airpoint(*pts[-1]),xyz('CP01',*PORT[key][0]))
    return h
if __name__=='__main__':make()
