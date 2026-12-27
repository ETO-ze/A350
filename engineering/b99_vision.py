"""Three fixture families share the same P1 path. Check mutual rejection."""
from a350.fixtures import RIGHT,LAYOUTS
from a350.vision import fit,write,code_points,observe,_occupancy,fixture,inspect as validate,print_spec,image
from a350.teaching import learn,teaching,check_live,replay
from a350 import boardcheck as bc
from a350.recipe import Recipe
import shutil,sys
from .optical_test import render,setup,poses,s,cv,np,model
from pathlib import Path

def markers(l,loc,dest=False):
    c=[(k,code_points(k))for k in s.MARKS]
    for i,t in enumerate(('T1','T2')):
        for tag,empty in [(l.inputs[i],dest),(l.outputs[i],not dest)]:
            if empty or t not in loc:c.append((tag,code_points(tag,layout=l)))
        if t in loc:
            for k,z in l.pieces.items():
                if z[0]==t:c.append((k,code_points(k,loc[t],l)))
    return c
def inspect(cal,images,after=0):
    # Marker-only unit test. Actual CLI execution uses validate with both tests.
    return _occupancy(fixture(cal),[observe(cal,im)for im in images],after=after)
def test(profile):
    l=LAYOUTS[profile];alt=LAYOUTS['B99-S2'if l.name=='B99-FIO'else 'B99-FIO']
    from .optical_test import render as raw_render
    render=(lambda codes,seed=0:raw_render(codes,seed,np.array([-22.5,229.,762.])))if profile=='C6'else raw_render
    cal=setup();cal['fixture']=profile
    low=markers(l,{})
    blank=[render(low,k)for k in (1,3,9)]
    cal=fit(cal,blank)
    assert inspect(cal,blank)['status']=='empty'
    ref={'T1':(-55.832,216.895,.18),'T2':(54.876,239.109,-.23)}
    chosen=markers(l,ref)
    shots=[render(chosen,k)for k in (5,7,13)]
    outcodes=markers(l,poses(s.DROP),True)
    out=[render(outcodes,k)for k in (6,10,11)]
    result=inspect(cal,shots)
    assert result['recipe']['index']==3 and result['fixture']==profile
    done=inspect(cal,out,after=3)
    assert done['status']=='delivered'
    error=np.asarray([result['parts'][t]for t in ref])-np.asarray(list(ref.values()))
    xy=np.linalg.norm(error[:,:2],axis=1)
    assert max(abs(error[:,2]))<.22 and max(xy)<.16
    for n,t in enumerate(ref,1):
        p={t:ref[t]};q=markers(l,p)
        assert inspect(cal,[render(q,n)])['recipe']['index']==n
        q=markers(l,{t:poses(s.DROP)[t]},True)
        assert inspect(cal,[render(q,n)],after=n)['status']=='delivered'
    errors={}
    def rejected(k,f):
        try:f()
        except ValueError as e:errors[k]=str(e)
        else:raise AssertionError(k)
    def block(k,m):
        rejected(k,lambda:inspect(cal,[render(m)]))
    for i,_ in chosen:
        block('missing_'+str(i),[(k,p)for k,p in chosen if k!=i])
    block('wrong_label',markers(alt,ref))
    block('old_carrier',markers(LAYOUTS['P1'],ref))
    block('old_empty',markers(LAYOUTS['P1'],{}))
    block('unexpected_witness',chosen+[(33,code_points(33,layout=l))])
    block('width',[(k,p+[.60,0,0]if k==l.pair[1]else p)for k,p in chosen])
    block('mirrored_code',[(k,np.roll(p,1,axis=0)if k==13 else p)for k,p in chosen])
    block('offset',markers(l,{'T1':(-55.,217.,0)}))
    block('yaw',markers(l,{'T1':(-56.,217.,1.1)}))
    block('duplicate',chosen+[(13,code_points(13,(-135,254,0),l))])
    block('already_placed',outcodes)
    rejected('not_delivered',lambda:inspect(cal,shots,after=3))
    rejected('unverified_occupancy',lambda:validate(cal,shots))
    rejected('mixed_inputs',lambda:inspect(cal,shots[:1]+out[:1]))
    rejected('unknown',lambda:inspect(dict(cal,fixture='OTHER'),shots))
    rejected('simulation_not_a_site',lambda:check_live(cal,{},{}))
    rejected('old_camera_config',lambda:inspect({k:v for k,v in cal.items()if k!='fixture'},shots))
    rejected('wrong_post_config',lambda:inspect(dict(cal,fixture=alt.name),out,after=3))
    print(l.name,'ready',result['parts'],'min edge',done['min_edge_px'],'rejected',len(errors),flush=True)
    return dict(fixture=profile,pick=result,after=done,error_mm=xy.tolist(),error_deg=error[:,2].tolist(),
                wrong_config_or_occupancy=errors)
