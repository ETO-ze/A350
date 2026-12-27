"""Dress the console using the released lead centres and the tested strap profiles."""
from core import *
from electronics import Body

def rope(name,points,r,mat,c,parent,n=4):
    q=bpy.data.curves.new(name,'CURVE')
    q.dimensions='3D';q.resolution_u=1;q.bevel_mode='ROUND';q.bevel_depth=K*r
    q.bevel_resolution=n;q.use_fill_caps=True
    sp=q.splines.new('POLY');sp.points.add(len(points)-1)
    sp.points.foreach_set('co', [f for pt in points for f in [K*pt[0],K*pt[1],K*pt[2],1.]])
    sp.use_smooth=True
    q.materials.append(material(mat))
    return obj(name,q,c,parent)

def terminate(ref,g,c,base):
    # This split into shell and exit fan represents the cable space above the header.
    b=Body();h=g['z']-g['z0'];w=g['w'];d=g['d'];n=g['n'];s=g['pitch']
    z=h*.54
    b.block('White',0,0,z*.5,w,d,z)
    b.block('Ivory',0,.35*d,z*.7,w*.43,.45*d,z*.65)
    for sign in (-1,1):
        b.block('White',sign*.42*w,0,z*.53,w*.11,d+.13,z*.93)
    for i in range(n):
        x=s*(i-(n-1)*.5)
        b.block('Tin',x,0,z,s*.57,d*.48,.07)
        b.tube('Crimson'if i==0 else'Rubber',x,0,(z+h)/2,s*.24,h-z+.04,14)
    o=piece(ref+'  |  '+g['housing'],b,c,base,.058)
    o.location=V((g['x'],g['y'],g['z0']));o.rotation_euler.z=radians(g['angle'])
    o['cable']=g['cable'];o['shell']=g['housing']
    return o

def install(c,base,patched=False):
    root=coll('06   |   Harness and restraints',c)
    inside=coll('06.1   |   Inter-board',root)
    outside=coll('06.2   |   Field pigtails',root)
    strain=coll('06.3   |   Ties',root)
    table=json.loads((ROOT/'enclosure/Termination.json').read_text(encoding='utf8'))
    loom=json.loads((WORK/'loom.json').read_text(encoding='utf8'))
    ties=json.loads((WORK/'ties.json').read_text(encoding='utf8'))
    for ref,g in table['plugs'].items():
        terminate(ref,g,inside if g['cable'].startswith('H')else outside,base)
    for k,w in loom.items():
        p=w['p'];r=w['r'];kind=k[:1]
        dest=inside if kind=='H' else outside
        o=rope(k+'  /  '+w['source']+'  >  '+w['dest'],p,r,w['color'],dest,base)
        for prop in ['source','dest','wireGap','partGap','minR','shellGap']:
            o[prop]=w[prop]
        o['cut_plane_length_mm']=table['length_mm'][k];o['bundle_OD_mm']=2*r
        if kind=='H':
            # Sleeve centre on a straight part of each bridge.
            v=[Vector(q)for q in p]
            a,b=(.45,.56)if k=='H01'else (.48,.59)
            rope(k+' sleeve',p[int(len(p)*a):int(len(p)*b)],r+.12,'Rubber',dest,base)
            for j in (a+.006,b-.019):
                ix=int(j*len(p));rope(k+' band',p[ix:ix+3],r+.15,'PaleGold',dest,base)
        else:
            x,y,z=p[-1];sg=1 if y>0 else -1
            b=Body()
            b.tube('Rubber',x,sg*84.5,z,r+.085,11.4,24,'Y')
            for j in [79.75,88.95]:
                b.tube('Champagne',x,sg*j,z,r+.106,.74,24,'Y')
            if not patched or k in ('P04','C01','C02'):
                b.tube('Ash',x,sg*93.04,z,r*.92,.083,24,'Y')
                for kx in (-1,1):
                    b.tube('Tin',x+r*kx*.41,sg*93.08,z,r*.225,.089,14,'Y')
            piece(k+' sleeve',b,dest,base,.012)
            text(k+' ID',k,(x,sg*84.5,z+r+.124),1.75,'Silk',dest,base,90)
    for key,d in ties.items():
        o=solid(key,d['v'],d['f'],'Rubber',strain,base,.045)
        o['cables']=', '.join(table['straps'][key[4:]]['cables'])
    return root
