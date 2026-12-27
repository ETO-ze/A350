"""Camera E with the Q1-C wrist, off-device image regression only."""
from . import b99_vision as v
from a350.vision import s,cv,image,write,read,inspect
from a350.teaching import learn,replay,check_live
import sys,shutil
import numpy as np

RAW=s.ROOT/'build'/'optical-e'
D=s.ROOT/'vision'/'E'
def refuse(fn):
    try:fn()
    except ValueError as exc:return str(exc)[:165]
    raise AssertionError('classification accepted')
def plain():
    folder=D/'P1'
    folder.mkdir(exist_ok=True,parents=True)
    cal=v.sample_cal('P1',RAW)
    src=image(RAW/'P1'/'Input.png');dst=image(RAW/'P1'/'Output.png')
    rec=learn(cal,v.jitter(dst))
    before,job=replay(cal,rec,v.jitter(src))
    assert job.tools==('T1','T2') and v.fixture(cal).name=='P1' and before['recipe']['index']==3
    after=inspect(cal,v.jitter(dst),after=3)
    assert after['status']=='delivered'
    for verdict,target in ((before,s.PICK),(after,s.DROP)):
        for k,p in verdict['parts'].items():
            assert np.linalg.norm(np.subtract(p[:2],target[k][:2]))<.16 and abs(p[2])<.22
    rejected={'simulation':refuse(lambda:check_live(cal,rec,{})),
              'already_placed':refuse(lambda:inspect(cal,[dst])),
              'not_delivered':refuse(lambda:inspect(cal,[src],after=3)),
              'mixed_views':refuse(lambda:inspect(cal,[src,dst]))}
    for im,at in ((src,0),(dst,3)):
        for level in (.78,1.,1.12):
            test=cv.GaussianBlur(cv.convertScaleAbs(im,alpha=level),(3,3),.81)
            assert inspect(cal,[test],after=at)['status']==('ready'if not at else'delivered')
    write(folder/'Synthetic.json',cal)
    for file in ('Input.png','Output.png','Empty.png'):shutil.copyfile(RAW/'P1'/file,folder/file)
    print('P11',before['parts'],after['parts'],flush=True)
    return dict(fixture='P1',pick=before,after=after,negative_checks=rejected,
                synthetic_brightness_levels=[.78,1.,1.12])
def foreign():
    report=[]
    for name in v.LAYOUTS:
        cal=read(D/name/'Synthetic.json')
        for other in v.LAYOUTS:
            if name==other:continue
            for state,at in [('Input',0),('Output',3)]:
                im=image(D/other/(state+'.png'))
                reason=refuse(lambda:inspect(cal,[im],after=at))
                report.append(dict(config=name,seen=other,stage=state,reason=reason))
    assert len(report)==24
    return report
def main(names):
    cv.setNumThreads(1)
    reports={}
    for name in names or v.LAYOUTS:
        assert name in v.LAYOUTS
        r=plain()if name=='P1'else v.photo(name,name!='C6',renders=RAW,folder=D/name)
        if name=='C6':
            from .c6_vision import challenges
            r['lid_trials']=challenges(read(D/name/'Synthetic.json'),RAW/name)
            for file in ('InBolt1.png','OutBolt4.png'):shutil.copyfile(RAW/name/file,D/name/file)
            assert len(r['lid_trials'])==18 and sum(row['pass_appearance']for row in r['lid_trials'].values())==5
        reports[name]=r
        print('done',name,flush=True)
    if set(reports)==set(v.LAYOUTS):
        mismatch=foreign()
        write(s.ROOT/'verification'/'Q1Vision.json',dict(
            scope='Synthetic frames only. E optical head, Q1-C, PARK. P1 image fixture is the P11 one-pair build. Training renders are separate for B99 and C6. Bursts are exposure variants. C6 contents hidden by lid. No verification of mass, torque, restraint or identity.',
            tests=reports,mismatches_rejected=mismatch))
        print('passed',list(reports),'foreign carrier tests',len(mismatch),flush=True)
if __name__=='__main__':main(sys.argv[1:])