def main():
    cv.setNumThreads(2)
    trials=[test('B99-'+kind)for kind in RIGHT]
    boards=[photo('B99-'+kind)for kind in RIGHT]
    write(s.ROOT/'mechanical'/'B99'/'Vision.json',dict(
        note='Synthetic only. First test uses flat tags, second tests the complete host flow on simulated board geometry and separately rendered references. Changes in exposure are illustrative.',
        marker_only=trials,rendered_boards=boards))


FILES={'pick':'Input','drop':'Output','empty_pick':'OpenInput','empty_drop':'OpenOutput'}
def jitter(im,scale=1.):
    # Synthetic burst from one render. Do not assign independent hardware provenance.
    return [im,*[cv.convertScaleAbs(im,alpha=1+.035*j*scale,beta=j*1.5*scale)for j in (-1,1)]]
def sample_cal(profile,renders=None):
    src=(renders or s.ROOT/'build'/'optical')/profile
    k=12.1/.00345
    cal=print_spec('B99-render',[[k,0.,1224.],[0.,k,1024.],[0.,0.,1.]],[0.]*5,'synthetic')
    cal['fixture']=profile
    blank=image(src/'Empty.png')
    cal=fit(cal,jitter(blank))
    assert validate(cal,[blank])['status']=='empty'
    return cal
def photo(profile,other=True,*,renders=None,folder=None):
    renders=renders or s.ROOT/'build'/'optical'
    folder=folder or s.ROOT/'vision'/profile
    folder.mkdir(exist_ok=True,parents=True)
    cal=sample_cal(profile,renders)
    raw=renders/profile
    train=renders/(profile+'-ref')
    cal=bc.derive(cal,{k:jitter(image(train/(f+'.png')))for k,f in FILES.items()})
    src=image(raw/'Input.png');dst=image(raw/'Output.png')
    rec=learn(cal,jitter(dst))
    put,job=replay(cal,rec,jitter(src))
    assert job.tools==('T1','T2') and put['fixture']==profile
    done=validate(cal,jitter(dst),after=3)
    assert done['status']=='delivered'
    feature='lid_check'if profile=='C6'else'board_check'
    print('pick',put[feature],'drop',done[feature],flush=True)
    for k in ('T1','T2'):
        for report,target in ((put,s.PICK),(done,s.DROP)):
            p=report['parts'][k]
            assert np.linalg.norm(np.subtract(p[:2],target[k][:2]))<.16 and abs(p[2])<.22
    rejected={}
    def fail(name,cb):
        try:cb()
        except ValueError as e:rejected[name]=str(e)[:135]
        else:raise AssertionError(name+' was accepted')
    fail('other_configuration',lambda:teaching(dict(cal,fixture='P1'),rec))
    fail('synthetic_interlock',lambda:check_live(cal,rec,{}))
    for key,im,at in [('pick',src,0),('drop',dst,3)]:
        no=image(raw/(FILES['empty_'+key]+'.png'))
        # Labels should still be visible when an empty, reclosed carrier is used.
        assert inspect(cal,[no],at)['parts']
        fail(key+'_open_carrier',lambda:validate(cal,[no],after=at))
        fail(key+'_mixed_carrier',lambda:validate(cal,[im,no],after=at))
        for t in (.78,1.,1.12):
            test=cv.GaussianBlur(cv.convertScaleAbs(im,alpha=t),(3,3),.81)
            assert validate(cal,[test],after=at)[feature]['windows_per_frame']==4
        obs=observe(cal,im)
        regions=bc.windows(cal,im,obs)
        pos=bc.decode(cal['population'][key]['present'])
        neg=bc.decode(cal['population'][key]['empty'])
        for i in range(4):
            corrupt=regions.copy();corrupt[i]=np.full_like(corrupt[i],148)
            assert not bc.judge(bc.evaluate(corrupt,pos,neg))
        if other:
            opposite='B99-FIO'if profile=='B99-S2'else'B99-S2'
            foreign=image(renders/opposite/(FILES[key]+'.png'))
            fail(key+'_other_tag',lambda:validate(cal,[foreign],after=at))
            # Keep only the geometrically aligned board pixels for the
            # negative classifier test, without relying on the other tag.
            alt=dict(cal,fixture=opposite)
            wrong=bc.windows(alt,foreign,observe(alt,foreign))
            metric=bc.evaluate(wrong,pos,neg)
            assert not bc.judge(metric),metric
            rejected[key+'_wrong_texture_max']=max(r[0]for r in metric)
    write(folder/'Synthetic.json',cal)
    for stem in ('Empty','Input','Output','OpenInput','OpenOutput'):
        shutil.copyfile(raw/(stem+'.png'),folder/(stem+'.png'))
    return dict(fixture=profile,pick=put,after=done,negative_checks=rejected,
                synthetic_brightness_levels=[.78,1.,1.12],single_window_obstructions=8)
if __name__=='__main__':main()
