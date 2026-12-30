"""Higher sample-count product views. Use -- full for horizontal plates."""
from pathlib import Path
import sys,json,os,struct
sys.path.insert(0,str(Path(__file__).resolve().parent))
from night_story import FILE,EXTRA,REF,DATA,TMP,sha
from core import bpy,use_device

def main(args):
    full='full'in args
    scene=EXTRA if full else FILE
    key='LabFull'if full else'Lab'
    data=json.loads((REF/(key+'.json')).read_bytes())
    assert sha(scene)==data['file_sha256'] and sha(DATA/(key+'.csv'))==data['mapping_sha256']
    selected=[int(s)for s in args if s.isdecimal()]
    if not selected:selected=[899,1452,2661]if full else[152,646,1089,1397]
    folder=Path(os.getenv('A350_STILLS',str(TMP/'Stills')))/key/data['file_sha256'][:14]
    folder.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(scene),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert sc.render.engine=='CYCLES' and len(bpy.data.libraries)==0
    use_device(sc)
    sc.render.threads_mode='FIXED';sc.render.threads=4
    sc.render.use_persistent_data=True
    W,H=data['width']*2,data['height']*2
    sc.render.resolution_x,sc.render.resolution_y=W,H
    sc.render.resolution_percentage=100
    sc.cycles.samples=128;sc.cycles.adaptive_threshold=.014
    sc.cycles.max_bounces=7;sc.cycles.use_denoising=True
    opt=sc.render.image_settings
    for i in selected:
        assert 1<=i<=data['frame_count']
        base=folder/f'A350-{key}-{i:04d}'
        record=base.with_suffix('.json')
        png,jpg=base.with_suffix('.png'),base.with_suffix('.jpg')
        if record.exists()and png.exists()and jpg.exists():
            info=json.loads(record.read_bytes())
            if info['png']==sha(png)and info['jpg']==sha(jpg)and info['blend']==data['file_sha256']:continue
        sc.frame_set(i)
        opt.file_format='PNG';opt.color_mode='RGB';opt.color_depth='16';opt.compression=36
        bpy.ops.render.render(write_still=False)
        im=bpy.data.images['Render Result']
        im.save_render(str(png),scene=sc)
        with png.open('rb')as f:
            f.seek(16);assert struct.unpack('>IIBB',f.read(10))==(W,H,16,2)
        opt.file_format='JPEG';opt.color_mode='RGB';opt.quality=96
        im.save_render(str(jpg),scene=sc)
        assert jpg.stat().st_size>100_000
        record.write_text(json.dumps(dict(shot=key,frame=i,width=W,height=H,blend=sha(scene),
            png=sha(png),jpg=sha(jpg),view=sc.view_settings.view_transform,samples=sc.cycles.samples),
            indent=2)+'\n',encoding='utf8',newline='\n')
        print('Saved',base.name,W,H,flush=True)

if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else[])
