"""Re-use the rendered text outlines for 1:1 transfer plates. Coordinates are per lid."""
from core import *
import xml.etree.ElementTree as E
def labels(x,fio,a,parent):
    code='FIO'if fio else'S2'
    for sg in [-1,1]:
        front=sg==-1
        rot=(pi/2,0.,0 if front else pi)
        parts=(
            [(-29.,'Y01 / 02'),(8.,'Y03 / 04'),(36.5,'24 F')] if fio and front else
            [(-36.,'I01 - I03'),(0.,'I04 / 05'),(36.,'I06 - I08')] if fio else
            [(-37.575,'24 IN'),(-17.24,'VLD'),(24.,'DI 1 / 2')] if front else
            [(-37.,'U2 + C1'),(-13.2,'CAN 2'),(25.,'DI 3 / 4')])
        for dx,label in parts:
            text(code+' / '+label,label,(dx+x,sg*74.042,38.),3.02,'Silk',a,parent,rotation=rot)
        if not front:
            text(code+' back','02    /    FEEDBACK'if fio else'01    /    BUS',(x,sg*74.042,44.1),4.7,'PaleGold',a,parent,rotation=rot)
    if not fio:
        text('S2 USB','USB - C',(x-63.24,19.5,30.),3.5,'Silk',a,parent,rotation=(pi/2,0,-pi/2))
def projections(p,x,where):
    u,v,z=p/K;u-=x
    if where=='front':return u+63.2,52.5-z
    if where=='back':return 63.2-u,52.5-z
    if where=='left':return 74.-v,52.5-z
    if where=='bezel':return u+51.,35.-v
    return u+63.2,74.-v
def draw(sc,top):
    sc.frame_set(1);bpy.context.view_layer.update()
    path=ROOT/'enclosure'/'Marking';path.mkdir(exist_ok=True,parents=True)
    sizes={'front':(126.4,48.05),'back':(126.4,48.05),'left':(148.,48.05),'bezel':(102.,50.),'top':(126.4,148.)}
    for label,C in top.items():
        x=-64 if label=='S2'else 64
        designs={}
        for o in C.objects:
            if o.type!='FONT' and not o.name.endswith('/ badge'):continue
            t=o.matrix_world.translation/K
            where=('left'if t.x<-127. else'front'if t.y<-74. else'back'if t.y>74. else'bezel'if t.z>55. else'top')
            w,h=sizes[where]
            if where not in designs:
                designs[where]=E.Element('svg',xmlns="http://www.w3.org/2000/svg",width=str(w)+'mm',height=str(h)+'mm',viewBox=f"0 0 {w} {h}")
            mat=o.data.materials[0].name.split('| ')[-1]
            if mat=='PaleGold':color='#d7ab5b'
            elif mat=='Silk':color='#ffffff'
            else:color='#1e222a'
            item=E.SubElement(designs[where],'g',{'data-part':o.name,'fill':color})
            dg=bpy.context.evaluated_depsgraph_get()
            g=o.evaluated_get(dg);m=g.to_mesh()
            if o.type=='FONT':
                # Edges shared by two triangles are interior to the glyph.
                from collections import Counter
                all_edges=[(p.vertices[i-1],p.vertices[i])for p in m.polygons for i in range(len(p.vertices))]
                count=Counter(tuple(sorted(q))for q in all_edges)
                edge={u:v for u,v in all_edges if count[tuple(sorted((u,v)))]==1}
                assert len(edge)==sum(k==1 for k in count.values()),o.name
                paths=[]
                while edge:
                    first=next(iter(edge));u=first;ids=[u]
                    while True:
                        v=edge.pop(u)
                        if v==first:break
                        ids.append(v);u=v
                    paths.append(ids)
            else:
                paths=[list(p.vertices)for p in m.polygons if p.normal.z>.98]
            coords=lambda i:projections(o.matrix_world@m.vertices[i].co,x,where)
            outlines=[]
            for part in paths:
                pts=[coords(i)for i in part]
                if not all(.05<u<w-.05 and .05<v<h-.05 for u,v in pts):raise ValueError((o.name,part,pts))
                outlines.append('M'+'L'.join(f'{a:.4f} {b:.4f}'for a,b in pts)+'Z')
            if not outlines:raise ValueError(o.name)
            E.SubElement(item,'path',{'d':' '.join(outlines),'fill-rule':'nonzero'})
            g.to_mesh_clear()
        for where,d in designs.items():
            E.indent(d)
            E.ElementTree(d).write(path/(label+'-'+where+'.svg'),encoding='utf-8',xml_declaration=True)
