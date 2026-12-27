"""Fully wired low-voltage patch tray. Run with Blender 5 or build from geometry packets."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core import *
from wiring import rope
from electronics import Body
def termination(d,c,base):
    colors={'黑':'Ink','棕':'PVC-Br','蓝':'PVC-B','黄':'PVC-Y','白':'White','红':'PVC-R'}
    for k,run in d['wires'].items():
        o=rope(k+'  /  '+run['t'],run['q'],run['r'],colors[run['ink']],c,base,3)
        o['terminal_block']=run['t']
    marking=coll('07.1   |   Terminal marking',c)
    for tag,v in d['terminals'].items():
        b=Body();x,y=v['x'],v['y']
        b.block('Ash',0,0,24.05,3.05,10.2,.11)
        b.block('White',0,0,24.15,2.96,5.6,.16)
        for sg in (-1.,1.):
            b.block('Oxide',0,sg*15.2,24.02,2.66,4.46,.10)
            b.block('Amber',0,sg*10.1,24.13,1.91,3.1,.32)
            b.tube('Ink',0,sg*10.,24.32,.588,.085,16)
            b.tube('Tin',0,sg*10.,24.34,.396,.093,16)
            b.block('Ash',0,sg*21.23,24.04,2.62,.75,.09)
        a=piece(tag+' • top',b,c,base,.022)
        a.location=V([x,y,0])
        text(tag+' / index','%02d'%v['position'],[x,y,24.256],1.94,'Basalt',marking,base,90)
    for bank in sorted(set(v['bank']for v in d['terminals'].values())):
        cells=[v for v in d['terminals'].values()if v['bank']==bank]
        x=sum(v['x']for v in cells)/len(cells);y=cells[0]['y']
        text(bank+' / index',bank,[x,y+(32.8 if y>0 else -32.8),-7.96],5.2,'PaleGold',marking,base)
    text('P1 / tray','A350   /   24 V   •   AUX',[-99,160,-7.94],4.26,'PaleGold',marking,base)
def main():
    from console_scene import studio
    sc,cams,top,d=studio('patch')
    more=coll('91   |   Patch views')
    a=camera('10   /   Tray',(-280,-539,744),(-12.,-23.,11.),more,63.)
    b=camera('11   /   Plan',(0.,0.,877.),(0.,0.,18.),more,63.,399.)
    c=camera('12   /   Terminal strip',(135.,-313.,159.),(67.,-120.,16.),more,46.)
    full=camera('13   /   Full service',(-375.,-584.,708.),(-8.,-18.,49.),more,62.)
    sc.camera=full;sc.render.resolution_x=1400;sc.render.resolution_y=1440
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    proof='proof'in args;shots=set(args)-{'proof','write'}
    if not proof or 'write'in args:write(sc,'A350-Patch.blend')
    for name,cam,hide,ratio in [('Patch',a,False,.94),('PatchPlan',b,True,4./5),('Terminal',c,False,1.55)]:
        if shots and name not in shots:continue
        for t in top.values():t.hide_render=hide
        width=830 if proof else (1900 if hide else 2050)
        render(sc,cam,name,width,2*round(width/ratio/2),10 if proof else 74,proof,1)
if __name__=='__main__':main()
