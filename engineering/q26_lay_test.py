"""Deliberately perturbed data, never a measured harness."""
from __future__ import annotations
from contextlib import redirect_stdout
import copy,csv,io,json
from pathlib import Path
from tempfile import TemporaryDirectory
from a350 import wristfit as f,yfit as y,pzero26 as model
from a350.__main__ import main as cli
from .q26_lay import DIR
from .trunk_batch import sample
from .tap_batch import synthetic


def example():
    z=f.form(True,q26=True)
    original=sample()
    for g in ('items','job','radial_cover_max_mm','stationary_cover_max_mm'):z[g]=original[g]
    z['low'].update(bore_inscribed_min_mm=24.8,axis_yz_error_max_mm=.2,end_x_error_max_mm=.5)
    for v in z['low']['bends'].values():v['radius_reduction_max_mm']=1.
    return z


def run():
    new=example()
    aux=synthetic()
    aux.update({k:y.form(True)[k]for k in ('version','drawing_id')})
    assert f.screen(sample(),trunk=True)['status']=='geometry_only'
    assert y.screen(synthetic())['status']=='within_dimensional_screen'
    assert f.screen()['line_count']==15
    original=f.screen(q26=True)
    ans=f.screen(new,q26=True)
    ytest=y.screen(aux,True)
    assert original['status']=='design_only' and len(new['low']['bends'])==22
    assert ans['status']=='geometry_only'and not ans['issues']
    assert ytest['status']=='within_dimensional_screen'
    assert y.design(True)['free_mm']=={'48-1':16.969537,'C01-A':1.931479,'C01-B':88.6332,'C01-S1':14.0504}
    sections=ans['sections']
    assert sections['P0-space']['counts']==231 and sections['P0-wall']['counts']==22
    assert sections['P0-P1-space']['counts']==190 and sections['U0-P0-space']['counts']==231
    assert sections['P0-wall']['pair']==['C02-A']
    assert 0.028<sections['P0-wall']['margin_mm']<.029
    assert .46<sections['P0-LM-bore']['margin_mm']<.47
    assert .080<sections['P0-space']['margin_mm']<.081
    assert .014<ans['minimum_mm']<.015
    rejected=[]
    def failure(name,which,mutate,reason=None):
        z=copy.deepcopy(aux if which=='Y'else new)
        mutate(z)
        try:res=y.screen(z,True)if which=='Y'else f.screen(z,q26=True)
        except ValueError:
            assert reason is None,name
            rejected.append([which,name,'invalid'])
        else:
            assert reason and res['status']=='hold',(name,reason,res['status'])
            why=' '.join(res['findings']if which=='Y'else res['issues'])
            assert reason in why,(reason,why)
            rejected.append([which,name,'hold'])
    for key in new['items']:
        failure('OD '+key,'L',lambda a:a['items'][key].update(od_uncertainty_mm=.08),'外径')
        failure('missing '+key,'L',lambda a:a['items'].pop(key))
    for key in new['low']['bends']:
        failure('bend '+key,'L',lambda a:a['low']['bends'][key].update(required_static_radius_mm=61.),'P0-static-radius')
        failure('omit radius '+key,'L',lambda a:a['low']['bends'].pop(key))
        failure('zero loss '+key,'L',lambda a:a['low']['bends'][key].update(radius_reduction_max_mm=0.))
    failure('no axial error','L',lambda a:a['low'].update(end_x_error_max_mm=0.))
    failure('no bore','L',lambda a:a['low'].update(bore_inscribed_min_mm=None))
    failure('through','L',lambda a:a['low'].update(bore_inscribed_min_mm=23.6),'P0-LM-bore')
    failure('axis','L',lambda a:a['low'].update(axis_yz_error_max_mm=.75),'P0-LM-bore')
    failure('shift','L',lambda a:a['low'].update(end_x_error_max_mm=12.),'P0-LM-bore')
    failure('cover','L',lambda a:a.update(stationary_cover_max_mm=.23),'P0-wall')
    failure('P0 first axis','L',lambda a:a['items']['AX-02'].update(centre_error_mm=.15),'P0-space')
    failure('legacy harness','L',lambda a:a.update(sample()))
    failure('legacy splice','Y',lambda a:a.update(synthetic()))
    failure('wrong stock','Y',lambda a:a.update(drawing_id='OTHER'))
    for key in aux['extra_take_up_max_mm']:
        failure('stock '+key,'Y',lambda a:a['extra_take_up_max_mm'].update({key:128.}),'预裁不足')
    def dispatch(items):
        with redirect_stdout(io.StringIO())as log:code=cli(items)
        assert code==0 or code==2
        return code,json.loads(log.getvalue())
    tests=0
    with TemporaryDirectory()as tmp:
        for command,module,a in [('fit-loom',f,new),('fit-tap',y,aux)]:
            path=Path(tmp)/'批次'/(command+'.json')
            args=[command,'--q26']
            blank=args+['--blank',str(path)]
            assert dispatch(args+['--design'])[0]==0
            assert dispatch(blank)[0]==0
            assert f.load(path)==module.form(q26=True)
            try:dispatch(blank)
            except FileExistsError:pass
            else:raise AssertionError('existing batch overwritten')
            path.write_text(json.dumps(a),encoding='utf-8')
            assert dispatch(args+['--batch',str(path)])[0]==0
            bad=copy.deepcopy(a)
            if command=='fit-loom':bad['low']['bore_inscribed_min_mm']=21.5
            else:bad['extra_take_up_max_mm']['C01-A']=4.
            path.write_text(json.dumps(bad),encoding='utf8')
            assert dispatch(args+['--batch',str(path)])[0]==2
            tests+=5
    report=dict(scope='Q26.1 / synthetic envelope cases only',legacy_functions=3,
        has_measurements=False,order=False,actuation=False,cli=tests,refused=len(rejected),
        nominal=original,illustration=ans,sample_tap=ytest,remaining=model.remaining())
    (DIR/'Tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    with (DIR/'TestCases.csv').open('w',encoding='utf-8-sig',newline='')as fil:
        csv.writer(fil,lineterminator='\n').writerows([['reader','case','result'],*rejected])
    print('low P0',len(rejected),'failures rejected and',tests,'commands, old forms retained')


if __name__=='__main__':run()
