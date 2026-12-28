"""H guide/lead issue. Ship full-size drill template, sleeve profiles and readback."""
from .transfer import *
from .stand_check import Witness,readunit,UNITS
from .stand_shop import writecsv
from .export import export_stl,triangles
from .cabinet_layout import xy
from .geometry import reduced
from .projection import read_step
import ezdxf,gzip,hashlib,sys
def save(name,headers,rows,folder=D):
    writecsv(folder/(name+'.csv'),headers.split(),rows)
def stock(p):
    seq=[]
    blocks={r.part.code:r.part for r in p}
    counts=Counter(r.part.code for r in p)
    weights=[];stls=[];params=[]
    for g,(w,b,r,xs,d)in GROUPS.items():
        ri,re,rh,rf=radii(g)
        body,ring=saddle(g)
        params.append([g,body.code,ring.code,w,b,2*r,' / '.join(str(x)for x in xs),d,round(2*rh,3),
             round(2*ri,3),round(2*re,3),round(2*rf,3)])
    save('Profile','穿台口 导向块 衬套 块宽 孔半距X 上口沉避直径 槽心X 外径 停靠圆直径 衬内径 衬外径 肩径',params)
    for k,a in sorted(blocks.items()):
        v,c,b,kg=a.data
        weights.append([k,a.desc,counts[k],a.material,a.method,*np.ptp(b,axis=0).round(4),round(kg*1000,2),a.note])
        if a.method=='采购':continue
        seq.append(export_step([(k,a.solid,a.color)],D/'STEP'/(k+'.step')))
        if a.method=='FDM':
            part=Part(k,'软衬',move(a.solid,offset(z=1.2)),'TPU',a.color,'FDM')
            assert abs(bbox(part.solid)[0,2])<1.e-5
            path=D/'STL'/(k+'.stl');path.parent.mkdir(exist_ok=True)
            m,t=export_stl(part,path)
            stls.append([k,counts[k],round(v,3),round(float(t),3),m,'PASS'])
    save('Parts','图号 名称 数量 材料 工序 外包X 外包Y 外包Z 几何单重_g 说明',weights)
    save('PrintReadback','code qty CAD_mm3 STL_mm3 triangles closed',stls)
    return seq
def diagram():
    b=tabletop()
    f=D/'W30-F-BACK.dxf';doc=ezdxf.new('R2013',units=ezdxf.units.MM)
    doc.layers.add('TAP_M4_DEPTH8_FROM_BOTTOM',color=1)
    m=doc.modelspace();dr=[]
    for (id,(x,y)),h in zip(anchors(),[a for a in b.holes if a.tap],strict=True):
        assert h.p==(x,y,-98)and h.depth==8 and h.tap==4 and not h.through
        m.add_circle((x,y),h.diameter/2,dxfattribs={'layer':'TAP_M4_DEPTH8_FROM_BOTTOM'})
        dist=min(math.dist(h.p[:2],q.p[:2])-.5*(h.diameter+q.diameter)for q in b.holes if q is not h)
        dr.append([id,round(x,5),round(y,5),-98,'+Z',h.diameter,h.depth,'M4×0.7-6H',5.2,round(dist,2),'','',''])
    doc.saveas(f);read=ezdxf.readfile(f)
    assert not read.audit().errors and read.units==ezdxf.units.MM
    for r,e in zip(dr,read.modelspace().query('CIRCLE'),strict=True):
        assert np.allclose(e.dxf.center,(r[1],r[2],0.),atol=.00001) and abs(2*e.dxf.radius-3.3)<1e-6
    # Check blind holes on the published table. One internal and one beyond
    # the specified depth test the unthreaded wall and floor individually.
    plate=read_step(DEST/'STEP/W30-F.step')
    assert abs(props(plate)[0]-b.data[0])<.002
    for _,(x,y)in anchors():
        for z,depth,frac in [(-98.,7.99,0.),(-89.99,3.98,1.)]:
            bit=cyl(1.64,z,z+depth,x,y)
            vol=props(op(BRepAlgoAPI_Common,plate,bit))[0]
            assert abs(vol-frac*props(bit)[0])<.0001
    save('Taps','孔位 世界X 世界Y 入口Z 进刀 底孔径 有效底孔深 螺纹 名义旋入 底孔最近边距_mm 实测攻深 紧固记录 复核人',dr)

