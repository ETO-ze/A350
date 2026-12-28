"""Consolidate true branch tie-ins with the upstream CAD curves. No terminal contacts."""
from itertools import combinations
import zipfile,hashlib,json
from . import tap_m3,tap_y12
from .tap_paths import source,cables,mod_cuts,arm_leads,workfile
from .tap_lead import back,mating,separation
from .tap_base import TOP,save
from .strand_check import Pieces
from .integrated import TMP
from .export import export_step
from a350.vision import write

FIRST=(tap_y12,tap_m3)
def trunk(mods=FIRST):
    new=source()
    for mod in mods:new=mod_cuts(new,mod)
    return cables(new)
def checked_arms(mods):
    entry={}
    for m in mods:
        assert hashlib.sha256(workfile(m).read_bytes()).hexdigest()==json.loads((m.P/'Installed.json').read_bytes())['sha256']
        add=arm_leads(m)
        assert not set(entry).intersection(add)
        entry.update(add)
    return entry
def save_part(P,name,selected,build=False):
    TMP.mkdir(exist_ok=True,parents=True)
    f=TMP/(name+'.step')
    z=P/(f.name+'.zip')
    if build:
        rec=export_step([(k,w.solid(),w.col)for k,w in selected.items()],f,adaptive=True)
        assert rec[1]==rec[2]==len(selected)
        save('Export','file instances solids CAD_mm3 STEP_mm3 status',[rec],P)
        with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=7)as out:out.write(f,f.name)
    with zipfile.ZipFile(z)as src:
        assert src.namelist()==[f.name]
        f.write_bytes(src.read(f.name))
    shapes=back(f)
    pts=[w.verify(s) for w,s in zip(selected.values(),shapes,strict=True)]
    save('Readback','线号 曲面控制点 最大差_mm 体积差_ppm 径向偏移_mm 轴向偏移_mm',pts,P)
    return dict(archive=z.name,sha256=hashlib.sha256(z.read_bytes()).hexdigest(),
        items=len(pts),poles=sum(v[1]for v in pts),highest_deviation_mm=max(v[-2]for v in pts))
def conductor_check(mods,spine,aux,P,prefix=''):
    master={**spine,**aux}
    assert len(master)==len(spine)+len(aux)
    seams=[pair for mod in mods for pair in mod.joins()]
    if 'C02-B'in master and not any(k.startswith('Y21-')for k in master):
        seams.append(('C02-A','C02-B'))
    joined=[mating(master[i],master[j])for i,j in seams]
    save(prefix+'Joins','入段 出段 面内偏心_mm 端面包容_mm 分界检查参数',joined,P)
    a={k:Pieces(t,.25 if k in aux else .65)for k,t in master.items()}
    gap=[]
    for i,j in combinations(sorted(a),2):
        if (j,i)in seams:i,j=j,i
        butt=(i,j)in seams
        gap.append([i,j,'端面相接'if butt else '',*separation(a[i],a[j],.6,7. if butt else 0.)])
    gap.sort(key=lambda x:(x[3],x[0],x[1]))
    save(prefix+'Pairs','线1 线2 交接 余量下界截至0.6mm 参数1 参数2',gap,P)
    assert gap[0][3]>.04,gap[:4]
    return dict(parts=len(master),pairs=len(gap),interfaces=len(joined),closest=gap[0][:2],gap_mm=gap[0][3])
def first(build=False):
    P=TOP/'Bus1'
    P.mkdir(exist_ok=True)
    a=trunk()
    arms=checked_arms(FIRST)
    selected={k:v for k,v in a.items()if k in ('C01-B','C01-C','AX-03','AX-04','AX-05','AX-06')}
    report=save_part(P,'Bus1-Trunk',selected,build)
    stats=conductor_check(FIRST,a,arms,P)
    write(P/'Match.json',dict(replacement=list(selected),**report,**stats,
        scope='W01. Updated six of 22 carrying-pose arm runs. P0 and Y11 unchanged. Does not include other motor tails or plug internals.'))
    print(report,stats,flush=True)
if __name__=='__main__':
    import sys
    first('write'in sys.argv)
