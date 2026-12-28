"""Export reference-only service setups; never combine with the routed solids."""
from .station_slack import *
from .export import export_step
from .transfer_book import color
from .screw_model import TopoDS,TopAbs_FACE,BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Plane
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
def terminal(s,pt,d):
    out=[]
    for face in sub(s,TopAbs_FACE):
        f=TopoDS.Face_s(face)
        if BRepAdaptor_Surface(f).GetType()!=GeomAbs_Plane:continue
        props=GProp_GProps();BRepGProp.SurfaceProperties_s(f,props,1.e-7)
        c=props.CentreOfMass().Coord()
        out.append((math.dist(c,pt),abs(math.sqrt(4*props.Mass()/math.pi)-d)))
    return min(out,default=(999.,999.))
def main():
    f=step();doc,nodes=model(f)
    p=Plan().schedule(list(nodes));raw=axes(nodes)
    files=[];joins=[];reports=[]
    groups_={'Wrist':('LK LQ','K26','F5 Q1','A54'),'Base':('HP0 HD','P0 D1 D2','',''),'Vision':('HV','V','','')}
    for label,(tags,locations,source,other)in groups_.items():
        tags=tags.split()
        included=[k for t in tags+source.split()for k in p.steps[t].new]
        if other:included+=['01/A54_A54']
        items=[]
        for k in included:
            col='2D3744'if k in p.screws else'CE9E4D'if k.endswith('-face')or name(k)=='A61'else'979FA7'if '-in'in k else 'AB152B'if 'Guide-'in k or name(k)in ('K24','K26')else'56616D'
            items.append((k.replace('/','-'),nodes[k],col))
        for spot,key,*values in read(OUT/'Rests.csv'):
            if spot not in locations.split():continue
            x,y,z,nx,ny,nz,length,d=map(float,values)
            solid=cylinder((x,y,z),(nx,ny,nz),d/2,length)
            id=key[3:]
            items.append(('TAIL-'+id,solid,color(id)))
            err,delta=terminal(nodes[key],(x,y,z),d)
            joins.append([spot,key,round(err,7),round(delta,7)])
            if err>.001 or delta>.001:print('END',spot,key,err,delta,flush=True)
        for t in tags:
            for k in p.steps[t].bolts:
                _,_,_,h,_,*pos=raw[k]
                axis=np.array(pos[3:]);start=np.array(pos[:3])+axis*(h+.01)
                radius,stroke=(3.25,90.)if label=='Wrist'else(4.6,118.)
                items.append(('CHECK-'+p.screws[k][3],cylinder(start,axis,radius,stroke-.01),'00A690'))
        fn=OUT/('A350-Stage-'+label+'.step')
        report=export_step(items,fn,adaptive=True)
        print(report,flush=True)
        reports.append(report)
    assert len(joins)==34
    assert max(max(r[-2:])for r in joins)<.001
    write('RouteEnds','位置 STEP 端面形心差_mm 等面积外径差_mm',joins)
    write('Fixtures','文件 项数 实体数 原体积_mm3 回读体积_mm3 判定',reports)
if __name__=='__main__':main()