def bodies(rows,folder=D):
    # Section split at Z -126, looking down. Ring clearance measured before wrapping.
    pts=[]
    for k,r in hoses().items():
        if not k.startswith('AH'):continue
        x,y,z=r.world()[-1][-1];pts.append((k,float(x),float(y),float(z),2.,'气管'))
    for t in rows:
        if t.start=='P0':pts.append((t.key,*t.cps[0],t.od*.5,t.cut))
    assert len(pts)==22
    x0,y0,z0,_=TAIL['P0']
    out=[]
    for k,x,y,z,r,n in pts:
        clearance=11.5-r-math.hypot(x-x0,y-y0)
        closest=min((math.hypot(x-a,y-b)-r-s,h)for h,a,b,_,s,_ in pts if h!=k)
        assert abs(z-z0)<1e-6 and closest[0]>=.1 and clearance>.49,(k,closest,clearance)
        out.append([k,n,*np.round([x,y,x-x0,y-y0,2*r,clearance],3),closest[1],round(closest[0],3)])
    save('P0','线号 组号 X Y 相对X 相对Y OD_mm 至包络_mm 相邻编号 邻距_mm',out,folder)
    return round(sum(r**2 for *_,r,_ in pts)/11.5**2*100.,3)
def geometry(p,rows,cache,folder=D):
    w=Witness(build())
    for key in UNITS:
        for n,s in readunit(key,cache).items():w.add(n,key,s)
    assert len(w.all)==1801
    for r in p:
        w.errors+=w.inspect(r.name,r.shape,w.all,'guides')
        w.add(r.name,r.kind,r.shape)
    before=sum(w.stats.values())
    # The covers and field looms are removed to withdraw the populated panels.
    motion=w.travel()
    assert not any(a[6]for a in motion)
    trial=sum(w.stats.values())
    for a in rows:
        w.errors+=w.inspect(a.key,a.shape,w.all,'leads')
        w.add(a.key,'H-wire',a.shape)
    exact=sum(w.stats.values())-trial
    assert len(w.all)==1896
    # Check both the driver and the fastener itself when lifted up from below.
    tool=[]
    remove={'DC','Air','Field','Tubes','H-wire'}
    for k,(x,y,z)in [(k,(x,y,-112))for k,(x,y)in anchors()]+list(cap_screws()):
        path=cyl(4.6,z-118,z,x,y)
        hits=w.inspect(k+'/hex',path,[n for n in w.all if n not in {k,k+'-face'}],'H-driver')
        if k in ('H-D1-1','H-D1-2'):
            from .screw_guard import witness
            guard=witness(k,path,w.all['AHLOCK'])
            if not any(e[2]=='AHLOCK'for e in hits):
                # Lower bound, used only to record the presence of AHLOCK.
                hits.append(('H-driver',k+'/hex','AHLOCK',guard[-1]))
        obstruct=[e for e in hits if w.unit[e[2]]not in remove]
        w.errors+=obstruct
        tool.append([k,round(x,4),round(y,4),9.2,118,' / '.join(e[2]for e in hits),'先理线再接柜'if hits else '可达'])
    more=[]
    for k,e in [('CP01','DC'),('CP02','Air')]:
        for i,(u,v)in enumerate(mount(k),1):
            n=f'{k}-{i}'
            for op0,od,h in [('W',12.4 if n=='CP01-7'else 18.4,27),('H',10.4,130)]:
                a=move(cyl(od/2,0,h),TRANS[k]@offset(u,-v))
                for hit in w.inspect(n,a,[o.name for o in p]+[b.key for b in rows],'CP-driver'):
                    if w.unit[hit[2]]!='H-wire':w.errors.append(hit)
                    more.append([n+'-'+op0,od,h,hit[2],'卸下已断开的线束'])
    for i,(x,y)in enumerate(BOLT,1):
        k='S8-%02d'%i
        a=cyl(7.25,-218.,-98.,x,y)
        for hit in w.inspect(k,a,[o.name for o in p]+[b.key for b in rows],'W21-driver'):
            if w.unit[hit[2]]!='H-wire':w.errors.append(hit)
            more.append([k,14.5,120,hit[2],'先装立柱'])
    assert not w.errors,w.errors[:20]
    save('Tools','钉位 X Y 验证直径_mm 验证深度_mm 接毕后遮挡 建议',tool,folder)
    save('OtherAccess','钉位 验证直径_mm 验证深度_mm 附加遮挡 建议',more,folder)
    return dict(prior_solids=1801,guides=len(p),leads=len(rows),total_solids=len(w.all),guide_pairs=before,
       lead_pairs=exact,tools=len(tool),preinstall=sum(bool(v[-2])for v in tool),
       other_access=more,removal=motion[:2],errors=w.errors,exact_invocations=sum(w.stats.values()),
       pairs={s+'/'+k:n for (s,k),n in sorted(w.stats.items())})

