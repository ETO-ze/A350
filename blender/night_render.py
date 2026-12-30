"""Resumable native Cycles pictures, grouped by SHA of the packed file."""
import sys,struct,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from night_story import *
from core import bpy,use_device

def okay(p,w,h):
    if not p.is_file()or p.stat().st_size<13000:return False
    with p.open('rb')as f:
        t=f.read(24)
        f.seek(-12,2)
        return (t[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',t[16:])==(w,h)
                and f.read(12)==b'\0\0\0\0IEND\xaeB\x60\x82')

def main(args):
    if sys.platform=='win32':
        # Limit this background job. Do not touch interactive Blender sessions.
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
    full='full'in args
    stage=next((k for k in STAGES if k in args),'Beauty')
    if full:assert stage=='Beauty'
    path=EXTRA if full else FILE
    if 'temp'in args:path=TMP/path.name
    size=(BW,BH)if full else(VW,VH)
    proof='proof'in args
    folder=TMP/('full'if full else stage) if proof else out_cache(full)/stage
    folder.mkdir(exist_ok=True,parents=True)
    sel=[int(x)for x in args if x.isdigit()]
    if proof:
        if not sel:
            sel=[STARTS[j]+n//2 for j,(_,t,n,*_)in enumerate(TAKES)]
            sel.extend([f for t,e in zip(STARTS,STARTS[1:])for f in (t,e-1)])
        size=(672,378)if full else (420,560)
    else:
        rec=json.loads((REF/('LabFull.json'if full else'Lab.json')).read_bytes())
        assert rec['file_sha256']==sha(path)and rec['frame_count']==(FRAMES if full else TOTAL)
        a,b=(1,FRAMES)if full else ranges(stage)
        if sel:
            assert len(sel)==2 and a<=sel[0]<=sel[1]<=b
            a,b=sel
        sel=[f for f in range(a,b+1)if not okay(folder/f'{f:04d}.png',*size)]
    if not sel:return
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    use_device(sc)
    sc.render.threads_mode='FIXED'
    sc.render.threads=4
    sc.render.resolution_x,sc.render.resolution_y=size
    sc.render.use_persistent_data=True
    sc.render.filepath=str(folder/'####')
    if proof:sc.cycles.samples=7
    if stage!='Beauty':
        from night_pass import stage_sc
        stage_sc(sc,stage,proof)
    groups=[]
    for i in sel:
        if not groups or i!=groups[-1][-1]+1 or len(groups[-1])>=160:groups.append([])
        groups[-1].append(i)
    for group in groups:
        i,j=group[0],group[-1]
        print('working',i,j,stage,full,folder,flush=True)
        sc.frame_start=1
        sc.frame_end=j
        sc.frame_start=i
        sc.frame_set(i)
        if len(group)>1:
            sc.render.filepath=str(folder/'####')
            bpy.ops.render.render(animation=True,scene=sc.name)
        else:
            sc.render.filepath=str(folder/f'{i:04d}.png')
            bpy.ops.render.render(write_still=True,scene=sc.name)
        for num in group:assert okay(folder/f'{num:04d}.png',*size),num
        print('finished',i,j,flush=True)

if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
