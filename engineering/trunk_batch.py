"""Offline checks of the 27-line trunk reader and the cut-to-span aliases."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import contextlib,io,json
from a350 import wristfit as f
from a350.__main__ import main as cli
from a350.vision import write
from .flex_pack import save

def sample():
    q=f.form(True,trunk=True)
    q.update(job='SYNTHETIC-ONLY',radial_cover_max_mm=.30,stationary_cover_max_mm=.20)
    for r in q['items'].values():
        r['centre_error_mm']=.06
        r['od_max_reading_mm']-=.02
        r['od_uncertainty_mm']=.02
    return q
def run():
    def assess(x):return f.screen(x,trunk=True)
    design=assess(None)
    template=f.form(trunk=True)
    q=sample();base=assess(q)
    failures=[]
    def stopped(reason,data,kind='invalid'):
        try:r=assess(data)
        except ValueError:assert kind=='invalid',reason
        else:assert kind=='hold'and r['status']==kind,reason
        failures.append(reason)
    assert base['status']=='geometry_only' and len(base['sections'])==27
    assert base['line_count']==design['line_count']==27
    assert .0146<base['minimum_mm']<.0147 and .0148<base['sections']['P3-space']['margin_mm']<.0149
    stopped('blank',template)
    stopped('incompatible version',f.form(True))
    stopped('invalid cover',q|{'stationary_cover_max_mm':False})
    stopped('excess cover',q|{'stationary_cover_max_mm':.23},'hold')
    for k in q['items']:
        error=deepcopy(q);error['items'][k]['od_max_reading_mm']+=.01
        stopped('OD '+k,error,'hold')
        del error['items'][k]
        stopped('missing '+k,error)
    bad=deepcopy(q)
    for k in ('SL7','EM'):bad['items'][k]['centre_error_mm']=.0675
    marginal=assess(bad)
    assert len(marginal['issues'])==1 and marginal['limiting']=='P3-space'
    stopped('EM SL7 only in bend',bad,'hold')
    charge={'C01-A':['P0','U0-P0'],'C01-B':['P0','P0-P1','P1','P1-P2','P2'],
            'C01-C':['P2','P2-P3','P3'],'C02-A':['U0-P0','P0','P0-P1','P1','P1-P2','P2','P2-P3','P3'],
            'C02-B':['P3','P3-P4']}
    incidence={}
    for k,groups in charge.items():
        load=deepcopy(q);load['items'][k]['centre_error_mm']=2.
        result=assess(load)
        affected={tag[:-6]for tag,v in result['sections'].items() if tag.endswith('-space') and v['margin_mm']<0}
        assert affected==set(groups),(k,affected,groups)
        incidence[k]=sorted(affected)
        stopped('travel '+k,load,'hold')
    real=f.fan.table
    for key in ('SpanPairs','SpanDesk','CombCheck','CombPairs'):
        for approx in ('repeated','deleted','invalid'):
            def malformed(name):
                data=real(name)
                if name==key:
                    if approx=='repeated':data.append(data[0])
                    elif approx=='deleted':data.pop()
                    else:data[0][{'SpanPairs':3,'SpanDesk':3,'CombCheck':8,'CombPairs':2}[key]]='nan'
                return data
            with patch.object(f.fan,'table',malformed):stopped(key+' '+approx,q)
    with TemporaryDirectory()as tmp:
        p=Path(tmp)/'first'/'TrunkBatch.json'
        def invoke(*flags):
            with contextlib.redirect_stdout(io.StringIO())as output:
                code=cli(['fit-loom','--trunk',*map(str,flags)])
            return code,json.loads(output.getvalue())
        assert invoke('--blank',p)[0]==0 and f.load(p)==template
        assert invoke('--design')==(0,design)
        for data,code in ((q,0),(bad,2)):
            write(p,data)
            assert invoke('--batch',p)==(code,assess(data))
        before=p.read_bytes()
        try:invoke('--blank',p)
        except FileExistsError:failures.append('overwrite record')
        else:raise AssertionError('overwrote')
        assert before==p.read_bytes()
    write(f.D/'TrunkBatch.json',template)
    write(f.D/'TrunkScreen.json',dict(scope='Nominal and synthetic only. No physical acceptance or device IO.',
          design=design,synthetic_006_mm=base,synthetic_two_00675_mm=marginal,
          tap_alias_check=incidence,failures_detected=len(failures),negative_tests=failures))
    records=[]
    for k,item in f.form(True,trunk=True)['items'].items():
        ref='48-'+str((int(k[-2:])+1)//2)if k.startswith('AX-')else k
        if k.startswith('QSL'):ref='SQ 原线'
        records.append([k,ref,item['od_max_reading_mm'],*['']*6])
    assert len(records)==27 and all(len(row)==9 for row in records)
    save('TrunkRecord','组号 下料号或来源 模型直径上限_mm 实测最大外径_mm 直径单侧不确定度_mm 中心偏差上界_mm 测点或证据 记录人 日期',records)
    print('Full trunk:',len(records),'physical channels,',len(failures),'negative results, 5 alias maps,',marginal['limiting'])
if __name__=='__main__':run()
