"""A350 | Y11 cold assembly, isolated fastener movements and section views.
Frame 1–29 is a cutaway. A new shot starts at frame 30 with lid and hardware
exploded. P0, P1 and K18 switch in by view. No cable is pulled through a part.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from strand_scene import curve
import numpy as np
SHOTS=[
 (1,  'Y11Seat',   (-23.,-160.,144.),(-50.,-116.,40.),65.,1.43),
 (30, 'Y11Separate',(73.,-218.,121.),(-55.,-117.,46.),135.,1.19),
 (81, 'Y11Key',    (42.,-190.,131.),(-50.,-117.,46.),75.,1.50),
 (131,'Y11Bolt',   (54.,-146.,89.),(-49.,-117.,46.),94.,1.48),
 (192,'Y11Thread', (93.,-53.,56.),(-49.,-117.,40.),63.,1.47),
 (236,'Y11Lid',    (27.,-179.,148.),(-49.,-117.,41.),71.,1.53),
 (304,'Y11Wire',   (-28.,-128.,261.),(-38.,-89.,44.),167.,1.35),
 (345,'Y11Placed', (42.,-137.,273.),(-33.,-96.,38.),172.,1.37)]
ENDS=395
def source():
    with gzip.open(WORK/'Y11.json.gz','rt',encoding='utf8') as f:return json.load(f)
def switch(o,first):
    if first<=1:return
    for t,hide in [(1,True),(first-1,True),(first,False)]:
        o.hide_render=o.hide_viewport=hide
        for k in ('hide_render','hide_viewport'):o.keyframe_insert(k,frame=t)
def travel(k):
    if k=='K17Z':return [(30,17.),(72,17.),(108,0.)]
    if k.startswith('Y11-N'):return [(30,-11.),(40,-11.),(66,0.)]
    if k.startswith('Y11-W'):return [(30,24.),(112,24.),(129,0.)]
    if k.startswith('Y11-M'):
        a=[(30,42.),(132,42.),(150,5.60)]
        return a+([(151,5.60),(188,2.60),(237,2.60),(263,0.)]if k.endswith('1')else
                [(192,5.60),(229,2.60),(267,2.60),(293,0.)])
    return []
def place(k,src,group,old):
    both=k in ('Y11-H','Y11-L')
    mat='Ink'if both else 'Basalt'if k=='K17Y'else 'Ruby'if k in ('K17Z','K18-2','K21-1')else (
        'Rubber'if k=='K03'else 'Champagne'if k=='M1'else 'Nickel'if k.startswith('Y11-N')else 'Steel')
    screw=k.startswith('Y11-M')
    origin=np.array([-49.,-133.5 if k.endswith('1')else-100.5,45.20])if screw else np.zeros(3)
    o=solid(k,np.asarray(src['v'])-origin,src['f'],mat,group,bevel=.06 if not old else .08)
    o['station_ref']=k
    if both:o['scope']='Envelope only | finished insulation included'
    for frame,dz in travel(k):
        o.location=V(origin+[0.,0.,dz])
        o.keyframe_insert('location',frame=frame)
        if screw:
            o.rotation_euler.z=(min(5.60,dz)-5.60)*4.*pi
            o.keyframe_insert('rotation_euler',frame=frame)
    if screw:
        for layer in o.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for f in bag.fcurves:
                        for p in f.keyframe_points:p.interpolation='LINEAR'
    first=304 if k=='K03' else 345 if old and k!='M1' else 30 if travel(k)else 1
    switch(o,first)
def build():
    sc=start()
    sc.name='A350    /    Y11    /    Pedestal CAN'
    sc['revision']='Fixed subassembly • M3×16 • drawing envelope • fasteners at 0.5 mm/rev'
    sc.frame_start=1;sc.frame_end=ENDS
    sc.render.resolution_x=1920;sc.render.resolution_y=1280
    d=source()
    sc['drawing_id']=d['drawing']
    base=coll('01     /    K17Y  +  K17Z')
    drive=coll('02     /    M3 × 16   +   captive nuts')
    signal=coll('03     /    C01  •  Y11  •  M1')
    direct=coll('04     /    48-1   +   K03')
    trunk=coll('05     /    P0   +   P1 entry')
    fixed=coll('06     /    Installation datums')
    for k,v in d['new'].items():
        group=base if k.startswith('K')else signal if k in ('Y11-H','Y11-L')else drive
        place(k,v,group,False)
    for k,v in d['existing'].items():place(k,v,direct if k=='K03'else fixed,True)
    for k,v in d['leads'].items():
        a='C01'in k or k.startswith('Y11-')
        b=k.endswith(('AX-01','AX-02'))
        group=signal if a else direct if b else trunk
        coat='Polymer   /   '+v['col'].upper()
        material(coat,v['col'],.054,.39,.12)
        t=np.array(v['t'],float)
        o=curve(k,v['d']*.5,coat,t,group)
        o.name=k+'    /    '+('Y11'if a else 'M1'if b else 'trunk')
        o['path_id']=k;o['OD_mm']=v['d']
        switch(o,1 if a else 304 if b else 345)
    studio=coll('90     /    Studio')
    softbox(studio,(-48.,-110.,44.),81.,1.12)
    stage(sc,studio,-9.,6000,'Studio')
    shots={}
    for i,(n,k,p,a,width,aspect)in enumerate(SHOTS,1):
        cam=camera(f'{i:02}  /  '+k,p,a,studio,orth=width*max(1.,1.5/aspect))
        m=sc.timeline_markers.new(k,frame=n);m.camera=cam
        shots[k]=(cam,aspect,n)
    sc.camera=shots['Y11Seat'][0]
    sc.frame_set(1)
    return sc,shots
def main():
    sc,shots=build()
    args=set(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else ())
    if 'write'in args:write(sc,'A350-Y11.blend')
    if 'skip'in args:return
    proof='proof'in args
    pick={'Y11Key':90,'Y11Bolt':141,'Y11Thread':218,'Y11Lid':300}
    for k,(cam,aspect,n)in shots.items():
        if args-{'write','proof'}and k not in args:continue
        width=720 if proof else 2160
        cam.data.ortho_scale/=max(1.,1.5/aspect)
        render(sc,cam,k,width,round(width/aspect/2)*2,12 if proof else 72,proof,frame=pick.get(k,n))
if __name__=='__main__':main()
