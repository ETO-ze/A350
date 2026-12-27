"""Two-board service console, animated covers, removable indicator bezels.
blender --background --factory-startup --python-exit-code 1 --python blender/console_scene.py -- proof
"""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core import *
from electronics import body_of,Body
from wiring import install
from marking import labels,draw
def wordmark(c,parent,x,y,subtitle,fio):
    # Separate print layer, never a hole, ready for translation to a transfer sheet.
    labels(x,fio,c,parent)
    z=55.52
    text(subtitle+' title',subtitle,(x,y-3.42,z),4.46,'Basalt',c,parent)
    text(subtitle+' revision','A350   /   P1',(x,27.5,z),3.22,'Basalt',c,parent)
    text(subtitle+' front','FIELD     /     24 V DC' if fio else 'CONTROL     /     24 V DC',
        (x,-74.037,44.1),4.7,'PaleGold',c,parent,rotation=(pi/2,0,0))
    text(subtitle+' panel','02     /     ACTUATORS' if fio else '01     /     COMPUTE',
        (x,-64,52.536),3.1,'Silk',c,parent)
    # Open chevron mark, same geometry on top silkscreen and housing.
    x0=x;y0=43.2
    b=Body()
    def line(u,v,p,q,w):
        b.stripe('PaleGold',x0+(u+p)/2,y0+(v+q)/2,52.55,math.atan2(q-v,p-u),math.hypot(u-p,v-q),w,.035)
    for sg in (-1,1):
        line(8*sg,0,.86*sg,13.,1.36)
        line(4.6*sg,0,0,8.4,1.03)
        line(sg*4.2,.23,sg*8.5,.23,1.11)
    line(-1.03,13,1.03,13,1.11)
    line(-1.55,1.84,1.55,1.84,1.0)
    piece(subtitle+' / badge',b,c,parent,.0)
def animate_lift(o,curves):
    for tick,h in curves:
        o.location.z=K*h;o.keyframe_insert('location',index=2,frame=tick)