def documents(p,rows,folder=D,*,arm=None,blob_name="transfer"):
    info=[];arcs=[];mesh=[];wire=[]
    save('Hangers','口号 件号 中心X 中心Y 中心Z 局部X方位角 缆线方位角 中心高',[[k,'H04'if k=='V1'else'H05',round(x,5),round(y,5),z,round(math.degrees(a),6),round(math.degrees(a)+90,6),-98-z]for k,x,y,z,a in spans()],folder)
    actual=[]
    for k,d in (hoses()|cables()).items():
        a=np.column_stack((-310-d.points[:,2],580-d.points[:,0],-150-d.points[:,1]))
        actual.append((k,d.diam,a,cKDTree(a)))
    for a in rows:
        nearest=1e6;partner=''
        for k,d,pts,tree in actual+[(b.key,b.od,b.points,b.tree)for b in rows if b.key!=a.key]:
            g=float(tree.query(a.points)[0].min())-(a.od+d)*.5
            if g<nearest:nearest=g;partner=k
        assert nearest>=.09,(a.key,partner,nearest)
        x0,y0,z0=a.cps[0];x1,y1,z1=a.cps[-1]
        uvn=xy('CP01',a.cps[-1]).round(3).tolist()if a.stop!='SITE'else['—']*3
        info.append([a.key,a.cut,a.start,a.stop,*np.round([x0,y0,z0,x1,y1,z1],3),*uvn,
                     a.od,a.R,round(a.length,3),partner,round(nearest,4)])
        for i,seg in enumerate(a.curves,1):
            x,y=seg[0],seg[-1]
            m=seg[1]if len(seg)>2 else np.full(3,0.)
            arcs.append([a.key,i,'ARC3'if len(seg)>2 else'LINE',*x.round(6),*(m.round(6)if len(seg)>2 else['']*3),*y.round(6)])
        wire.append(dict(id=a.key,cut=a.cut,split=a.start,target=a.stop,od=a.od,hex=a.color,
                         length=round(a.length,3),r=a.R,v=a.points.round(5).tolist()))
    for o in p:
        v,f=triangles(o.shape,.02,.17)
        q,idx=np.unique(v.round(5),return_inverse=True,axis=0)
        tri=idx.ravel()[f]
        tri=tri[(tri[:,0]!=tri[:,1])&(tri[:,1]!=tri[:,2])&(tri[:,0]!=tri[:,2])]
        mesh.append(dict(id=o.name,part=o.part.code,hex=o.part.color,kind=o.kind,v=q.tolist(),f=tri.tolist()))
    blob=ROOT/'build'/'blender'/(blob_name+'.json.gz')
    blob.parent.mkdir(exist_ok=True,parents=True)
    blob.write_bytes(gzip.compress(json.dumps(dict(guides=mesh,wires=wire),separators=(',',':')).encode(),compresslevel=6,mtime=0))
    save('Leads','id cut start end X0 Y0 Z0 X1 Y1 Z1 U1 V1 N1 OD_mm R_mm segment_mm near sample_gap_mm',info,folder)
    save('Paths','id index type X0 Y0 Z0 Xm Ym Zm X1 Y1 Z1',arcs,folder)
    details,budget=wire_lengths(rows,arm=arm)
    assert len(details)==len({r[0]for r in details})==38 and all(x[-1]>=10. for x in budget)
    save('Cores','线号 轨迹 下料号 A端 B端 线槽 机上 穿台 台下 槽内估值 至端合计 原备料 余量',details,folder)
    save('Reserve','轨迹 下料号 线号数 台上 原柜侧 新柜侧估值 差值 原预留 原备料 余量 预留以外',budget,folder)
    return {'cores':len(details),'minimum_additional_mm':min(r[-1]for r in budget),'points':sum(len(r['v'])for r in wire),
            'sample_minimum_surface_gap_mm':min(r[-1]for r in info),'arc_records':len(arcs)}
def main():
    D.mkdir(exist_ok=True,parents=True);silent()
    p=guides();traces=list(extensions())
    seq=stock(p);diagram()
    fill=bodies(traces)
    details=documents(p,traces)
    result=geometry(p,traces,'--cache'in sys.argv)
    seq.append(export_step([o.row()for o in p+traces],D/'A350-Transfer.step'))
    save('StepReadback','file instances solids CAD_mm3 STEP_mm3 status',seq)
    result.update(p0_diameter_mm=23.,p0_geometric_fill_percent=fill,**details)
    result['files']={q:hashlib.sha256(f.read_bytes()).hexdigest()for q,f in [
        ('Support',DEST/'A350-Support.step'),('Transfer',D/'A350-Transfer.step'),
        ('Cut',ROOT/'wiring/Cabinet/Cut.csv'),('Wiring',ROOT/'wiring/Cabinet/WireList.csv')]}
    (D/'Check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(seq[-1],details)
if __name__=='__main__':main()
