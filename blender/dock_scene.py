"""Four loose-part gauges in three independent bench setups, no mechanism."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *

SURFACES={'M02':'Crimson','JG1':'Champagne','JG3':'Tray','JG4':'Ivory',
          'QDP':'Nickel','TM1':'Oxide','M03':'Steel','JG2':'Ruby',
          'EX1':'Oxide','EX2':'Oxide','REF_SURFACE':'Stone'}
CENTRES={'Screw':(-112.,14.,0.),'Pilot':(0.,-9.,0.),'Lift':(104.,22.,0.)}
# Local camera position, target, horizontal span, frame. Orthographic CAD views.
VIEWS={
    'Bench':((108,-440,294),(-10,3,42),354,1),
    'Screw':((-48,-172,90),(0,0,44),236,26),
    'Face':((.01,-15,243),(0,0,90),176,51),
    'Pilot':((74,-124,120),(0,0,15),208,76),
    'Lift':((90,-184,85),(0,0,30),173,138)}
def legends(data,c,parent,z):
    k=bpy.data.curves.new('JG1 | DXF MARK','CURVE')
    k.dimensions='3D';k.bevel_depth=.098*K;k.bevel_resolution=2;k.use_fill_caps=True
    k.materials.append(material('Ink'))
    for line in data:
        sp=k.splines.new('POLY')
        sp.points.add(len(line)-1)
        for p,(x,y)in zip(sp.points,line):p.co=(*V((x,y,z-.003)),1.)
    return obj('JG1 | laser artwork • illustration only',k,c,parent)

def make():
    sc=start()
    data=getdata('dock')
    sc.cycles.device='CPU'
    sc.render.threads_mode='FIXED';sc.render.threads=4
    sc.render.resolution_x=1440;sc.render.resolution_y=1080
    sc.render.image_settings.compression=65
    sc.render.use_persistent_data=False
    sc.frame_start=1;sc.frame_end=150
    sc['scope']='JG1 to JG4 • three separate bench setups • no OEM unit, power, load or pressure'
    material('Stone','57616A',.16,.40)
    material('Bench','DBDDDD',.06,.55)
    for key,d in data['groups'].items():
        c=coll(key+'  /  loose parts')
        parent=pivot(key,c)
        parent.location=V(CENTRES[key])
        if key=='Lift':
            tab=pivot('Lift / pull straight • 20.08 mm',c,parent)
            for t,h in [(1,0.),(110,0.),(136,20.08),(150,20.08)]:
                tab.location.z=h*K;tab.keyframe_insert(data_path='location',index=2,frame=t)
        for k,v in d.items():
            p=tab if key=='Lift' and k in ('M03','JG2','EX1','EX2')else parent
            m=solid(key+' / '+k,[[a/1e5 for a in row]for row in v['points']],v['faces'],SURFACES[k],c,p)
            m['part']=k;m['source']=key+'.step'
            rounds(m,.16 if k in ('REF_SURFACE','JG3')else .025 if k in ('M03','EX1','EX2','TM1')else .055,2)
        if key!='Lift':legends(data['lines'],c,parent,92.8 if key=='Screw'else 32.8)
        for ob in c.objects:
            if ob.type=='EMPTY':continue
            for t,visible in ((1,'Bench'),(26,'Screw'),(76,'Pilot'),(101,'Lift')):
                ob.hide_render=ob.hide_viewport=(visible not in ('Bench',key))
                ob.keyframe_insert(data_path='hide_render',frame=t)
                ob.keyframe_insert(data_path='hide_viewport',frame=t)
    c=coll('Views and softbox')
    stage(sc,c,-.10,4500.,'Bench')
    softbox(c,(-8.,0.,27.),255.,1.2)
    cams={}
    for key,(where,at,width,t)in VIEWS.items():
        d=Vector(CENTRES.get('Screw'if key=='Face'else key,(0.,0.,0.)))
        camera_key=camera('A350 · '+key,Vector(where)+d,Vector(at)+d,c,orth=width)
        cams[key]=camera_key
        c0=sc.timeline_markers.new(key,frame=101 if key=='Lift'else t)
        c0.camera=camera_key
    sc.frame_set(1);sc.camera=cams['Bench']
    sc.render.resolution_x=1920;sc.render.resolution_y=1080
    sc.render.filepath='//../build/blender/dock-run/'
    return sc,cams

def main(args):
    sc,cams=make()
    proof='proof'in args
    if not proof:write(sc,'A350-Dock.blend')
    for name,(_,_,_,fr)in VIEWS.items():
        if args and name not in args and 'all'not in args:continue
        sc.frame_set(fr)
        if sc.camera!=cams[name]:raise ValueError(name+' wrong marker')
        x,y=(1920,1080)if name=='Bench'else(1504,1128)
        # Tighter framing in the print-only 4:3 plate centred on the bridge.
        if name=='Face':cams[name].data.ortho_scale=136*.75*K
        elif name!='Bench':cams[name].data.ortho_scale*=.75
        sc.render.resolution_x=x;sc.render.resolution_y=y
        sc.render.resolution_percentage=40 if proof else 100
        sc.cycles.samples=6 if proof else 38
        sc.cycles.adaptive_threshold=.044 if proof else .022
        sc.render.filepath=str((WORK if proof else ART)/('Dock'+name+'.png'))
        bpy.ops.render.render(write_still=True)
        print('Dock',name,'done',flush=True)
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
