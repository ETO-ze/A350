"""R1 alternatives. Bench service and a complete P1 station with a chosen load."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from arm_scene import build as robot,pose,frame
from electronics import Body

def lift(k):
    if k=='P02'or k.startswith('P01'):return
    if '.'in k:return (14,48,102. if k.startswith('P15')else (82. if k.startswith('P12')else 50.))
    if k=='P12':return (50,79,47.)
    if k=='P11':return (82,110,21.)
    if k.startswith('P16'):return (112,143,21.)
    if k.startswith('P15'):return (50,79,57.)
    if k.startswith('P14'):
        n=int(k[-1])
        return (82+32*(3-n),110+32*(3-n),14.*n)
    raise KeyError(k)

def offset_keys(o,key):
    changes=lift(key)
    if not changes:return
    a,b,h=changes;z=o.location.z
    for t,d in [(a,0.),(b,h),(400-b,h),(400-a,0.)]:
        o.location.z=z+d*K
        o.keyframe_insert('location',index=2,frame=t)
    bag=o.animation_data.action.layers[0].strips[0].channelbags[0]
    for p in bag.fcurves[0].keyframe_points:
        p.interpolation='BEZIER';p.handle_left_type='AUTO_CLAMPED';p.handle_right_type='AUTO_CLAMPED'

def service(sc):
    sc.name='A350   /   R1 service'
    grid=getdata('arm')['markers']['11']
    for i,label in enumerate(('P11','300g')):
        c=coll(('01   /   Parts bin'if not i else '02   /   Symmetric test load'))
        d=getdata('Balance-'+label);models=loadmeshes(d)
        a=pivot(label+' / handle datum',c)
        a.location=V((-54 if not i else 54,0,27))
        for r in d['items']:
            k=r['id'];o=place_part(r,d,models,c,a);o['build']=label
            offset_keys(o,k)
            if r['part']=='P14'and k[-1]=='2':
                o.material_slots[0].link='OBJECT'
                o.material_slots[0].material=material('Nickel')
            if r['part']=='P15':
                text(k+'   /   mark','P15   /   R1',(0.,0.,2.016),2.4,'Ink',c,o)
        b=Body();b.block('Flag',-24,0,-21.98,16,16,.032)
        for y,line in enumerate(grid):
            for x,white in enumerate(line):
                if not white:b.block('Ink',-24+2*(x-2.5),2*(2.5-y),-21.954,2.,2.,.016)
        piece(label+'   /   ArUco 11',b,c,a,0.)
        # A display stand, neither a production support nor a scale.
        b=Body();b.block('Basalt',0.,-3.,-29.,98.,91.,4.)
        b.block('Ruby',-40.,-40.,-26.96,7.,3.7,.04)
        plate=piece(label+'   /   Display',b,c,a,.56)
        plate['scope']='Illustration only'
        text(label+'   /   key',('01     PARTS     /     P11'if not i else'02     LOAD     /     300 g'),(1.,-40.,-26.95),4.,'PaleGold',c,a)
    studio=coll('90   /   Light and views')
    stage(sc,studio,-4.01,18000,'Studio')
    softbox(studio,(0,0,22),156,.8)
    views={}
    for name,eye,target,lens,ortho,ratio,t in [
        ('BalancePair',(-76.,-302.,239.),(0.,-5.,14.),52,None,1.6,1),
        ('BalanceTop',(0.,0.,405.),(0.,-3.,0.),65,225.,1.93,1),
        ('BalanceLift',(-110.,-394.,240.),(0.,0.,62.),62,273.,1.3,197),
        ('BalanceBox',(-161.,-123.,114.),(-54.,-4.,12.),58,None,1.3,1),
        ('BalanceTie',(180.,-129.,116.),(54.,-4.,18.),61,None,1.25,1)]:
        v=camera(name,eye,target,studio,lens,ortho)
        if name=='BalanceTop':v.rotation_euler=(0.,0.,0.)
        views[name]=(v,ratio,t)
    track=camera('R1   /   Paired motion',(-89.,-393.,257.),(0.,0.,9.),studio,60,264.)
    for t,z,zf in [(1,9,269),(13,9,269),(48,62,288),(354,62,288),(387,9,269),(400,9,269)]:
        track.location.z=(248.+z)*K
        track.keyframe_insert('location',index=2,frame=t)
        track.data.ortho_scale=zf*K;track.data.keyframe_insert('ortho_scale',frame=t)
    for f,name in [(1,'Assembled'),(14,'Clamping screws'),(50,'Lid and cover plates'),
        (82,'Parts bin and top bars'),(114,'Counterplates and middle bars'),(146,'Bottom bars'),
        (200,'Alternative assemblies'),(226,'Refit'),(386,'Assembled again')]:
        sc.timeline_markers.new(name,frame=f)
    sc.camera=track;sc.frame_start=1;sc.frame_end=400;sc.frame_set(1)
    sc.render.resolution_x=1840;sc.render.resolution_y=1540
    sc['scope']='Independent carriers. One pair of P16 at left. Nominal 299.842 g from six P14 at right. No physical testing. Display plinths excluded from BOM.'
    return views

def station(sc,label,both=False):
    d=getdata('arm');p=getdata('Balance-'+label)
    d['items']=[r for r in d['items']if r['frame']!='loadT1']+p['items']
    d['parts'].update(p['parts'])
    d['parts']={k:v for k,v in d['parts'].items()if any(r['part']==k for r in d['items'])}
    cams,groups,roots,items=robot(sc,d,False)
    c=coll('91   /   Load views')
    sc.name='A350   /   R1 '+label
    sc['scope']='Kinematic replay only. R1 carrier '+label+'. See mechanical/Grip for assumptions.'
    load=coll('20   /   '+label)
    for r in p['items']:
        k=r['id'];o=items[k];o['build']=label
        for parent in list(o.users_collection):parent.objects.unlink(o)
        load.objects.link(o)
        if r['part']=='P14' and k[-1]=='2':
            o.material_slots[0].link='OBJECT';o.material_slots[0].material=material('Nickel')
        if r['part']=='P15':text(k+'   /   mark','P15   /   R1',(0.,0.,2.016),2.4,'Ink',load,o)
    if both:
        assert label=='300g'
        tray=coll('21   /   P11')
        second=getdata('Balance-P11');mesh=loadmeshes(second)
        for r in second['items']:
            o=place_part(r,second,mesh,tray,roots['loadT1']);o['build']='P11'
        sc.name='A350   /   R1 station'
        first=sc.view_layers[0];first.name='300 g   /   P14'
        daily=sc.view_layers.new(name='Parts   /   P11')
        first.layer_collection.children[tray.name].exclude=True
        daily.layer_collection.children[load.name].exclude=True
        daily.use=False
        sc['scope']='View layers show alternatives on the same TCP. 300 g and Parts. Only 300 g renders by default. Kinematics, no grip certification.'
        sc['layers']='Choose layer for editing. To render the second build, switch Use for Rendering to the Parts view layer only.'
    keys={}
    for name,eye,at,lens,ratio,t in [
        ('LoadPick',(-193.,35.,163.),(-56.,217.,63.),57.,1.31,3410),
        ('LoadCarry',(-375.,36.,249.),(-131.,204.,182.),62.,1.47,3730),
        ('LoadSeat',(-390.,-40.,140.),(-214.,155.,44.),59.,1.27,4300)]:
        keys[name]=(camera(name,eye,at,c,lens),ratio,frame(t))
    sc.camera=keys['LoadPick'][0];pose(sc,frame(3410))
    sc.render.resolution_x=1920;sc.render.resolution_y=1440
    return keys

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    proof='proof'in args
    full='station'in args
    label=next((a for a in args if a.startswith(('P11','100g','200g','300g'))),'300g')
    both='both'in args
    before=set(args)-{'write','proof','skip','station','both',label}
    sc=start();views=station(sc,label,both)if full else service(sc)
    if 'write'in args:
        dest='A350-R1-'+('Station'if both else label) if full else 'A350-Balance'
        sc.render.filepath='//renders/'+dest+'-'
        write(sc,dest+'.blend')
    if 'skip'not in args:
        for name,(cam,ratio,t)in views.items():
            if before and name not in before:continue
            if not full:
                for child in sc.collection.children:
                    if child.name.startswith(('01','02')):
                        child.hide_render=(name=='BalanceBox'and child.name.startswith('02'))or(name=='BalanceTie'and child.name.startswith('01'))
            w=778 if proof else 2000
            pose(sc,t);render(sc,cam,name,w,2*round(w/ratio*.5),10 if proof else 56,proof)
