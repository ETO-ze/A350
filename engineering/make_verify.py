"""Independent CAD readback for the Drive make catalog. No machine operations."""
import json, math, csv, sys
from collections import Counter
from pathlib import Path
import numpy as np
from .make_data import *
from .holes import verify
from .projection import read_step,props,bbox,sub
from .qc_request import write,sha

def planar(k,p,folder):
    """Both datum plates. Look from +Z even on back operations. No mirroring."""
    import ezdxf
    from ezdxf import units
    file=folder/(k+'-XY.dxf')
    doc=ezdxf.new('R2010',units=units.MM)
    a=doc.modelspace()
    def layer(n,c):
        if n not in doc.layers:doc.layers.add(n,color=c)
        return {'layer':n}
    (x,y,z),(X,Y,Z)=p.limits
    r=16.;v=math.tan(math.pi/8)
    poly=[(x+r,y,0),(X-r,y,v),(X,y+r,0),(X,Y-r,v),(X-r,Y,0),(x+r,Y,v),(x,Y-r,0),(x,y+r,v)]
    a.add_lwpolyline(poly,format='xyb',close=True,dxfattribs=layer('EDGE',7))
    holes=[]
    def circ(h,l,d,c):
        u,b=map(float,h.position[:2])
        a.add_circle((u,b),d/2,dxfattribs=layer(l,c))
        holes.append([h.id,l,u,b,d])
    for h in p.bores:
        back=h.face=='-Z'
        if h.kind=='盲':
            assert back and h.tap=='M4'and h.depth==8 and h.d==3.3
            circ(h,'BACK_M4_BLIND_D8',1.*h.d,1)
        elif h.tap:circ(h,'TAP_'+h.tap+'_THRU',h.d,5)
        else:circ(h,'THRU',h.d,3)
        if h.cb:
            assert back and h.cd==4.4 and h.cb==8.5
            circ(h,'BACK_CB8P5_D4P4',h.cb,1)
    doc.saveas(file)
    saved=ezdxf.readfile(file)
    assert saved.units==units.MM and not saved.audit().has_errors
    edge,=saved.modelspace().query('LWPOLYLINE')
    assert edge.closed and edge.dxf.layer=='EDGE'and np.allclose(edge.get_points('xyb'),poly)
    circles=list(saved.modelspace().query('CIRCLE'))
    assert len(circles)==len(holes)
    volume=((X-x)*(Y-y)-(4.-math.pi)*r**2)*(Z-z)
    for row,c in zip(holes,circles,strict=True):
        i,l,u,b,d=row
        assert l==c.dxf.layer and max(abs(np.array([u,b,d])-np.array([c.dxf.center.x,c.dxf.center.y,2*c.dxf.radius])))<1.e-7
        f=p.bores[i-1]
        volume-=math.pi*.25*((d*d-f.d*f.d)*f.cd if l.startswith('BACK_CB')else d*d*f.depth)
    assert abs(volume-p.data['vol'])<.001,(volume,p.data['vol'])
    return dict(file=file.name,axis_count=len(p.bores),layers=dict(Counter(r[1]for r in holes)),
        volume_from_dxf_mm3=round(volume,5),step_mm3=round(p.data['vol'],5),sha256=sha(file))

def parent_stock(data):
    cuts={a[0]:a for a in table('support/Stock.csv')}
    tubes=table('support/SHS.csv')
    frame=[p for p in data if p.lot=='Tube']
    assert len(tubes)==len(cuts)==22 and len(frame)==9
    index={p.item.code:p.item for p in data if p.item.code in PROFILE}
    assert Counter(r[2]for r in tubes)==Counter({r.item.code:r.item.count for r in frame})
    out=[];seen={};mother={};matches=Counter()
    def add(sku,key,span,name,code,x,X,length,kerf,back):
        a,b,n,d,e=map(int,[x,X,length,kerf,back])
        assert 0<=a<b<=span and b+d+e==span and b-a==n and d>=0
        assert abs(index[code].size[0]-n)<1.e-5
        if key in seen:assert seen[key]==a and mother[key]==sku,(key,a,seen[key])
        else:mother[key]=sku;matches[sku]+=1
        out.append([sku,key,span,name,code,a,b,n,d,e])
        seen[key]=b+d
    for r in tubes:
        a=cuts[r[0]]
        assert r[1]==a[1]and int(r[10])==int(a[5])
        add('SHS-'+a[2],a[0].split('-')[0],int(a[2]),a[0],r[2],*a[3:])
    for row in table('procurement/Rails.csv'):
        sku,key,code,x,X,n,d,e,f=row
        assert ROOT/f==index[code].file
        add(sku,key,2000,code,code,x,X,n,d,e)
    buy={r[0]:list(map(int,r[5:16]))for r in table('procurement/Drive/Variants.csv')if r[1]=='型材'}
    assert set(buy)==set(matches)and all(set(buy[k])=={matches[k]}for k in matches)
    return out
