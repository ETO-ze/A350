"""Offline regression tests for J45 records, machining outputs and nominal contact geometry."""
import csv
import io
import json
from pathlib import Path
import sys

import numpy as np

from a350 import jig45 as cli
from .j45_model import D, ROOT, SET, ST, POSE, parts, model, pieces, read, sha, job
from .j45_check import Audit
from .j45_scale import verify, A4, A3, SMALL, BIG


def data(name):
    return json.loads((D/(name+'.json')).read_bytes())


def encode(lines):
    f=io.StringIO()
    csv.writer(f,lineterminator='\n').writerows(lines)
    return f.getvalue().encode('utf-8-sig')


def sample(limit=0.):
    rows=list(csv.reader((D/'Blank.csv').read_text(encoding='utf-8-sig').splitlines()))
    for r in rows[1:]:
        if r[1]=='GAP':
            r[9]=r[5]
        else:
            r[6:9]=r[2:5]
    return rows


def meter():
    index=cli.source()
    assert index['nominal_deg']==list(POSE)
    items=sample()
    assert len(items)==38
    actual=cli.sheet(index,encode(items))
    r=cli.assess(index,actual)
    assert r['status']=='screened'and r['equivalent_deg']==[0.]*5
    assert not r['deviations']and all(d==0 for d in r['centre_offsets_mm'])
    assert cli.assess(index,cli.example(index))['status']=='remeasure'
    assert all(a['hand']==s.hand and a['tip']==s.pad for s,a in zip(SET,index['summary'].values()))
    for s in SET:
        v=cli.lookup(index,s.id.lower())
        assert len(v['stands'])==1 and len(v['points'])==(13 if s.axis==2 else 8)
    valid=invalid=0
    def reject(raw):
        nonlocal invalid
        try:
            cli.sheet(index,raw)
        except (ValueError,csv.Error):
            invalid+=1
            return
        raise AssertionError('accepted bad record')
    reject((D/'Blank.csv').read_bytes())
    reject(encode(items[:-1]))
    reject(encode(items+[items[-1]]))
    reject(b'a'*64001)
    reject(b'\xff')
    for n,row in enumerate(items):
        cols=[0,1,2,3,4,5,6,7,8,9]
        for col in cols:
            changes=[r.copy()for r in items]
            changes[n][col]='abc'
            reject(encode(changes))
        if not n:
            continue
        for val in ('','nan','-Inf','1e4','1,234','1.2.3','=1+1','±5','1501','1_000','0x10','8 8'):
            changes=[r.copy()for r in items]
            col=9 if row[1]=='GAP'else 8
            changes[n][col]=val
            reject(encode(changes))
        d=cli.sheet(index,encode(items))
        r=index['rows'][n-1]
        if r['mode']=='GAP':
            d[row[0]][0]+=.101
        else:
            d[row[0]]=[x+v*.101 for x,v in zip(d[row[0]],r['n'])]
        assert cli.assess(index,d)['status']=='remeasure',row
        valid+=1
    # Predict signs using all five face centres and closed-form massless
    # kinematics, then recover the same first-order five-axis perturbation.
    A=np.asarray(index['matrix_mm_per_rad'])
    rng=np.random.default_rng(4583)
    for _ in range(120):
        m=rng.uniform(-.002,.002,5)
        d=A@np.deg2rad(m)
        assert max(abs(d))<.06
        assert np.max(abs(np.rad2deg(cli.solve(A,d))-m))<.000001
        valid+=1
    for test in ('skew','range','tangent','angle'):
        v=cli.sheet(index,encode(items))
        if test=='skew':
            v['N5.YL'][0]+=.06
            v['N5.YR'][0]-=.06
        if test=='range':
            v['N2-X.A'][0]+=.031
            v['N2-X.B'][0]-=.031
        if test=='tangent':
            v['N4.D'][0]+=.26
        if test=='angle':
            for r in index['rows']:
                if r['mode']=='XYZ' and r['id'].startswith('N2.'):
                    v[r['id']]=[x+a*.08 for x,a in zip(v[r['id']],r['n'])]
        assert cli.assess(index,v)['status']=='remeasure'
        valid+=1
    print('probe cases',valid,'invalid files',invalid)
    return valid,invalid


