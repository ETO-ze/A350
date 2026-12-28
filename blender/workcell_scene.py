"""Combine the checked mechanism, support and remote utilities on a shared datum.

Only the arm runs here. Cabinet service keys are frozen in their installed pose.
Shading changes are optical. Do not derive stock sizes from the bevel modifiers.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from core import *
from wiring import rope

def transfer(which='transfer'):
    data=getdata(which);top=coll('A350    /    Under-table breakout')
    body=coll('H01    |   Split guides',top);cable=coll('H02    |   Harness',top)
    for a in data['guides']:
        col=material('H | '+a['hex'],a['hex'],.36 if a['kind']=='guide-screw'else .02,.41,.06)
        t=solid(a['id']+'   /   '+a['part'],a['v'],a['f'],col,body,bevel=.07)
        t['guide_id']=a['id'];t['guide_part']=a['part']
    for a in data['wires']:
        m='H | '+a['hex'];material(m,a['hex'],.02,.32,.14)
        t=rope(a['id']+'   /   '+a['split']+' to '+a['target'],a['v'],a['od']/2,m,cable,None,4)
        t['wire_H']=a['id'];t['cut_id']=a['cut'];t['nominal_mm']=a['length'];t['OD']=a['od']
    return top

def cyclorama(art):
    p=[(2150.,-900.05),(2700.,-900.05)]
    for j in range(1,33):
        r=pi*j/64
        p.append((2700+2180*sin(r),-900.05+2180*(1-cos(r))))
    p.append((4880,5690))
    n=160
    v=[(r*cos(2*pi*i/n),r*sin(2*pi*i/n)+150.,z)for r,z in p for i in range(n)]
    f=[tuple(range(n))]
    for j in range(len(p)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            f.append((a,b,b+n,a+n))
    material('Sweep','a2a9b6',0.,.72)
    o=solid('Infinite cove',v,f,'Sweep',art)
    o.hide_select=True

def assemble(sc=None):
    integrated=sc is not None
    if not integrated:
        bpy.ops.wm.open_mainfile(filepath=str(OUT/'A350-Station-Vision.blend'),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
    sc.frame_set(1)
    old=next(c for c in sc.collection.children if c.name.endswith('Light and lens'))
    arm=next(c for c in sc.collection.children if c.name.endswith('Cell 01'))
    for o in list(old.objects):
        if o.type!='CAMERA':bpy.data.objects.remove(o,do_unlink=True)
    old.name='90   |   Arm cameras'
    bpy.data.objects.remove(bpy.data.objects['Bench openings'],do_unlink=True)
    with bpy.data.libraries.load(str(OUT/'A350-Cabinet.blend'),relative=True,link=False)as (src,dst):
        dst.collections=[n for n in src.collections if n.endswith('Console root')or n.startswith(('CP01   |','CP02   |'))]
    assert len(dst.collections)==3
    cabinet=coll('A350    /    Utilities')
    for c in dst.collections:cabinet.children.link(c)
    sc.frame_set(1)
    locks=0
    for o in cabinet.all_objects:
        if o.animation_data and o.animation_data.action:
            mat=o.matrix_basis.copy()
            o.animation_data_clear();o.matrix_basis=mat;locks+=1
    assert locks==8
    frame=coll('A350    /    Weldment & table')
    groups={k:coll(name,frame)for k,name in [('SHS','F01    |   Tubes'),('plate','F02    |   Welded plates'),
       ('boss','F03    |   Threaded seats'),('sleeve','F04    |   Crush sleeves'),('clamp','F05    |   Deck bolts'),
       ('top','F06    |   W30-F'),('panel','F07    |   Plate bolts'),('bench','F08    |   Feedthroughs & W21 bolts')]}
    material('Ruby powder','9d0e21',.32,.405,.055)
    for a in getdata('stand'):
        k=a['ref'];code=a['code'];kind=a['kind'];col=a['col']
        cmf={'W30-F':'Ash','F18':'Ruby powder','F11':'Crimson','F12':'Basalt','F14':'Ruby','F15':'Champagne',
             'F16':'Nickel','F10':'Ash','FS8':'Oxide','FS6':'Oxide','FW8':'Nickel','FW6N':'Nickel',
             'FW6':'Nickel','FN8':'Nickel','S8':'Oxide','G-':'Rubber'}.get(code,'Basalt')
        t=solid(k+'   /   '+code,a['v'],a['f'],cmf,groups[kind],bevel=.0 if code in ('W30-F','G-')else (.106 if kind in ('panel','clamp')else .28))
        t['stand_id']=k;t['drawing']=code;t['kind']=kind;t['drawing_colour']=col
    tray=transfer('transfer-q1'if integrated else'transfer')
    art=coll('91   |   Survey cameras & light')
    cyclorama(art)
    softbox(art,(0.,106.,58.),1140.,.88)
    light('Air softbox',(-250,220,-483),(-1330,886,-410),684,2670,(.9,.92,1.),art,460)
    light('Control fill',(-25,25,-410),(955,-1070,-427),680,2330,(1.,.95,.86),art,400)
    light('Panel bounce',(-385,75,-510),(-822,-869,-670),534,900,(1.,.95,.93),art,230)
    light('Upper rim',(20,165,320),(-920,940,1308),480,6400,(.88,.92,1.),art,1060)
    lights=coll('92   |   Harness inspection')
    light('Inspection / A',(-465,-85,-142),(-540,-300,-363),210,133,(1.,.92,.81),lights,95)
    light('Inspection / B',(-465,-85,-142),(-232,-80,-211),117,92,(.80,.89,1.),lights,203)
    light('Inspection / C',(135,480,-155),(230,254,-519),292,372,(1.,.96,.88),lights,250)
    views=[
     ('HPower',(-476,-292,-217),(-468,-59,-164),43.,None,1.54),
     ('HRoute',(-364,-311,-302),(-472,-67,-156),51.,None,1.36),
     ('HVideo',(-80,258,-518),(160,455,-220),30.8,None,1.45),
     ('HGuide',(-401,-260,-255),(-502,-101,-128),72.,None,1.36),
     ('Workcell',(-1990.,-2630.,1040.),(-10.,119.,-101.),54.,None,.96),
     ('Chassis',(-1750,-2530,755),(0,140,-490),68.,1870.,1.27),
     ('Weldment',(-2050,-2210,1150),(0,161,-499),62.,1885.,1.19),
     ('FFront',(0.,-2230,-427),(0.,0.,-490),74.,1400.,1.47),
     ('FSide',(-2090.,158.,-433.),(-371.,158.,-492.),71.,1200.,1.29),
     ('FSlot',(-955.,-560.,-250.),(-468.,38.,-193.),64.,None,1.44),
     ('FBench',(0.,138.,2350),(0.,150.,-88.),65.,1420.,1.225),
     ('FClamp',(-850.,-630.,126.),(-503.,-259.,-145.),70.,None,1.34),
     ('FrontFull',(-375.,-3240.,691.),(0,160,-71),54.,None,.86)]
    cams={name:(camera('Cell   /   '+name,pt,ctr,art,f,w),ratio)for name,pt,ctr,f,w,ratio in views}
    sc.name='A350    /    Integrated cell'
    sc['scope']='Arm and utilities on the F frame. Nominal mechanical assembly only. No guarding, site services or floor anchors.'
    sc['routes']='21 under-table electrical runs, 30 terminal services, 5 feedthroughs. 26 CR4 entries use nominal arcs at the channel wall. In-duct wiring is not modeled.'
    sc.camera=cams['Workcell'][0];sc.render.resolution_x=1920;sc.render.resolution_y=2000
    sc.render.filepath='//renders/Workcell-'
    sc.frame_set(876)
    lights.hide_render=True;lights.hide_viewport=True
    return sc,cams,groups,arm,cabinet,tray,lights

def main():
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    proof='proof'in args;save='write'in args;shots=set(args)-{'proof','write'}
    sc,cams,groups,arm,cabinet,tray,lights=assemble()
    if save:
        assert all(Path(p).name=='A350-Cabinet.blend' for p in bpy.utils.blend_paths(absolute=True,packed=False) if p)
        assert not any(o.library for o in sc.objects)
        view(sc)
        sc.cycles.device='CPU'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'A350-Workcell.blend'),compress=True,relative_remap=False)
    print('Workcell',len(sc.objects),len(cabinet.all_objects),len(arm.all_objects),flush=True)
    for name,(cam,ratio)in cams.items():
        if shots and name not in shots:continue
        arm.hide_render=name not in ('Workcell','FrontFull','FSlot') and not name.startswith('H')
        cabinet.hide_render=name in ('Weldment','FBench','FClamp')
        groups['panel'].hide_render=cabinet.hide_render
        tray.hide_render=cabinet.hide_render
        lights.hide_render=not name.startswith('H')
        for k in ['clamp','top','bench','sleeve']:groups[k].hide_render=name=='Weldment'
        for o in groups['bench'].objects:o.hide_render=arm.hide_render and o['drawing']=='S8'
        if name in ('FBench','FClamp'):groups['bench'].hide_render=True
        width=(810 if proof else (2400 if name in ('Workcell','FrontFull')else 2100))
        render(sc,cam,name,width,2*round(width/ratio*.5),12 if proof else 72,proof)
if __name__=='__main__':main()
