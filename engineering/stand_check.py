"""Nominal assembly, tool and fit checks on the independently exported units."""
from .stand import *
import hashlib
from OCP.BRepTools import BRepTools
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Shape
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from a350.bench import tails

UNITS={
 'W30':('wiring/Cell/Bench/A350-Bench.step',22),
 'DC':('wiring/Cabinet/A350-DC.step',952),
 'Air':('wiring/Cabinet/A350-Air.step',126),
 'Tubes':('wiring/Cabinet/A350-Tubing.step',22),
 'Field':('wiring/Cabinet/A350-Field.step',8),
 'Dress':('wiring/Cell/A350-Dress.step',29),
 'Arm':('mechanical/A350-Station.step',462)}
def readunit(key,cache=False):
    file,n=UNITS[key];f=ROOT/file
    sha=hashlib.sha256(f.read_bytes()).hexdigest()
    c=ROOT/'build'/'stand'/(sha+'.brep')
    if cache and c.is_file():
        q=TopoDS_Shape();assert BRepTools.Read_s(q,str(c),BRep_Builder())
    else:
        q=read_step(f,one=False)
        c.parent.mkdir(parents=True,exist_ok=True)
        if cache:BRepTools.Write_s(q,str(c))
    shapes=list(sub(q))
    assert len(shapes)==n,(key,len(shapes),n)
    if key=='W30':
        assert np.allclose(bbox(shapes[0]),[[-600,-330,-98],[600,630,-86]])
        for a,(x,y)in zip(shapes[5:17],BOLT):assert np.allclose(bbox(a).mean(axis=0)[:2],(x,y))
        names=['G-'+k for k in PASS]+['S8-%02d'%(j+1)for j in range(12)]+['Through-'+k for k,*_in_t in tails()]
        return dict(zip(names,shapes[1:],strict=True))
    if key in ('Tubes','Field'):
        with (ROOT/'wiring/Cabinet/TubeGeometry.csv').open(encoding='utf-8-sig')as f:idx=[r[0]for r in list(csv.reader(f))[1:]if r[0].startswith('HA-')==(key=='Field')]
        assert len(idx)==len(shapes)
        return dict(zip(idx,shapes,strict=True))
    if key in ('DC','Air'):
        panel='CP01'if key=='DC'else'CP02'
        with (ROOT/'wiring/Cabinet/Panel-Items.csv').open(encoding='utf-8-sig')as f:rows=[r for r in csv.reader(f)if r[0]==panel]
        names=[]
        for row,shape in zip(rows,shapes):
            u,U,v,V,n,N=map(float,row[4:])
            c=np.array([xyz(panel,u,v,n),xyz(panel,U,V,N)])
            assert np.allclose(np.sort(c,axis=0),bbox(shape),atol=.0001),(row,bbox(shape))
            names.append(panel+'/'+row[1])
        assert len(rows)==(153 if key=='DC'else 126)
        return {(names[i]if i<len(names)else f'Patch/{i+1-len(names)}'):s for i,s in enumerate(shapes)}
    return {f'{key}-{i+1}':s for i,s in enumerate(shapes)}
def nearest_distance(a,b):
    d=BRepExtrema_DistShapeShape(a,b)
    if not d.IsDone():raise ValueError('distance')
    return float(d.Value())
def overlap(a,b):
    return np.minimum(a[1],b[1])-np.maximum(a[0],b[0])
