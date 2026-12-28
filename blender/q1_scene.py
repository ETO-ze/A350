"""Factory-startup only. Build a new, packed Q1-C workcell, separate from P1."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core import *
from b99_scene import populate,logo
from arm_scene import build,frame,pose
from c6_scene import graphics
from workcell_scene import assemble

def merge(profile):
    d=getdata('Q1C-Track')
    d.update(getdata('Q1C-Rig'))
    v=getdata('Q1C-'+profile)
    d['items'].extend(v['items']);d['parts'].update(v['parts'])
    for k in ('markers','witness','carrier_tags','kind','ink'):
        if k in v:d[k]=v[k]
    assert len(d['items'])==len(set(a['id']for a in d['items']))
    assert 'M01'not in d['parts']and 'M01-AXIS-ONLY'in d['parts']
    assert len(d['wires'])==29 and len(d['breakout'])==22
    return d
def deck(sc,profile='C6'):
    d=merge(profile)
    _,_,a,items=build(sc,d,False)
    if profile=='C6':
        graphics(d,coll('17   |   C6'),items)
    elif profile.startswith('B99-'):
        label=profile.split('-')[1]
        c=coll('17   |   '+profile)
        populate(getdata('console')['boards'][label],label,items['Test-PCB'],c)
        logo(d,items['PB2'],c)
    return a,items
# Keyed to the 100 Hz trajectory in simulation/data/cycle.csv.
SHOTS=[
 ('Q1Cell',(-1705.,-3130.,1068.),(0.,102.,-90.),54.,.96,4064),
 ('Q1Bench',(-1780.,-1410.,1140.),(0.,133.,343.),50.,1.29,3790),
 ('Q1Wrist',(235.,-181.,326.),(-6.,181.,231.),62.,1.31,3500),
 ('Q1Fan',(263.,42.,318.),(-18.,197.,215.),51.,1.37,3500),
 ('Q1Carrier',(-352.,34.,169.),(-56.,217.,62.),59.,1.35,3500),
 ('Q1Camera',(381.,560.,1058.),(-21.,323.,775.),43.,1.3,0),
 ('Q1Comb',(-622.,-536.,344.),(-345.,-117.,12.),38.,1.63,3800),
 ('Q1Rear',(-1895.,1770.,384.),(0.,128.,-128.),35.,.95,8240)]
def complete():
    sc=start()
    deck(sc)
    sc,cams,groups,arm,cabinet,tray,lights=assemble(sc)
    c=coll('93   |   Q1-C assembly details')
    shots={k:(camera('Q1-C   /   '+k,p,a,c,d),r,t)for k,p,a,d,r,t in SHOTS}
    sc.name='A350   /   Q1-C   /   C6'
    sc['revision']='W01E • V02E + V03E • Q1-C • F + H + CP • C6 • 2 x 0.35 mm T13 example'
    sc['reference']='M01 axial marker and three camera port volumes for reference only. No OEM release. No guards or live control.'
    sc['routes']='22 individual P0, 29 upper service paths incl. 10 at the wrist. 4 fixed drops, 21 H, 30 cabinet services and 26 nominal CR4 entries. Tap and plug internals omitted.'
    sc.render.filepath='//renders/Q1C-'
    sc.render.resolution_x=1920;sc.render.resolution_y=2000
    sc.camera=shots['Q1Cell'][0];sc.frame_set(1017)
    return sc,shots
def main():
    args=set(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else ())
    sc,shots=complete()
    if 'write'in args:
        assert all(Path(p).name=='A350-Cabinet.blend'for p in bpy.utils.blend_paths(absolute=True,packed=False)if p)
        assert not any(o.library for o in sc.objects)
        view(sc);sc.cycles.device='CPU'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'A350-Q1C.blend'),compress=True,relative_remap=True)
    print('Q1-C',len(sc.objects),sc.frame_end,sum('ref'in o for o in sc.objects),flush=True)
    if 'skip'in args:return
    proof='proof'in args
    for k,(cam,ratio,t)in shots.items():
        if (args-{'proof','write'}) and k not in args:continue
        pose(sc,frame(t))
        width=800 if proof else 2100
        render(sc,cam,k,width,round(width/ratio/2)*2,14 if proof else 68,proof)
if __name__=='__main__':main()
