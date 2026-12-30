"""Reconstruct connected copper from the CAM files, independent of the source DRC."""
import zipfile,io,base64,json,sys,math
from collections import Counter,defaultdict
from pathlib import Path
import shapely as sh
from shapely.geometry import box,Point,Polygon
from routes import WORK,W,H,pads,parts,vias,BOSSES,MOUNTS,choices,stock,read,dump,PRJ,PARENT
from panel import gp,drills,render
def mm(t):return tuple(round(x,5)for x in t)
def files(tag):
    folder=WORK/'tests'/tag
    first=read(folder/'final/native.json')
    after=read(folder/'export/native.json')
    assert read(folder/'final/after.json')==read(folder/'export/before.json')==read(folder/'export/after.json')
    pre=read(folder/'preview/native.json')
    assert pre['geom']==first['geom'] and pre['nets']==first['nets'] and pre['sch']==first['sch']
    assert read(folder/'preview/before.json')==read(folder/'preview/after.json')==read(folder/'final/before.json')
    assert first['saved'] and first['sync'] and first['poured']==after['poured']==0
    assert not first['moved'] and not first['netdiff']
    assert first['after']==after['nets']==after['sch']
    for key,vals in first['geom'].items():
        new=after['geom'][key]
        if key!='components':
            assert vals==new,key
        else:
            # Component origin precision in the saved source is 0.0001 mil.
            assert len(vals)==len(new)==len(parts)
            for (r,x,y,l,a),(s,u,v,ll,aa)in zip(vals,new):
                assert (r,l)==(s,ll) and abs(a-aa)<1.e-9 and max(abs(x-u),abs(y-v))<.0001,(r,s,u,v)
    assert first['layers']==after['layers']and len(after['layers'])==2
    for k in (first['erc'],first['finalDrc'],after['erc'],after['drc']):assert k['gate']and not k['details']
    for k in (first['finalRats'],after['rats']):assert k['total']==0 and not k['hasMore']
    assert set(after['sch'])==set(parts)
    for k,r in after['sch'].items():
        assert r['mpn']==stock[choices[k]][0] and r['lcsc']==(stock[choices[k]][1]or 'BY-MPN'),(k,r)
        assert r['pins']=={n:('' if val=='NC' else val)for n,val in parts[k]['pins'].items()},k
    root=folder/'cam'
    root.mkdir(exist_ok=True)
    for key,file in [('svg','Schematic.svg'),('ipc','Netlist.ipc'),('pnp','PickPlace.csv'),('cam','Native.zip')]:
        (folder/file).write_bytes(base64.b64decode(after[key]))
    with zipfile.ZipFile(folder/'Native.zip')as z:
        assert z.testzip()is None
        for a in z.namelist():
            assert Path(a).name==a and len(a)<128
            (root/a).write_bytes(z.read(a))
    return root
def min_gap(shapes,upper=.60):
    if len(shapes)<2:return upper
    tree=sh.STRtree(shapes)
    i,j=tree.query(shapes,predicate='dwithin',distance=upper)
    k=i<j
    if not k.any():return upper
    return float(sh.distance(tree.geometries[i[k]],tree.geometries[j[k]]).min())
