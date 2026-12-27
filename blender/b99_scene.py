"""Build the two-board assembly view or re-fit P1 for a board run. No interactive dependencies."""
import sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from electronics import Body,body_of
from arm_scene import build as robot,frame,pose
from mathutils import Quaternion

def populate(rows,label,parent,collection):
    for row in rows:
        body,p,theta,upward,r=body_of(label,row)
        name=label+' / '+row['Designator']+'  '+row['MPN']
        o=piece(name,body,collection,parent,r)
        o.location=V(p)
        o.rotation_euler=(0 if upward else pi,0,theta)
        for k in ['Designator','MPN','Manufacturer','LCSC','Layer','Footprint','Process','Pad1_net','Assembly_hint']:
            o[k]=row.get(k,'')
        o['article']=label

def plate_codes(d,items,c):
    for n,x0 in d['carrier_tags']:
        grid=d['markers'][str(n)]
        bg=items['ID'+str(n)]
        b=Body()
        for i,row in enumerate(grid):
            for j,white in enumerate(row):
                if not white:b.block('Ink',2*(j-2.5),2*(2.5-i),.211,2.,2.,.016)
        piece('ArUco #'+str(n),b,c,bg,0.)
def logo(d,parent,c):
    label='S2'if d['kind']=='S2'else'FIO'
    text('Carrier '+label,'B99',(-39.6,1.7,4.618),4.4,'Ink',c,parent)
    text('Carrier '+label+'   /   build',label+'   /   P1',(-39.6,-3.5,4.618),2.05,'Ink',c,parent)

def movement(name):
    if name.startswith('PB2.0')and name[-1]in '1234':return 18,48,146.
    if name in ('PB2','PB3')or name.startswith(('PB2.','ID')):return 49,87,108.
    if name.startswith('PN3-'):
        if '.'in name:return 88,116,77.
        if name.endswith('B'):return 117,137,50.
        return 169,184,18.
    if name=='Test-PCB':return 138,168,34.
    if name=='PB1':return 186,207,9.
    raise KeyError(name)

def translate(o,key):
    start,end,h=movement(key);t=o.location.z
    for k,dy in [(start,0.),(end,h),(440-end,h),(440-start,0.)]:
        o.location.z=t+dy*K
        o.keyframe_insert('location',index=2,frame=k)
    bag=o.animation_data.action.layers[0].strips[0].channelbags[0]
    for p in bag.fcurves[0].keyframe_points:
        p.interpolation='BEZIER';p.handle_left_type='AUTO_CLAMPED';p.handle_right_type='AUTO_CLAMPED'

def setup(sc):
    e=getdata('console')
    sc.name='A350   /   B99 service'
    for i,kind in enumerate(('S2','FIO')):
        d=getdata('B99-'+kind)
        models=loadmeshes(d)
        c=coll('0'+str(i+1)+'   /   B99 '+kind)
        ctr= -66 if not i else 66
        base=pivot(kind+'   |   Seam',c);base.location=V((ctr,0,40))
        pack=coll(kind+'   |   Carrier',c)
        bodies=coll(kind+'   |   Electrical parts',c)
        floor=coll(kind+'   |   Seat',c)
        tools=coll(kind+'   |   Retainers',c)
        marks=coll(kind+'   |   Plates',c)
        m=d['local'];loc=loadmeshes(m)
        section=place_part(m['items'][0],m,loc,floor,base)
        section.location.z=-40*K;section['scope']='Local W01 reference section only'
        text(kind+'   |   Bench index','B99    /    '+('01     S2' if not i else '02     FIO1'),(-1,-65.25,.018),4.7,'PaleGold',marks,section)
        items={}
        for row in d['items']:
            key=row['id'];p=row['part']
            if row['frame']=='0':
                if not key.startswith('Nest-T1-1')and key!='Mark33':continue
                o=place_part(row,d,models,floor,base)
                o.location-=V((-56.,217.,40.))
            else:
                col=tools if p.startswith(('PN3','SH'))else pack
                o=place_part(row,d,models,col,base)
                translate(o,key)
            o['build']=kind
            items[key]=o
        populate(e['boards'][kind],kind,items['Test-PCB'],bodies)
        plate_codes(d,items,marks)
        logo(d,items['PB2'],marks)
        # Replicate the lower datum decal even though an installed board hides it.
        b=Body()
        for y,line in enumerate(d['markers']['33']):
            for x,white in enumerate(line):
                if not white:b.block('Ink',2*(x-2.5),2*(2.5-y),.211,2.,2.,.016)
        piece(kind+'   |   Base code',b,marks,items['Mark33'],0.)
    studio=coll('90   /   Lighting and viewpoints')
    stage(sc,studio,-16.02,9800,'Studio')
    softbox(studio,(0,0,32),193.,.72)
    views={}
    for name,c,t,lens,ortho,ratio,tick in [
        ('B99Pair',(-92,-373,302),(0,0,13),53,None,1.55,1),
        ('B99Plan',(0.,0.,550.),(0.,0.,0.),65,279.,1.78,1),
        ('B99Motion',(-201.,-400.,273.),(0,0,75),57,373.,1.21,220),
        ('B99Stack',(275.,-284.,228.),(66.,0.,80.),64,243.,.91,220),
        ('B99S2',(-167.,-148.,164.),(-66.,0.,18.),49,None,1.12,1),
        ('B99FIO',(167.,-148.,164.),(66.,0.,18.),49,None,1.12,1),
        ('B99Low',(148,-219,52.),(66.,0.,21.),74,None,1.63,1)]:
        cam=camera(name,c,t,studio,lens,ortho)
        views[name]=(cam,ratio,tick)
    track=camera('B99   /   Service motion',(-175,-401,289),(0,0,25),studio,60,321.)
    for f,z,s in [(1,19,320),(18,19,320),(48,78.,378.),(390,78.,378.),(422,19,320),(440,19,320)]:
        track.location.z=K*(264+z)
        track.keyframe_insert('location',index=2,frame=f)
        track.data.ortho_scale=K*s;track.data.keyframe_insert('ortho_scale',frame=f)
    for i,name in [(1,'Both fitted'),(18,'Bridge bolts'),(49,'Handle assembly'),(88,'PCB screws'),(117,'Upper washers'),(138,'PCB'),(169,'Seat rings'),(186,'Red frame'),(220,'Exploded'),(232,'Assemble'),(422,'Fitted')]:
        sc.timeline_markers.new(name,frame=i)
    sc.render.resolution_x=1800;sc.render.resolution_y=1450
    sc.frame_start=1;sc.frame_end=440;sc.frame_set(1)
    sc.camera=track
    sc['scope']='B99 carriers, two independent board builds. Offline assembly illustration. Fastener rotations omitted.'
    sc['board_orientations']='S2 +90 deg, FIO1 0 deg. No cable connections to the transported boards.'
    return views