def studio(variant='console'):
    sc=start()
    d=getdata(variant)
    patched=variant=='patch'
    c=coll('00   |   Console root')
    base=pivot('A350   /   service chassis',c)
    models=loadmeshes(d)
    tray=coll('01   |   E01 and posts',c)
    pcbs={};children={};top={};rig={};caps={}
    for j,p in enumerate(['S2','FIO']):
        pcbs[p]=coll(('02'if not j else '03')+'   |   '+p+' assembly',c)
        children[p]=coll(p+'   |   component placement',pcbs[p])
        top[p]=coll(('04'if not j else '05')+'   |   '+p+' canopy',c)
        cover=pivot(p+'   |   lift',top[p],base)
        fast=pivot(p+'   |   loose screws',top[p],cover)
        gold=pivot(p+'   |   outer frame',top[p],cover)
        lens=pivot(p+'   |   sight window',top[p],cover)
        rig[p]=(cover,fast,gold,lens)
        animate_lift(cover,[(1,0),(27,0),(78,91),(155,91),(208,0),(230,0)])
        animate_lift(fast,[(1,0),(27,31),(180,31),(208,31),(228,0)])
        animate_lift(gold,[(1,0),(78,0),(115,55),(130,55),(155,0)])
        animate_lift(lens,[(1,0),(78,0),(115,27),(130,27),(155,0)])
    rack=coll('07   |   Low voltage marshalling',c) if patched else None
    boards={}
    for item in d['items']:
        i=item['id'];st=int(item['stage'][:2]);p='FIO' if 'FIO'in i or i.startswith('E12')else'S2'
        if st>=6:target=rack;parent=base
        elif st<3 or i.startswith('Boot-'):target=tray;parent=base
        elif st==3:target=pcbs[p];parent=base
        else:
            target=top[p];cover,fast,gold,lens=rig[p]
            if i.startswith('Trim-'):parent=gold
            elif i.startswith('Lens-'):parent=lens
            elif st==5:parent=fast
            else:parent=cover
        o=place_part(item,d,models,target,parent)
        if i in ('S2','FIO'):boards[i]=o
    for label,rs in d['boards'].items():
        for row in rs:
            shape,point,theta,upright,fillet=body_of(label,row)
            key=label+' / '+row['Designator']+'   '+row['MPN']
            new=piece(key,shape,children[label],boards[label],fillet)
            new.location=V(point)
            new.rotation_euler=(0 if upright else pi,0,theta)
            for name in ['Designator','MPN','Manufacturer','LCSC','Layer','Footprint','Process','Pad1_net','Assembly_hint']:
                new[name]=row.get(name,'')
    for i,label in enumerate(('S2','FIO')):
        a=top[label];x=64 if i else -64
        # Keep face labels with the lid. Window labels are parented to the metal plate.
        wordmark(a,rig[label][0],x,0,'FIO1   /   VALVE BANK' if i else 'S2   /   MOTION',i)
        for t in list(a.objects):
            if t.name.endswith((' title',' revision')):t.parent=rig[label][2]
    loom=install(c,base,patched)
    if patched:
        from patch_scene import termination
        termination(d,rack,base)
    l=coll('90   |   Studio')
    stage(sc,l,-19.035 if patched else -7.035,6300)
    softbox(l,(0.,0.,23.),386. if patched else 254.,.64)
    picture=camera('01   /   Front and top',(-190,-430,405),(0.,0.,27.),l,61.)
    full=camera('02   /   Remove lids',(-283,-525,377),(0.,0.,98.),l,48.)
    inspect=camera('03   /   Electronics',(0.,-194.,494.),(0.,0.,16.),l,61.)
    fio=camera('04   /   FIO1',(64.,-102.,212.),(64.,0.,19.),l,60.)
    access=camera('05   /   Front sockets',(-242.,-458.,143.),(0.,0.,22.),l,60.)
    tracked=camera('00   /   Service travel',(-190,-430,405),(0,0,27),l,56.)
    for frame,cam,focal in [(1,picture,56.),(25,picture,51.),(78,full,47.),(160,full,47.),(205,picture,51.),(230,picture,56.)]:
        tracked.location=cam.location
        tracked.rotation_euler=cam.rotation_euler
        tracked.data.lens=focal
        tracked.keyframe_insert('location',frame=frame);tracked.keyframe_insert('rotation_euler',frame=frame)
        tracked.data.keyframe_insert('lens',frame=frame)
    loomcam=camera('06   /   Loom',(-58.,-293.,528.),(0.,0.,16.),l,60.)
    sc.camera=tracked;sc.frame_start=1;sc.frame_end=230;sc.render.fps=25;sc.frame_set(1)
    sc.render.resolution_x=1800;sc.render.resolution_y=1200
    for frame,title in [(1,'CLOSED'),(27,'POST SCREWS'),(78,'COVERS'),(115,'LENSES'),(155,'COVERS'),(228,'CLOSED')]:
        sc.timeline_markers.new(title,frame=frame)
    return sc,[picture,full,inspect,fio,access,loomcam],top,loom
def main():
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    sc,cams,top,loom=studio()
    draw(sc,top)
    proof='proof'in args; shots=set(args)-{'proof','write'}
    if not proof or 'write'in args:write(sc,'A350-Control.blend')
    for ix,name,frame in [(0,'Console',1),(1,'Service',116),(2,'Inside',1),(3,'FIO1',1),(4,'Access',1),(5,'Loom',1)]:
        if shots and name not in shots:continue
        for t in top.values():t.hide_render=ix in [2,3,5]
        loom.hide_render=ix in [0,2,3]
        ratio=1.13 if ix==3 else 1.56
        width=1060 if proof else 2100
        render(sc,cams[ix],name,width,2*round(width/ratio/2),12 if proof else 76,proof,frame)
if __name__=='__main__':main()
