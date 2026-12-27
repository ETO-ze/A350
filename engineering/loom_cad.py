"""Cable volume envelopes in console coordinates, nominal zip-tie and plug access.

Each lead bundle is swept along a tangent spine. Pigtails stop at |Y|=93 so this
product should be imported next to the console, not ordered as a rigid part.
"""
from .harness import spec
from .console import *
from OCP.gp import gp_Circ
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
from .export import export_step,triangles

def bend_solid(curves,r):
    u,v=curves[0];axis=gp_Ax2(gp_Pnt(*u),gp_Dir(*(v-u)))
    ring=BRepBuilderAPI_MakeEdge(gp_Circ(axis,r)).Edge()
    face=BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(ring).Wire()).Face()
    w=BRepBuilderAPI_MakeWire()
    for c in curves:
        p=[gp_Pnt(*x)for x in c]
        e=BRepBuilderAPI_MakeEdge(*p) if len(p)==2 else BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(*p).Value())
        w.Add(e.Edge())
    geom=BRepOffsetAPI_MakePipe(w.Wire(),face)
    geom.Build()
    if not geom.IsDone():raise ValueError('spine sweep')
    s=geom.Shape()
    if props(s)[0]<=0 or not valid(s):raise ValueError(('bad section',r))
    return s

def plug_ends(rows):
    mounts={}
    for label in LOCATION:
        for p in readboard(label):
            mounts[label+'.'+p['Reference']]=p
    for key,row in rows.items():
        if key in ('P01','P02','P03','C01','C02'):continue
        for field,end in [('source',0),('dest',-1)]:
            ref=row[field]
            if ref not in mounts:continue
            x,y,z=row['p'][end];m=mounts[ref]
            sh=ref in ('S2.J7','S2.J9')
            xh=ref.startswith('FIO.')and ref[5:] in ['1','2','3','4','5','6','7','8']
            n=6 if key=='H01'else 2 if key[0]=='Y'else 3
            typ='SH' if sh else 'XH' if xh else 'PH'
            pitch=1.0 if sh else 2.50 if xh else 2.0
            name=('SHR-%02dV-S'%n if sh else ('XHP-'if xh else 'PHR-')+str(n))
            long=(n-1)*pitch+(2.1 if sh else 3.55 if xh else 3.35)
            short=2.70 if sh else 5.3 if xh else 4.1
            z0=14.+float(m['Z_max_mm'])
            angle=90. if ref in ('FIO.J9','S2.J25','S2.J26','S2.J7')else 0.
            exp=board_transform(ref.split('.')[0])@np.array([float(m[a])for a in ('Body_center_X_mm','Body_center_Y_mm')]+[0,1])
            assert np.max(abs(exp[:2]-[x,y]))<.001,(ref,exp,x,y)
            yield ref,dict(x=x,y=y,z=z,z0=z0,angle=angle,w=long,d=short,housing=name,family=typ,n=n,pitch=pitch,cable=key)

def ties(A,rows):
    for port,boot,saddle,x,ys,z,diam,*_ in A.exit_table:
        sign=1. if ys>0 else -1.
        y=sign*60.25
        half=4.7 if saddle=='E41'else 6.87
        wires={k:v for k,v in rows.items()if v['dest']==port}
        # The strap follows the saddle pitch in nominal assembly. Clearance
        # model here reserves the crown at the highest point under its 2.5 mm band.
        h=0.
        for v in wires.values():
            p=v['p'];r=v['r']
            ds=np.abs(p[:,1]-y)-1.25
            cap=p[:,2]+np.sqrt(np.maximum(0.,(r+.25)**2-np.maximum(0.,ds)**2))
            h=max(h,float(cap[ds<r+.25].max()))
        assert wires,(port,x,y)
        yield port,dict(x=x,y=y,h=round(h+.1,3),half=half,w=2.5,t=.90,cables=sorted(wires))

