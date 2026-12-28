"""Synthetic controls for the measured harness reader. No equipment access."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import contextlib,io,json
from a350 import wristfit as f
from a350.__main__ import main as cli
from a350.vision import write
def sample():
    x=f.form(True)
    x['job']='SYNTHETIC-ONLY'
    x['radial_cover_max_mm']=.3
    for a in x['items'].values():
        a['od_max_reading_mm']-=.02
        a['od_uncertainty_mm']=.02
        a['centre_error_mm']=.04
    return x
def run():
    baseline=f.screen()
    assert baseline['status']=='design_only'
    zero=f.form()
    case=sample()
    result=f.screen(case)
    assert result['status']=='geometry_only' and .0549<result['sections']['K26Gaps']['margin_mm']<.055
    assert len(result['sections'])==16
    failures=[]
    def bad(name,data,kind='invalid'):
        try:r=f.screen(data)
        except ValueError:assert kind=='invalid'
        else:assert kind=='hold'and r['status']=='hold',(name,r)
        failures.append(name)
    bad('blank form',zero)
    bad('nominal values used as a real job',f.form(True))
    for k,v in [('job','  '),('version','Q1-B'),('drawing_id','wrong'),('radial_cover_max_mm',-.002)]:
        bad(k,case|{k:v})
    for tag,val in [('od_max_reading_mm',None),('od_max_reading_mm',0.),('od_uncertainty_mm',0.),
             ('centre_error_mm',0.),('centre_error_mm',float('inf')),('od_max_reading_mm',float('nan')),
             ('od_max_reading_mm',True),('od_uncertainty_mm','0.01')]:
        bad_case=deepcopy(case);bad_case['items']['SL7'][tag]=val
        bad(tag+': '+str(val),bad_case)
    bad_case=deepcopy(case);del bad_case['items']['AX-10']
    bad('missing line',bad_case)
    bad_case=deepcopy(case);bad_case['items']['C01']=deepcopy(bad_case['items']['C02'])
    bad('extra line',bad_case)
    bad('thick wrapping',case|{'radial_cover_max_mm':.38},'hold')
    for k in case['items']:
        bad_case=deepcopy(case);bad_case['items'][k]['od_max_reading_mm']+=.06
        bad('OD '+k,bad_case,'hold')
    # Retest the old four-line interference, then use the same error on all
    # 15 lines. The remaining margin on the P4/5 wall is slightly smaller
    # than the pair margin. A second increase must stop either arrangement.
    affected=('SL7','SL8','AH3','AHLOCK')
    trials={}
    for name,which in [('four',affected),('all',case['items'])]:
        for amount in (.06,.08):
            trial=deepcopy(case)
            for k in which:trial['items'][k]['centre_error_mm']=amount
            reading=f.screen(trial)
            sections=reading['sections']
            assert sections['FanGap']['margin_mm']>0.
            if amount==.06:
                assert reading['status']=='geometry_only'
                assert .0149<sections['K26Gaps']['margin_mm']<.015
                assert all(a['margin_mm']>.0146 for a in sections.values())
                near=sections
            else:
                bad_case=trial
                bad(name+' placement +/-0.08 mm',bad_case,'hold')
                assert sections['K26Gaps']['margin_mm']<-.025
            trials[name+f'_{amount:.2f}']=sections
    assert near==trials['all_0.06'] and .0146<near['P5-wall']['margin_mm']<.0147
    with TemporaryDirectory()as tmp:
        path=Path(tmp)/'batch.json'
        path.write_text('{"items":{},"items":{}}',encoding='utf8')
        try:f.load(path)
        except ValueError:failures.append('duplicate field')
        else:raise AssertionError('duplicate accepted')
        for x,code in [(case,0),(bad_case,2)]:
            write(path,x)
            with contextlib.redirect_stdout(io.StringIO())as out:
                assert cli(['fit-loom','--batch',str(path)])==code
            assert json.loads(out.getvalue())==f.screen(x)
    write(f.D/'Batch.json',zero)
    write(f.D/'Screen.json',dict(scope='Design and synthetic cases only. No measurements or signoff.',
        design=baseline,synthetic_004_mm=result['sections'],synthetic_006_mm=near,
        synthetic_008_mm=trials['all_0.08'],four_line_retest={k:v for k,v in trials.items() if k.startswith('four')},
        stopped=failures))
    print('Cold geometry:',len(result['sections']),'groups,',len(failures),'injected errors caught')
    print('Upstream +/-0.04 then +/-0.06. Exit separately.',
        result['sections']['K26Gaps'],near['K26Gaps'],near['FanGap'])
if __name__=='__main__':run()
