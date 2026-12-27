"""Test carrier-vs-lid decisions and the part of the assembly a camera cannot verify."""
from . import b99_vision as v
from .cassette import D,station,state,offset,pb
from . import c6_optics as opt
from .dress_test import geometry,tube,bvh
from .sight import cast
from a350.c6marks import CENTRES
from a350.dress import apply
from a350 import fan,flex
from a350.job import Job
from a350.vision import write,read,image,inspect,observe,cv,np,s
import fcl

def sight():
    A=station()
    opt.place(A)
    parts=geometry(A)
    F=state()
    snap=Job().frames[0]
    assert all(np.allclose(F[k],x)for k,x in snap.group_frames().items())
    dress=opt.redraw(fan.overlay(flex.paths(snap.q,F)))
    probes=[]
    for after in [False,True]:
        if after:
            for k in s.DROP:F['load'+k]=offset(*s.DROP[k])
        shapes=[(k,apply(F[g],points),f)for g,rows in parts.items()for k,points,f in rows if k!='OPT']
        for k,c in dress.items():
            p,f=tube(c.p,c.radius)
            shapes.append((k,apply(F[c.frame],p),f))
        obj,names=bvh(shapes)
        source=s.DROP if after else s.PICK
        tags=v.markers(v.LAYOUTS['C6'],v.poses(source),after)
        for eye in (opt.NEW_EYE,[opt.SHIFT+2.,229.,opt.NEW_EYE[2]]):
            r=cast(obj,names,tags,after,eye)
            r.update(pupil=eye,lid_casts=0)
            for key,(x0,y0)in zip('ABCD',CENTRES):
                for x in np.linspace(-10.9,10.9,23):
                    for y in np.linspace(-5.9,5.9,13):
                        if np.linalg.norm(np.maximum(0.,np.abs([x,y])-[10.,5.]))>1.:continue
                        p=np.array([source['T1'][0]+x0+x,source['T1'][1]+y0+y,26.2])
                        z=np.subtract(eye,p);L=np.linalg.norm(z);z/=L
                        Y=np.cross(z,[1.,0.,0.]);Y/=np.linalg.norm(Y)
                        ray=fcl.CollisionObject(fcl.Capsule(.012,L-.035),fcl.Transform(
                            np.column_stack([np.cross(Y,z),Y,z]),(p+eye+z*.035)*.5))
                        trial=fcl.CollisionResult()
                        fcl.collide(obj,ray,fcl.CollisionRequest(enable_contact=True,num_max_contacts=16),trial)
                        for contact in trial.contacts:
                            ref='C63-'+key+' / '+names[contact.b1]
                            r['blocked'][ref]=r['blocked'].get(ref,0)+1
                        r['lid_casts']+=1
            r['head_casts']=0
            for i,(x0,y0)in enumerate(pb.BOARD,1):
                for x in np.linspace(-5.,5.,11):
                    for y in np.linspace(-5.,5.,11):
                        p=np.array([source['T1'][0]+x0+x,source['T1'][1]+y0+y,29.5])
                        z=np.subtract(eye,p);L=np.linalg.norm(z);z/=L
                        Y=np.cross(z,[1.,0.,0.]);Y/=np.linalg.norm(Y)
                        ray=fcl.CollisionObject(fcl.Capsule(.012,L-.035),fcl.Transform(
                            np.column_stack([np.cross(Y,z),Y,z]),(p+eye+z*.035)*.5))
                        trial=fcl.CollisionResult()
                        fcl.collide(obj,ray,fcl.CollisionRequest(enable_contact=True,num_max_contacts=16),trial)
                        for contact in trial.contacts:
                            ref=f'head-{i} / '+names[contact.b1]
                            r['blocked'][ref]=r['blocked'].get(ref,0)+1
                        r['head_casts']+=1
            assert not r['blocked'],r
            probes.append(r)
            print('optical',r,flush=True)
        del obj,names,shapes
    return probes
def challenges(cal,src):
    outcomes={}
    trials=[('OneMissing','lid'),('Swapped','lid'),('Offset','lid'),('NoContent','load'),
            ('NoScrews','head'),('BareOutput','head')]
    for side in ('In','Out'):
        trials.extend((side+'Bolt'+str(i),'head')for i in range(1,5))
        trials.extend((side+'Weight'+str(i),'load')for i in (1,3))
    for label,kind in trials:
        after=3 if label.startswith('Out')or label=='BareOutput'else 0
        im=image(src/(label+'.png'))
        assert observe(cal,im)['parts']['T1']
        try:
            answer=inspect(cal,v.jitter(im),after=after)
        except ValueError as exc:
            target={'head':'screw head mismatch','lid':'presence or texture mismatch'}
            assert kind in target and target[kind]in str(exc),(label,exc)
            outcomes[label]=dict(pass_appearance=False,stage=kind,reason=str(exc))
        else:
            assert kind=='load',(label,answer)
            outcomes[label]=dict(pass_appearance=True,score=answer['lid_check'],heads=answer['screw_head_check'],outside_scope=True)
        print(label,outcomes[label],flush=True)
    return outcomes
def main():
    cv.setNumThreads(2)
    flat=v.test('C6')
    rendered=v.photo('C6',False)
    cal=read(s.ROOT/'vision'/'C6'/'Synthetic.json')
    outcomes=challenges(cal,s.ROOT/'build'/'optical'/'C6')
    report=dict(scope='Synthetic only. Three-frame bursts are brightness variants. Poses and 4x4 IDs are separate from four independent printed lid regions. Presence of an adhesive label is not evidence of fastener torque, contents, mass or restraint. Four visible head profiles tested independently. NoContent and missing Weight frames are deliberate blind spots.',
       ids=flat,rendered=rendered,lid_trials=outcomes,park_rays=sight())
    write(D/'Vision.json',report)
if __name__=='__main__':main()
