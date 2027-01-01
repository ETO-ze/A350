"""Quantisation regression and optional uninstalled W12 guard.
Compile an unchanged host target and a proposed patch in disposable workspace
copies only. The test controller has no device interface or deployable image.
"""
from pathlib import Path
import os,sys,json,tempfile,shutil,subprocess,difflib,hashlib

ROOT=Path(__file__).resolve().parents[1]
HEAD=(('a350/recipe.py','    if a*a+b*b>400**2:',"""    # C6 and P1 use the same W12 pocket. Check integer command coordinates
    # after rounding, including the project observation allowance.
    if i==1 and abs(y)*1000+507*abs(yaw)>728000:
        raise ValueError("pocket clearance input W12 quantized Y")
"""),('firmware/control.c','        if(!(mask&(1u<<i))',"""        /* W12, T2 only. 728 um at zero yaw with 0.16 mm and
           0.22 degree observation allowances. Conservative slope. */
        if(i==1 && (y<0?-y:y)*1000 + (r<0?-r:r)*507 > 728000)return false;
"""))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def child(guard):
    from a350.fixtures import LAYOUTS
    from a350 import spec
    from a350.seating import OBSERVED,screen
    from a350.vision import _occupancy
    from a350.recipe import Recipe
    from firmware import build
    from firmware.tests.plant import C,Plant,Op,Mode
    from firmware.tests.q26 import disturbances
    assert spec.ROOT==Path.cwd() and build.ROOT==spec.ROOT/'firmware' and __debug__
    so,tag=build.host();lib=C.CDLL(str(so))
    L=LAYOUTS['C6'];keys=list(L.inputs+L.outputs);keys.remove(L.inputs[1])
    x,y,_=spec.PICK['T2']
    def check_raw(a,b,r):
        p=Plant(lib,tag);p.ready()
        v=(0,0,0,a,b,r,0,0,0,0)
        p.send(Op.RUN,2,v)
        ok=p.r.mode==Mode.CONFIGURE
        if not ok:assert p.r.mode==Mode.TRIPPED and p.r.fault=='RANGE' and not p.r.outputs
        try:Recipe(2,v)
        except ValueError:py=False
        else:py=True
        assert ok==py,(v,p.r,py)
        return ok
    rows=[]
    for d in [-.751,-.750,-.729,-.7288,-.7286,-.7284,-.728,-.72,0.,.72,.728,.7284,.7286,.7288,.729,.750,.751]:
        try:
            obs=_occupancy(L,[dict(ids=sorted(keys+[12]),empty=keys,parts={'T2':(x,y+d,0.)},rms_px=0.,edge_px=90.)]*3)
        except ValueError as exc:
            reason=str(exc);accepted=False
        else:
            accepted=obs['status']=='ready'
            assert accepted and obs['recipe']['values'][4]==round(d*1000)
            reason='ready'
        yint=round(d*1000)
        raw=check_raw(0,yint,0)
        gap0=screen('W12',(0.,d,0.),OBSERVED)['minimum_mm']
        gap=screen('W12',(0.,yint/1000,0.),OBSERVED)['minimum_mm']
        rows.append(dict(build='candidate'if guard else 'original',observed_y_mm=d,
            command_um=yint,observed_side_mm=gap0,integer_side_mm=gap,
            vision=int(accepted),vision_note=reason,raw_command_configure=int(raw)))
    # For each yaw magnitude use integer x,y coordinate extrema (reachable on
    # their respective axes). Also test the two sides of the candidate cutoff.
    cnt=bad=above=below=raw_bad=0;best=1.
    for m in range(801):
        radial=750-((721*m+999)//1000)
        safe_axis=min(radial,(728000-507*m)//1000)
        ay=safe_axis if guard else radial
        for sign in (1,-1):
            for a,b in sorted({(radial,0),(0,radial),(0,radial+1),(0,safe_axis),(0,safe_axis+1)}):
                actual=check_raw(sign*a,sign*b,sign*m)
                assert actual==(b<=ay)
                cnt+=1
                g=screen('W12',(sign*a/1000,sign*b/1000,sign*m/1000),OBSERVED)['minimum_mm']
                if actual:
                    below+=1;best=min(best,g)
                    if g<=0:bad+=1
                else:above+=1
        if screen('W12',(0.,radial/1000,m/1000),OBSERVED)['minimum_mm']<=0:raw_bad+=1
    assert raw_bad==97 and ((bad==0 and best>0)if guard else bad>=194)
    assert sum(r['vision']and r['integer_side_mm']<=0 for r in rows)==(0 if guard else 4)
    tests=[]
    if guard:
        faults=disturbances(lib,tag)
        assert len(faults)==51
        for recipe,values in [(1,(0,)*10),(2,(0,)*10),(3,(0,)*10),(3,(80,-45,715,310,390,-288,-237,199,240,320))]:
            p=Plant(lib,tag);p.go(recipe,values);tests.append(p.reach())
    result=dict(build=rows[0]['build'],checks=cnt,accepted=below,denied=above,nonpositive_extremes=bad,
            minimum_accepted_mm=best,observation_cases=rows,nominal_cycles=tests,faults=len(faults)if guard else 0)
    Path('response.json').write_text(json.dumps(result,allow_nan=False),encoding='utf-8')
    print(rows[0]['build'],cnt,bad,best,len(tests),flush=True)

def main():
    from .final_model import check,data,table,OUT
    check(__debug__,'assertions required')
    updates={};udiff=''
    for name,target,addition in HEAD:
        current=(ROOT/name).read_text(encoding='utf-8')
        check(current.count(target)==1 and addition not in current,'source changed',name)
        updates[name]=current.replace(target,addition+target)
        udiff+=''.join(difflib.unified_diff(current.splitlines(True),updates[name].splitlines(True),
                             fromfile='a/'+name,tofile='b/'+name,lineterm='\n'))
    sources={k:sha(ROOT/k)for k in [*updates,'a350/vision.py','a350/seating.py','firmware/robot.c']}
    results=[];obs=[]
    for action in ('original','candidate'):
        with tempfile.TemporaryDirectory(prefix='A350-local-check-')as base:
            p=Path(base)
            for sub in ['a350','firmware','hardware/S2/BringUp']:
                src=ROOT/sub
                for t in src.rglob('*'):
                    if t.is_file() and t.suffix.lower() in ('.py','.json','.csv','.ld','.c','.h'):
                        dest=p/t.relative_to(ROOT);dest.parent.mkdir(exist_ok=True,parents=True)
                        shutil.copyfile(t,dest)
            if action=='candidate':
                for name,txt in updates.items():(p/name).write_text(txt,encoding='utf-8',newline='\n')
            shutil.copyfile(__file__,p/'gate.py')
            subprocess.run([sys.executable,'-B','-X','utf8','gate.py',action],cwd=p,
                  stdin=subprocess.DEVNULL,check=True,timeout=1200)
            res=json.loads((p/'response.json').read_bytes())
            obs.extend(res.pop('observation_cases'))
            results.append(res)
    check(all(sha(ROOT/k)==x for k,x in sources.items()),'production file changed')
    check(results[0]['checks']==results[1]['checks'],'matched command set')
    table('Candidate/Quantization.csv',obs)
    patch=OUT/'Candidate/W12.patch'
    patch.write_text(udiff,encoding='utf-8',newline='\n')
    data('Candidate/Guard.json',dict(installed=False,applied_in_disposable_directories_only=True,
         sources=sources,patch_sha256=sha(patch),tests=results,
         scope='Same compiled C plant and Python integer recipe checks. Two opposite sign quadrants. One coordinate extremum at a time. No actual equipment. Candidate changes the allowed set and requires a new build ID, matching host, qualification and field validation.',
         rule='For T2 also reject 1000*abs(y_um)+507*abs(yaw_mdeg)>728000. W12 nominal Y side 0.728818 mm after observation allowances, slope magnitude bounded by 29*pi/180 mm per degree. Conservatively round inward. This is a geometry guard, not a practical positioning margin.'))
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]in ('original','candidate'):child(sys.argv[1]=='candidate')
    else:main()