def strap(d):
    x=d['x'];y=d['y'];h=d['h'];r=d['half'];t=d['t']/2
    a=rect(x-r-t,x+r+t,-2*t-.06,h+2*t,1.35,-d['w']/2,d['w']/2)
    inside=rect(x-r+t,x+r-t,-.06,h,.45,-3.,3.)
    band=move(cut(a,inside),offset(y=y)@YP)
    # The buckle is parked flat on the underside of the tray.
    return join(band,box(x-2.55,x+2.55,y-1.93,y+1.93,-4.1,-.09))

def solids(A,rows,spines):
    items={}
    plugs=dict(plug_ends(rows));straps=dict(ties(A,rows))
    from blender.finish import COLORS
    for key,row in rows.items():
        s=bend_solid(spines[key],row['r'])
        items[key]=(s,COLORS[row['color']][0])
        length=props(s)[0]/(np.pi*row['r']**2)
        assert abs(length-row['length'])<.12,(key,length,row['length'])
        row['exact_path_mm']=round(length,4)
    for ref,d in plugs.items():
        s=move(plate(d['w'],d['d'],d['z']-d['z0'],.28,z=d['z0']),offset(d['x'],d['y'])@rz(d['angle']))
        items['Plug-'+ref]=(s,'efebdf')
    for name,d in straps.items():
        items['Tie-'+name]=(strap(d),'1d2124')
    return items,plugs,straps

def verify(A,items,rows):
    scene={n:move(i.part.solid,i.T)for n,i in A.items.items()}
    outside=[]
    for label in LOCATION:
        for name,s,_ in bodies(label):scene[label+'.'+name]=move(s,board_transform(label))
    boxes={n:bbox(s)for n,s in scene.items()}
    tested=0
    # Exclude only each intentional mating plane, never the adjacent connector.
    for name,(s,col)in items.items():
        assert valid(s),name
        a=bbox(s)
        for k,b in boxes.items():
            if np.any(a[1]-b[0]<.00001)or np.any(b[1]-a[0]<.00001):continue
            alg=BRepAlgoAPI_Common(s,scene[k]);tested+=1
            if not alg.IsDone():raise ValueError((name,k,'failed'))
            v=abs(props(alg.Shape())[0])
            if v>.001:outside.append((name,k,round(v,6)))
        scene[name]=s;boxes[name]=a
    if outside:print('INTERFERENCE',outside,flush=True)
    return dict(pairs_exact=tested,appendages=len(items),conflicts=outside)

def main():
    silent()
    spines={};rows=spec(spines);A=setup()
    items,plugs,straps=solids(A,rows,spines)
    print('Sweeps / plugs / straps',len(rows),len(plugs),len(straps),flush=True)
    checks=verify(A,items,rows)
    print(checks,flush=True)
    assert not checks['conflicts']
    if 'quick'in sys.argv:return
    check=export_step([(k,*item)for k,item in items.items()],OUT/'A350-Harness.step')
    packet={'checks':checks,'plugs':plugs,'straps':straps,'length_mm':{k:v['exact_path_mm']for k,v in rows.items()},
            'scope':'Nominal terminal extensions, cable bundles to Y = +/-93 mm, tie clearance. Ends and padding need dressing. Excludes the external loom and crimp strand detail.',
            'STEP_readback':check}
    (OUT/'Termination.json').write_text(json.dumps(packet,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    target=ROOT/'build'/'blender'
    target.mkdir(exist_ok=True,parents=True)
    seams={}
    for k,(s,_) in items.items():
        if k.startswith('Tie-'):
            verts,fs=triangles(s,.04,.18)
            vv,ix=np.unique(np.round(verts,5),axis=0,return_inverse=True)
            seams[k]={'v':vv.tolist(),'f':ix[fs].tolist()}
    (target/'ties.json').write_text(json.dumps(seams),encoding='utf8')
    print(check,flush=True)
if __name__=='__main__':main()