def documents():
    a=data('Checks')
    assert a['count']['pairs']==43660 and a['pose']==list(POSE)
    assert all(sha(ROOT/f)==sig for f,sig in a['inputs_sha256'].items())
    for name,total in [('BOM',14),('Fasten',30),('Access',59),('Drill',41),('Locate',296),
                       ('Contact',5),('Retract',80),('Plug',111),('STEP',12),('Profiles',15)]:
        assert len(read(D/(name+'.csv')))==total,name
    assert all(sha(D/'STEP'/s['file'])==s['sha256']for s in read(D/'STEP.csv'))
    assert sum(int(r['qty'])for r in read(D/'BOM.csv'))==53 and len(model().items)==53
    assert all(r['handle_D18_start']=='75'for r in read(D/'Access.csv'))
    assert len(parts())==243 and len(data('Story')['parts'])==296
    assert a['max_intersection_mm3']<a['volume_tolerance_mm3']
    for row in read(D/'Contact.csv'):
        assert row['target_mm2']==row['covered_by_arm_mm2']==row['covered_by_stand_mm2']
    assert min(float(r['cases_lo_N'])for r in read(D/'Loads.csv'))>0.
    assert min(float(r['interval_lower_mm'])for r in read(D/'Infeed.csv'))>=1.479
    p=data('Plug')
    assert p['continuous_nominal_lower_mm']>=3.16
    assert sha(ROOT/p['file'])==p['sha256']
    assert [verify(BIG,A3),verify(SMALL,A4)]==data('Scale')
    b=data('Blender')
    assert all(sha(ROOT/f)==sig for f,sig in b['sources'].items())
    assert b['checked_transforms']==316665 and b['sha256']==sha(ROOT/'blender/A350-J45.blend')
    print('records, geometry manifests, scales and Blender verified')


def surface():
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.TopAbs import TopAbs_IN, TopAbs_OUT
    from OCP.gp import gp_Pnt
    audit=Audit()
    geom=audit.g
    by={s.id:s.arm for s in SET}
    count=0
    def test(name,x,inside):
        r=BRepClass3d_SolidClassifier(geom[name],gp_Pnt(*x),1.e-6).State()
        assert r==(TopAbs_IN if inside else TopAbs_OUT),(name,x,r)
    for row in cli.source()['rows']:
        k=row['id'].split('.')[0][:2]
        x=np.asarray(row['ref'][:3])
        if row['mode']=='GAP':
            n=np.zeros(3)
            n['XY'.index(row['edge'][1])]=1 if row['edge'][0]=='+'else -1
            test(k+'-Foot',x+n*.005,False)
            test(k+'-Foot',x-n*.005,True)
            foot=x+row['ref'][3]*n
            foot[2]=48.
            test('J45-01',foot+n*.005,False)
            test('J45-01',foot-n*.005,True)
        else:
            n=np.asarray(row['n'])
            test(k+'-Tip',x-n*.005,True)
            test(k+'-Tip',x+n*.005,False)
            test(by[k],x+n*.005,True)
            test(by[k],x-n*.005,False)
        count+=4
    assert count==148
    print('B-rep interior checks',count)
    return count


if __name__=='__main__':
    meter()
    if 'meter'not in sys.argv:
        documents()
        surface()
    if 'film'in sys.argv:
        from .j45_movie import MOV, inspect, FILM
        check=data('Movie')
        assert check['sha256']==sha(MOV)
        assert check['timeline']==sha(FILM.table) and check['subtitle']==sha(FILM.sub)
        print(inspect())
