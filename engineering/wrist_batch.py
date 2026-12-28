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
    assert result['status']=='geometry_only' and .033<result['sections']['K26Gaps']['margin_mm']<.034
    assert len(result['sections'])==11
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
    bad_case=deepcopy(case)
    for k in ('SL7','SL8','AH3','AHLOCK'):bad_case['items'][k]['centre_error_mm']=.06
    bad('placement +/-0.06 mm',bad_case,'hold')
    near=f.screen(bad_case)['sections']
    assert near['K26Gaps']['margin_mm']<0.<near['FanGap']['margin_mm']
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
        design=baseline,synthetic_004_mm=result['sections'],synthetic_006_mm=near,stopped=failures))
    print('Cold geometry:',len(result['sections']),'groups,',len(failures),'injected errors caught')
    print('Upstream +/-0.04 then +/-0.06. Exit separately.',
        result['sections']['K26Gaps'],near['K26Gaps'],near['FanGap'])
if __name__=='__main__':run()