def check_plate(data):
    # The same V02E/V03E chart appears in two shop books. Detect mismatches.
    p={r.item.code:r.item for r in data}
    for code in ('V02E','V03E'):
        pairs=[r for r in table('wiring/Light/Drill.csv')if r[0]==code]
        for a,h in zip(pairs,p[code].bores,strict=True):
            assert int(a[1])==h.id and np.allclose([*h.position,*h.normal,h.d,h.depth],np.array(a[2:10],float),atol=1.e-6)and h.tap==a[10]and h.kind==a[11]
    assert len(p['W30-F'].bores)==52 and len(p['W01E'].bores)==70
    assert len(p['R01-V'].bores)==14 and len(p['CP01'].bores)+len(p['CP02'].bores)==123
    assert [p[k].count for k in ('K17','K17Y','K19Y','K16Y','K17Z','V07','V08')]==[1,1,1,1,3,3,3]
    assert [p[k].count for k in ('PB1','PB3','PB2L','PB2','P14','C61')]==[2,2,1,1,6,1]
    # R01-V plus original rail pattern. Mount centres in the new cabinet panel use U,-V.
    for r in table('wiring/Cabinet/Linear.csv'):
        code,kind,orient,u,v,length,centres,d,hint=r
        holes=p[code].bores
        assert abs(float(length)-p[code].size[0])<1.e-6
        for bore in holes:
            dx=bore.position[0]
            # Rail start u, v is measured at the left end. Duct start is the low end.
            x,y=(float(u),-float(v)-bore.position[0])if orient=='V'else(float(u)+dx,-float(v))
            hits=[b for b in p['CP01'].bores if np.linalg.norm(b.position[:2]-[x,y])<.001 and b.tap=='M4']
            assert len(hits)==1 and hits[0].note.startswith(code+'-'),(code,x,y,hits)
    return sum(len(p[r[0]].bores)for r in table('wiring/Cabinet/Linear.csv'))

def print_pair(p,f):
    """Find a proper axis-aligned rigid placement, then probe both directions.
    Compare against a finer *new* triangulation of the supplied B-rep.
    """
    import trimesh
    from itertools import product, permutations
    from .export import triangles
    name=P/'C6/Stock/C61M.step'if p.code=='C61'else p.file
    reference=read_step(name)
    v,_=props(reference);box=bbox(reference)
    a=trimesh.load_mesh(ROOT/f,process=True)
    assert a.is_volume and a.is_watertight and a.body_count==1
    b=trimesh.Trimesh(*triangles(reference,.009,.097),process=False)
    size_delta=max(abs(np.sort(a.extents)-np.sort(np.ptp(box,axis=0))))
    ratio=abs(a.volume/v-1.)
    assert size_delta<.03 and ratio<.005
    def sample(m):
        n=len(m.faces)
        idx=np.unique(np.linspace(0,n-1,144,dtype=int))
        return np.vstack((m.triangles_center[idx],m.vertices[m.faces[idx,1]]))
    X=sample(a);Y=sample(b)
    def probe(m,points):
        return np.max(m.nearest.on_surface(points)[1])
    ok=[]
    for order in permutations(range(3)):
        for signs in product((1,-1),repeat=3):
            R=np.eye(3)[list(order)]*np.array(signs)[:,None]
            if np.linalg.det(R)<.9 or max(abs(abs(R)@a.extents-np.ptp(box,axis=0)))>=.03:continue
            t=box.mean(axis=0)-R@a.bounds.mean(axis=0)
            if probe(b,X[::11]@R.T+t)>.095:continue
            d=probe(b,X@R.T+t);e=probe(a,(Y-t)@R)
            ok.append((max(e,d),d,e,R,t))
            if max(e,d)<.060:break
        if ok and ok[-1][0]<.060:break
    assert ok,(p.code,'no proper rigid placement')
    worst,d,e,R,t=min(ok,key=lambda x:x[0])
    assert worst<=.095,(p.code,d,e)
    def vec(a):return ' '.join(f'{v:g}'for v in np.round(a.ravel(),6))
    return [p.code,name.stem,f,len(a.faces),vec(R),vec(t),round(size_delta,7),round(ratio,7),len(X),len(Y),round(d,7),round(e,7)]
def printout(data):
    res=[]
    for r in data:
        for role,f in r.assets:
            if f.endswith('.stl'):
                v=print_pair(r.item,f)
                print(v[0],v[-2:],flush=True);res.append(v)
    return res

def drills(p):
    if not p.bores:return []
    res=verify(p)
    if p.code in ('F01','F02'):
        from dataclasses import replace
        i=2
        assert len(res)==6 and all(r[-1]=='partial'for r in res[i:])
        walls=[]
        for h in p.bores[i:]:
            for z,side in [(20,'+Z'),(-20,'-Z')]:
                walls.append(hh(h.id,h.position[0],0,z,h.d,3,side))
        group=verify(replace(p,bores=walls))
        assert all(r[-1]=='full' for r in group)
        for j,r in enumerate(res[i:]):
            r[6]=min(row[6]for row in group[2*j:2*j+2])
            r[-1]='both_walls'
    assert all(a[-1]!='partial' for a in res)
    return res