def station(sc,kind='S2'):
    d=getdata('arm')
    p=getdata('B99-'+kind)
    d['items']=[r for r in d['items']if r['frame']!='loadT1' and not r['id'].startswith('Nest-T1-')and r['id']not in ('Mark21','Mark31')]+p['items']
    d['parts'].update(p['parts']);d['markers']=p['markers'];d['witness']=p['witness'];d['carrier_tags']=p['carrier_tags']
    d['parts']={k:v for k,v in d['parts'].items() if any(t['part']==k for t in d['items'])}
    cams,parts,a,items=robot(sc,d,False)
    c=coll('17   |   B99 '+kind)
    populate(getdata('console')['boards'][kind],kind,items['Test-PCB'],c)
    logo(p,items['PB2'],c)
    more=coll('92   |   B99 views')
    sc.name='A350   /   B99 '+kind
    sc['scope']='Board build '+kind+' on T1. Sampled trajectory in B99/Motion.json. No contact or load simulation.'
    sc['ids']='Board tag pair 13 + '+str(p['carrier_tags'][1][0])+'. T1 nest 33 to 23.'
    def at(t):return frame(t)
    view={}
    for key,eye,tgt,lens,ratio,t in [
       ('BoardPick',(-301,409,205),(-56,217,66),51,1.38,3450),
       ('BoardCarry',(-452,32,284),(-131,204,198),55,1.31,3730),
       ('BoardDrop',(-475,-21,169),(-214,155,51),55,1.23,4290),
       ('BoardFeed',(-124,135,327),(-56,217,19),54,1.2,0)]:
        v=camera(key,eye,tgt,more,lens)
        view[key]=(v,ratio,at(t))
    view['BoardEye']=(camera('BoardEye',(-197.,354.,137.),(-56.,217.,60.),more,56),1.36,at(3450))
    sc.frame_set(864);sc.camera=view['BoardPick'][0]
    sc.render.resolution_x=1920;sc.render.resolution_y=1324
    return view

def main():
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    proof='proof'in args;save='write'in args;full='station'in args
    sc=start()
    views=station(sc,'FIO'if 'fio'in args else'S2')if full else setup(sc)
    shots=set(args)-{'proof','write','station','fio','skip'}
    if save:
        sc.render.filepath='//renders/B99-'
        file='A350-B99'+(('-FIO'if 'fio'in args else'-Station')if full else'')+'.blend'
        write(sc,file)
    if 'skip'in args:return
    for name,(cam,ratio,tick)in views.items():
        if shots and name not in shots:continue
        width=(810 if proof else 2060)if ratio>=1 else (730 if proof else 1800)
        if not full:
            for layer in [a for a in sc.collection.children if 'B99 'in a.name]:
                layer.hide_render=('FIO'in layer.name and name=='B99S2')or ('S2'in layer.name and name in ('B99FIO','B99Low','B99Stack'))
        pose(sc,tick)
        render(sc,cam,name,width,2*round(width/ratio*.5),12 if proof else 70,proof)
if __name__=='__main__':main()
