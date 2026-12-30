"""Independent checks. Recalculate geometry and the measured-envelope screen."""
from copy import deepcopy
import csv
import math
import json
from pathlib import Path
from a350 import assist as s


def read(f):
    with (s.D/(f+'.csv')).open(encoding='utf-8-sig',newline='')as fp:return list(csv.DictReader(fp))


def close(a,b,tol=2.e-6):
    if abs(a-b)>tol:raise AssertionError((a,b,tol))


def exercise():
    stats={'invalid':0,'outside':0,'within':0}
    def invalid(fn,*args):
        try:fn(*args)
        except (ValueError,UnicodeError):stats['invalid']+=1
        else:raise AssertionError((fn,args))
    def outside(fn,*args):
        z=fn(*args)
        if z['status']!='outside'or not z['issues']or z['release']:raise AssertionError(z)
        stats['outside']+=1
    def within(fn,*args):
        z=fn(*args)
        if z['status']!='within_model'or z['issues']or z['release']:raise AssertionError(z)
        stats['within']+=1
        return z
    for k in s.HASHES:s.archive(k)
    for v in [b'',b'\0',b'\xff',b'{"a":{"x":0,"x":1}}',b'{"a":NaN}',b'[Infinity]',b'0'*96001]:
        invalid(s.obj,v)
    a=s.obj(s.archive('Input/CurveExample.json'))
    b=s.obj(s.archive('Input/FixtureExample.json'))
    sample=within(s.matched,a,b)
    assert sample['example']
    real={**a,'record':'supplier','serial':'XX01','reference':'TEST-MOCK-01'}
    jig={**b,'record':'measurement','serial':'XX01','id':'S-B','reference':'TEST-MOCK-02'}
    assert not within(s.matched,real,jig)['example']
    outside(s.matched,a,jig)
    outside(s.matched,real,dict(jig,serial='XX02'))
    outside(s.matched,real,dict(jig,service_deg=s.at(167.),free_mm=167.))
    for fn,d,keys in ((s.envelope,a,s.KEYS[5:-1]),(s.fixture,b,s.VER[5:])):
        invalid(fn,dict(d,other=0))
        invalid(fn,dict(d,reference=''))
        invalid(fn,dict(d,reference='a\nb'))
        for k in d:invalid(fn,{i:v for i,v in d.items()if i!=k})
        for k in keys:
            for v in ('10',True,False,math.nan,math.inf,1.e9,None,{}):invalid(fn,{**d,k:v})
            if 'error'in k:invalid(fn,{**d,k:0.})
    for file,fn in [('CurveBlank',s.envelope),('FixtureBlank',s.fixture)]:
        invalid(fn,s.loadfile(s.D/'Input'/(file+'.json')))
    for fn,o in [(s.envelope,dict(a,record='supplier')),(s.fixture,dict(b,record='measurement')),
                 (s.envelope,dict(a,model='other')),(s.envelope,dict(a,intervals=[])),
                 (s.envelope,dict(a,stroke_mm=200.))]:invalid(fn,o)
    for k,v in [('F1_N',79.),('F1_N',90.),('F1_error_N',5.1),('force_error_N',36),
                ('low_C',11),('high_C',34),('stroke_mm',50.5),('speed_mm_s',15.99),('length_error_mm',.51),
                ('free_mm',165.5),('free_mm',170.5),('intervals',a['intervals'][1:]),('intervals',a['intervals'][:-1])]:
        outside(s.envelope,{**a,k:v})
    for j in range(len(a['intervals'])):
        for k,v in [('min_N',True),('min_N',None),('max_N',-1.),('max_N',float('inf')),('to_mm',.2),('from_mm',400)]:
            bad=deepcopy(a)
            bad['intervals'][j][k]=v
            invalid(s.envelope,bad)
        for k,v in [('min_N',3.),('max_N',170.)]:
            bad=deepcopy(a)
            bad['intervals'][j][k]=v
            outside(s.envelope,bad)
        if j:
            for delta in (-.001,.001):
                bad=deepcopy(a)
                bad['intervals'][j]['from_mm']+=delta
                invalid(s.envelope,bad)
    for k,v in [('low_deg',39),('low_deg',40),('high_deg',91),('high_deg',90),('angle_error_deg',.51),
                ('upper_offset_mm',.14),('lower_offset_mm',.14),('offset_error_mm',.13),
                ('lower_flex_mm',.059),('upper_flex_mm',.039),('lower_flex_mm',.11),('end_tilt_deg',3.),('tilt_error_deg',3.),('free_mm',171.),('free_mm',165.5),
                ('free_error_mm',3.),('service_deg',103.),('service_error_deg',15.)]:
        outside(s.fixture,{**b,k:v})
    for x in read('Torque'):
        out=s.query(x['path'],x['setup'])
        assert out['rig']==x['rig']and not out['release']
        for key in set(out)&set(x)-{'rig','setup','path'}:
            if x[key]:close(float(x[key]),out[key])
    for x in read('BOM'):
        dat=s.part(x['code'].lower())
        assert dat['part']==x
    invalid(s.query,'T2','6xP14')
    invalid(s.part,'S48-XX')
    invalid(s.query,'x',None)
    # Check the lever arm as the moment of a unit axial force around
    # the output axis, independently of the analytic derivative.
    for r in read('Travel'):
        t=float(r['angle_deg'])
        rad=math.radians(t)
        x=109.*math.cos(rad)
        y=109.*math.sin(rad)
        d=math.dist((x,y),(41.,-48.))
        m=(x*(y+48)-y*(x-41))/d
        close(s.at(d),t)
        close(d,float(r['gap_mm']))
        close(m,float(r['arm_mm']))
        close(s.roof(d-.3)[1],float(r['max_N']))
        close(s.roof(d+.3)[0],float(r['min_N']))
    val=sample['curve']
    loops=0
    for name in ('pair','R350'):
        for x in read(name):
            u=float(x['original_Nm'])+float(x['hardware_Nm'])
            d=float(x['gap_mm'])
            arm=float(x['arm_mm'])
            close(u-float(x['relief_Nm']),float(x['S48_Nm']))
            close(u-s.roof(d-.3)[1]*(arm+.45)*.001,float(x['strong_Nm']))
            close(u-s.roof(d+.3)[0]*(arm-.45)*.001,float(x['weak_Nm']))
            for r in a['intervals']:
                if r['from_mm']-.1<=d+.30 and r['to_mm']+.1>=d-.30:
                    assert val['minimum_Nm']-.00001<=u-(r['max_N']+1)*(arm+.45)*.001
                    assert val['peak_Nm']+.00001>=u-(r['min_N']-1)*(arm-.45)*.001
            loops+=1
    assert loops==27071 and val['buckets_samples']==78702
    summary=dict(**stats,paths=6,loads=101,parts=25,angles=1041,rows=loops,
         note='Synthetic and corrupt-input tests only. No serial port or actuator.')
    print(summary,flush=True)
    return summary


if __name__=='__main__':
    (s.D/'Offline.json').write_text(json.dumps(exercise(),indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