def step(f):
    shape=read_step(f)
    v,c=props(shape); b=bbox(shape); other=model(f)
    assert abs(v-other['vol'])<.0001 and max(abs((b-other['limits']).ravel()))<.00001
    assert max(abs(c-other['cog']))<.00001 and v>0
    return [f.stem,f.relative_to(ROOT).as_posix(),1,*np.round(np.ptp(b,axis=0),6),round(v,5),sha(f)]
def review():
    folder=OUT/'DXF';folder.mkdir(exist_ok=True,parents=True)
    data=make();summary=[];steps=[];manual=[];axes=[]
    ct=check_plate(data)
    saws=parent_stock(data)
    assert len(saws)==40
    for r in data:
        p=r.item;k=p.code
        if k in ('W01E','W30-F'):summary.append(planar(k,p,folder))
        if k=='T13':
            for t in range(50,351,50):
                f=P/'Grip'/('T13-%03d.step'%t)
                steps.append(step(f))
                assert abs(steps[-1][5]-t*.001)<1.e-7
                if t!=350:
                    from dataclasses import replace
                    manual.extend(drills(replace(p,code=f.stem,file=f,bores=feature('T13',model(f)))))
        else:steps.append(step(p.file))
        if k=='C61':steps.append(step(P/'C6/Stock/C61M.step'))
        axes.extend(drills(p))
    assert len(steps)==177 and len(axes)==868
    meshes=printout(data)
    assert len(meshes)==49
    write(OUT/'Cut.csv','母料SKU 料号 原长mm 截取号 图号 起点mm 终点mm 净长mm 锯耗mm 余长mm'.split(),saws)
    write(OUT/'Step.csv','file path solids X_mm Y_mm Z_mm volume_mm3 sha256'.split(),steps)
    write(OUT/'Mesh.csv','part model STL triangles STL_to_STEP_rotation translation_mm max_extent_diff_mm volume_diff_fraction STL_samples STEP_samples STL_to_ref_mm ref_to_STL_mm'.split(),meshes)
    write(OUT/'Probe.csv','part idx face D_mm depth_mm wall_max12 wall_min12 cb_max12 cb_min12 shelf12 min_sampled_floor_mm coverage'.split(),axes)
    write(OUT/'Holes.csv','图号 孔号 X_mm Y_mm Z_mm 外法向 底径_mm 全径深_mm 末道 性质 沉孔径_mm 沉孔深_mm 说明'.split(),[
        [r.item.code,h.id,*np.round(h.position,7),h.face,h.d,'按实测选片'if r.item.code=='T13'else h.depth,h.tap,h.kind,h.cb or'',h.cd or'',h.note]
        for r in data for h in r.item.bores])
    deck=dict(scope='Nominal CAD and sampled consistency only. T13 is conditional, 0.35 is an illustration. No physical validation.',
        diagrams=len(data),profiles=len(PROFILE),profile_cuts=len(saws),stock_types=len(set(r[0]for r in saws)),
        stock_lengths=len(set(r[1]for r in saws)),drill_axes=len(axes),selected_shim_axes=len(manual)+2,
        split_wall_axes=sum(a[-1]=='both_walls' for a in axes),panel_matches=ct,drawings=summary,
        steps=len(steps),blind=sum(h.kind=='盲'for r in data for h in r.item.bores),tapped=sum(bool(h.tap)for r in data for h in r.item.bores),
        counterbored=sum(h.cb!=0. for r in data for h in r.item.bores),
        mesh_count=len(meshes),mesh_comparisons=sum(v[8]+v[9]for v in meshes),max_sample_error_mm=max(v for r in meshes for v in r[-2:]),
        max_extent_difference_mm=max(v[6]for v in meshes),max_volume_difference_fraction=max(v[7]for v in meshes),
        smallest_blind_floor_mm=min(v[-2]for v in axes if v[-2]!=''),versions={})
    for j,name in enumerate(VARS):
        batch=[r for r in data if r.lot not in ('Rail','Duct','Tube')and r.quantities[j]]
        deck['versions'][name]=dict(item_types=len(batch),pieces_up_to=sum(r.quantities[j]for r in batch),
            conditional_shims=2,original_mounts_required=sum(r.item.code in VENDOR for r in batch))
    (OUT/'Checks.json').write_text(json.dumps(deck,ensure_ascii=False,indent=2,default=float)+'\n',encoding='utf8',newline='\n')
    print('Checked models',len(steps),'bores',len(axes),'meshes',len(meshes),flush=True)
if __name__=='__main__':review()