def objects(root,ext):return list(gp(next(root.glob('*.'+ext))))
def validate(root,original=True):
    expect={mm((x,y)):(k,n if n!='NC' else 'NC_'+k,d,w,h)for k,(x,y,w,h,d,n)in pads.items()}
    for i,(n,p,w,h)in enumerate(vias):expect[mm(p)]=('V'+str(i+1),n,h,w,w)
    holes={p:2.30 for p in MOUNTS}|{(x,y):1.15 for _,x,y in BOSSES}
    for i,(p,r) in enumerate(holes.items()):expect[mm(p)]=('H'+str(i+1),'NPTH',r,r,r)
    assert len(expect)==len(pads)+10
    mt=set(holes);allp=set(expect)
    pth={p:t[2]for p,t in expect.items()if t[2]>0 and p not in mt}
    via={mm(p)for _,p,*_ in vias}
    both=set(pth)|mt
    assert pth==drills(root/'Drill_PTH_Through.DRL')
    assert not via and len(pth)==15
    assert holes==drills(root/'Drill_NPTH_Through.DRL')
    outline=[mm(v)for a,b,c,p,t,ls in objects(root,'GKO') for v in ls]
    assert set(outline)=={(0,0),(0,H),(W,0),(W,H)} and len(outline)==8 and outline[0]==outline[-1]
    assert all(outline[i]==outline[i+1]for i in (1,3,5))
    result=dict(outline_mm=[W,H],plated=Counter(pth.values()),NPTH=len(mt),duplicate_via_drill_subset=len(via),
        layers={},mask_and_paste={},nets=0,opens=[],shorts=[],islands=[])
    def positions(e,required):
        ds=objects(root,e)
        sites={mm(p):s for kind,s,t,p,*_ in ds if kind=='pad'}
        assert len(sites)==sum(row[0]=='pad'for row in ds)
        if set(sites)!=required:raise ValueError((e,len(sites),len(required),list(required-set(sites))[:6],list(set(sites)-required)[:6]))
        return ds,sites
    masks={}
    for ext,required in [('GTS',allp-via),('GBS',both-via)]:
        ds,sites=positions(ext,required)
        result['mask_and_paste'][ext]=d=dict(count=len(sites),min_gap_mm=round(min_gap(list(sites.values())),5))
        if ext=='GTP':continue
        screen=[s for _,s,*_ in objects(root,'GTO'if ext=='GTS'else 'GBO')]
        tree=sh.STRtree(screen)
        gaps={p:sites[p].distance(screen[tree.nearest(sites[p])])for p in sites}
        d['silk_clearance_mm']=round(min(gaps.values()),5)
        d['silk_under_0.12_mm']=[expect[p][0]for p in gaps if gaps[p]<.1199]
        masks[ext.replace('S','L')]=sh.union_all(list(sites.values()))
    print('legend',result['mask_and_paste'])
    bores=sh.union_all([Point(p).buffer(expect[p][2]/2,32)for p in both])
    parent={}
    def root_of(k):
        parent.setdefault(k,k)
        while k!=parent[k]:
            parent[k]=parent[parent[k]];k=parent[k]
        return k
    keys=defaultdict(set)
    for e,required in [('GTL',allp),('GBL',both)]:
        ds,sites=positions(e,required)
        rings=[]
        for p,s in sites.items():
            r,n,d,w,h=expect[p]
            x,y,u,v=s.bounds
            if abs(u-x-w)>.032 or abs(v-y-h)>.032:raise ValueError((r,p,w,h,u-x,v-y))
            if p in pth:rings.append((min(u-x,v-y)-d)/2)
        # The exporter flashes NPTH at the exact nominal drill diameter on both sides.
        # Verify equality before subtraction. Circular polygon approximation would otherwise
        # leave spurious sub-micron crescents and give a false mount clearance reading.
        assert all(abs((sites[p].bounds[2]-sites[p].bounds[0])-holes[p])<1e-5 for p in mt)
        all_copper=sh.union_all([s for kind,s,_,p,*_ in ds if kind!='pad' or mm(p)not in mt],grid_size=1e-6)
        foil=sh.difference(all_copper,bores,grid_size=1e-6)
        regions=[g for g in sh.get_parts(foil)if g.geom_type=='Polygon'and g.area>1.e-7]
        tree=sh.STRtree(regions);net_by_id=defaultdict(set)
        for p in required-mt:
            r,n,d,w,h=expect[p];x,y=p;t=(min(w,h)+d)/4
            indices=set()
            for u,v in ([(t,0),(-t,0),(0,t),(0,-t)]if d else [(0,0)]):
                ids=tree.query(Point(x+u,y+v),predicate='intersects')
                if len(ids)!=1:raise ValueError((r,n,e,u,v,ids))
                indices.add(int(ids[0]))
            if len(indices)!=1:raise ValueError(('broken plated ring',r,p))
            j=indices.pop()
            net_by_id[j].add(n)
            keys[n].add(p)
            parent[root_of(p)]=root_of((e,j))
        for j,reg in enumerate(regions):
            if j not in net_by_id and reg.area>.0002:result['islands'].append([e,reg.area,reg.bounds])
            if len(net_by_id[j])>1:result['shorts'].append([e,j,sorted(net_by_id[j])])
        d=result['layers'][e]=dict(regions=len(regions),min_ring_mm=round(min(rings),5),
            exposed_mm2=round(foil.intersection(masks[e]).area,3),min_gap_mm=round(min_gap(regions),5),
            mount_clearance_mm=round(min(Point(p).distance(foil)-holes[p]/2 for p in mt),4))
        print(e,d)
    for n,ps in keys.items():
        if len(set(root_of(p)for p in ps))!=1:result['opens'].append(n)
        if not n.startswith('NC_'):result['nets']+=1
    print('nets',result['nets'],'opens',result['opens'],'shorts',result['shorts'],'islands',len(result['islands']))
    dump(root.parent/'CAM-review.json',result)
    assert not (result['opens']or result['shorts']or result['islands'])and result['nets']==5
    assert all(v.get('silk_clearance_mm',1)>=.15 for v in result['mask_and_paste'].values())
    assert all(v['min_gap_mm']>=.20 for v in result['mask_and_paste'].values())
    assert min(v['min_gap_mm']for v in result['layers'].values())>=.24
    assert min(v['min_ring_mm']for v in result['layers'].values())>=.245
    return result
if __name__=='__main__':
    d=files(sys.argv[1])
    print('files',sorted(p.name for p in d.iterdir()))
    render(d)
    validate(d)
