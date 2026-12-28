"""Independent oblique views of both extremes. Separate from the two template frames."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from beam_scene import *

def main():
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'A350-Beam.blend'),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=4
    sc.render.resolution_x=1536;sc.render.resolution_y=1152
    sc.cycles.samples=16;sc.cycles.adaptive_threshold=.024
    for name,origin,target,roll in [('zero',(24,-17,371),(1,-1,17.),4.),
      ('six',(-17,22,375),(-1,2,20.),-6.),('YP',(-36.,22.,525.),(1,-3.,15.),4.)]:
        sc.frame_set(PROBES[name])
        a=sc.camera
        a.location=V(origin)
        rear=(V(origin)-V(target)).normalized()
        right=Vector((0.,1.,0.)).cross(rear).normalized()
        up=rear.cross(right).normalized()
        a.rotation_euler=(Matrix([right,up,rear]).transposed() @
                          Matrix.Rotation(radians(roll),3,'Z')).to_euler()
        # Preserve the horizontal field. Slightly reduce the fill.
        for src in sc.objects:
            if src.type=='LIGHT'and 'bounce'in src.name:src.data.energy*=.9
        sc.render.filepath=str(ROOT/'mechanical'/'Beam'/'Examples'/(name+'-tilt.png'))
        bpy.ops.render.render(write_still=True)
        print(name,origin,'done',flush=True)
if __name__=='__main__':main()