class Witness:
    def __init__(self,parts):
        self.all={};self.unit={};self.bb={}
        self.stats=Counter();self.errors=[]
        for a in parts:self.add(a.name,a.kind,a.shape,a.extent)
    def add(self,k,src,shape,extent=None):
        assert k not in self.all
        self.all[k]=shape;self.unit[k]=src
        self.bb[k]=bbox(shape)if extent is None else extent
    def inspect(self,id,shape,keys,group='static',extent=None):
        b=bbox(shape)if extent is None else extent
        issues=[]
        for i in keys:
            if i==id:continue
            if np.any(overlap(b,self.bb[i])<1e-5):continue
            self.stats[(group,self.unit[i])]+=1
            t=op(BRepAlgoAPI_Common,shape,self.all[i])
            v=abs(props(t)[0])
            if v>.001:issues.append((group,id,i,round(v,4)))
        return issues
    def static(self,cache=False):
        stand=list(self.all)
        for i,k in enumerate(stand):
            self.errors+=self.inspect(k,self.all[k],stand[:i],'stand',self.bb[k])
        print('F vs F',sum(self.stats.values()),self.errors,flush=True)
        for key in UNITS:
            items=readunit(key,cache)
            for k,p in items.items():self.add(k,key,p)
            n=len(self.errors)
            for k in stand:self.errors+=self.inspect(k,self.all[k],items,key,self.bb[k])
            print(key,len(items),sum(self.stats.values()),self.errors[n:],flush=True)


    def access(self):
        rows=[]
        def inspect(k,a,d,L,char,ignore,remove):
            parts=[n for n in self.all if n not in ignore]
            issues=self.inspect(k,move(cyl(d/2,0,L),a),parts,'tool')
            bad=[e for e in issues if self.unit[e[2]]not in remove and not (k=='CP02-5-H' and e[2]=='CP02/TE')]
            self.errors+=bad
            rows.append([k,char,*np.round(a[:3,3],3),*np.rint(a[:3,2]).astype(int),d,L,' '.join(e[2]for e in issues),'干涉'if bad else '前置拆除'if issues else'通过'])
        for i,(x,y)in enumerate(CLAMP,1):
            k=f'T{i:02d}'
            own={k+j for j in ('-bolt','-upper','-nut','-lower')}
            inspect(k+'-A',offset(x,y,-86),26.,125,'套筒 13 / 顶面',own,set())
            inspect(k+'-B',offset(x,y,-138)@rx(180),26.,125,'套筒 13 / 底面',own,set())
        for i,(x,y)in enumerate(ANCHOR,1):
            inspect(f'G{i:02d}',offset(x,y,-888),40.,415,'现场锚固预留',set(),{'Air','DC','Tubes','Field'})
        for p in TRANS:
            for i,(u,v)in enumerate(mount(p),1):
                k=f'{p}-{i}';A=TRANS[p]@offset(u,-v)
                own={k+'-bolt',k+'-face'}
                inspect(k+'-W',A,12.4 if k=='CP01-7'else 18.4,27,'撤垫圈',own,{'Tubes','Field'})
                inspect(k+'-H',A,10.4,130,'内六角 5 / 进刀',own,{'Tubes','Field'})
        for i,(x,y)in enumerate(BOLT,1):
            k=f'S8-{i:02d}'
            inspect(k,offset(x,y,-98)@rx(180),14.5,120,'内六角 6 / W21 柱', {k},{'DC','Air','Tubes','Field'})
        for j in rows:
            if j[-2]:print('Access',j[0],j[-2:],flush=True)
        return rows

    def travel(self):
        dirs={'DC':(0,-550,0),'Air':(-530,0,0),'top':(0,0,200)}
        records=[]
        for src,shift in dirs.items():
            nn=0;issues=[]
            exclude={'Tubes','Field',src}
            prefix='CP01-'if src=='DC'else'CP02-'
            if src=='top':exclude.update({'clamp','DC','Air','panel','Arm','Dress','W30','guide','liner','guide-screw'})
            wall=[k for k,typ in self.unit.items()if typ not in exclude and not (typ=='panel'and k.startswith(prefix))]
            guard=np.asarray([self.bb[k] for k in wall])
            nearest=(float('inf'),'','')
            for name,typ in self.unit.items():
                if typ!=src:continue
                lo,hi=self.bb[name];lo=lo+np.minimum(shift,0);hi=hi+np.maximum(shift,0)
                gap=np.maximum(lo-guard[:,1],guard[:,0]-hi)
                dist=np.linalg.norm(np.maximum(gap,0.),axis=1)
                for idx in np.flatnonzero(dist<1e-5):
                    if wall[idx].endswith('-post')and self.unit[wall[idx]]=='boss'and np.max(gap[idx])>=-1e-5:continue
                    if src=='top'and np.max(gap[idx])>=-1e-5:continue
                    nn+=1
                    obj=box(lo[0],hi[0],lo[1],hi[1],lo[2],hi[2])
                    issues+=self.inspect(name,obj,[wall[idx]],'removal')
                if src!='top':
                    envelope=None
                    for ix in np.flatnonzero(dist<min(10.,nearest[0])):
                        if self.unit[wall[ix]]=='boss'and wall[ix].startswith(prefix):continue
                        if envelope is None:envelope=box(lo[0],hi[0],lo[1],hi[1],lo[2],hi[2])
                        near=nearest_distance(envelope,self.all[wall[ix]])
                        nearest=min(nearest,(near,name,wall[ix]))
                else:
                    # Exclude mating steel only; do not infer a general gap.
                    nearest=(0.,'W30-F','座面')
            print('Sweep',src,nn,len(issues),issues[:3],nearest,flush=True)
            self.errors+=issues
            records.append([src,sum(t==src for t in self.unit.values()),*shift,nn,len(issues),round(float(nearest[0]),4),*nearest[1:]])
        return records



def weld_sites(w,p):
    members=[r.name for r in p if r.kind in {'SHS','plate','boss'}]
    con=defaultdict(set);rows=[]
    for i,j in itertools.combinations(members,2):
        d=overlap(w.bb[i],w.bb[j])
        if d.min()<-1e-5 or np.count_nonzero(abs(d)<1e-5)!=1: continue
        a=int(np.argmin(d));sign=1 if w.bb[i][0,a]<w.bb[j][0,a]else -1
        delta=np.eye(3)[a]*sign*.02
        common=op(BRepAlgoAPI_Common,move(w.all[i],offset(*delta)),w.all[j])
        v,c=props(common)
        if v<.02:continue
        con[i].add(j);con[j].add(i)
        rows.append([f'J{len(rows)+1:03}',i,j,'XYZ'[a],*np.round(c-delta/2,2),round(v/.02,2),'接触定位 / 焊接详图待确认'])
    for i in members:assert con[i],i
    active=set(members[:1])
    for n in range(len(members)):active=active.union(*(con[i]for i in active))
    assert active==set(members),set(members)-active
    for r in p:
        if r.kind=='boss' or r.part.code in ('F10','F13'):assert len(con[r.name])==1,(r.name,con[r.name])
        if r.part.code in ('F11','F12','F14','F17','F18'):assert len(con[r.name])>=2,(r.name,con[r.name])
    print('Weldable bodies',len(members),'contact patches',len(rows),flush=True)
    return rows
def vents(w,p):
    out=[]
    for r in p:
        if r.kind!='SHS':continue
        for h in r.part.holes:
            if h.diameter!=6:continue
            pos=(r.A@np.r_[h.p,1.])[:3];n=np.rint(r.A[:3,:3]@h.normal).astype(int)
            a=move(cyl(2.92,-10,8),r.A@offset(*h.p)@rx(180))
            issues=w.inspect(r.name+'-vent',a,w.all,'vent')
            w.errors+=issues
            out.append([r.name,h.p[0],*np.round(pos,3),*n,'通过'if not issues else str(issues)])
    assert len(out)==44
    return out
def datum(w,p):
    anchors=[]
    for r in p:
        if r.part.code=='F10':
            anchors.extend(tuple(np.round((r.A@np.r_[h.p,1.])[:2],3))for h in r.part.holes)
    assert sorted(anchors)==sorted(ANCHOR)
    with (ROOT/'wiring/Cabinet/Panel-Holes.csv').open(encoding='utf-8-sig')as stream:
        fixture={r[0]+'-'+r[2].split('-')[1]:r for r in csv.reader(stream) if r[2].startswith('FRAME-')}
    assert len(fixture)==16
    data=[]
    for k,r in fixture.items():
        u,v,d=map(float,r[3:6]);assert d==8.5
        pp=r[0]
        for suffix,t in [('post',-12),('face',.8)]:
            point=xyz(pp,u,v,t)
            assert np.allclose(point,w.bb[k+'-'+suffix].mean(axis=0))
        data.append([k,pp,r[2],u,v,*xyz(pp,u,v,-6).round(3),'FW6N'if k=='CP01-7'else'FW6','M6×16',8.4,3.6])
    for i,(x,y)in enumerate(CLAMP,1):
        assert np.allclose(w.bb[f'T{i:02}-sleeve'].mean(axis=0),[x,y,-118])
        assert np.allclose(w.bb[f'T{i:02}-bolt'],[[x-6.5,y-13/math.sqrt(3),-145.3],[x+6.5,y+13/math.sqrt(3),-75]])
    return data
def check(p=None,cache=False):
    if p is None:p=build()
    w=Witness(p);w.static(cache)
    ops=w.access();paths=w.travel()
    holes=vents(w,p);boss=datum(w,p);patches=weld_sites(w,p)
    assert all(row[6]==0 and (row[0]=='top'or row[7]>=4)for row in paths)
    assert not w.errors,w.errors
    writecsv(DEST/'Service.csv','编号 工序 X Y Z 方向X 方向Y 方向Z 检查外径_mm 轴向_mm 在位阻挡 结果'.split(),ops)
    writecsv(DEST/'Extract.csv','assemblage bodies DX DY DZ pass2 interferences envelope_gap_mm moving fixed'.split(),paths)
    writecsv(DEST/'Vents.csv','方管 从起点量_mm X Y Z 方向X 方向Y 方向Z 排气孔口'.split(),holes)
    writecsv(DEST/'Seats.csv','编号 背板 孔号 U V 座面X 座面Y 座面Z 垫圈 螺钉 旋入_mm 底余_mm'.split(),boss)
    writecsv(DEST/'Interfaces.csv','接触编号 零件A 零件B 轴向 X Y Z 投影面积估计_mm2 说明'.split(),patches)
    summary=dict(units={u:{'input':path,'solids':n,'sha256':hashlib.sha256((ROOT/path).read_bytes()).hexdigest()}for u,(path,n)in UNITS.items()},
            bench_omitted=['W30'],stand_solids=len(p),federated_solids=len(w.all),
            tools=len(ops),needs_prior_removal=sum(1 for a in ops if a[-2]),vents=len(holes),contacts=len(patches),
            exact_pairs=sum(w.stats.values()),static_pairs=sum(n for (s,k),n in w.stats.items()if s not in ('vent','removal','tool')),
            intersections_over_0_001_mm3=w.errors,operations={s+'/'+k:n for (s,k),n in sorted(w.stats.items())})
    (DEST/'Check.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    print({k:n for k,n in summary.items()if k not in ('units','operations')})
    return w
if __name__=='__main__':
    import sys
    check(cache='--cache'in sys.argv)
