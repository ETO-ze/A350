"""Repeatable bench tests, using synthetic tabular readings in a temporary directory."""
from copy import deepcopy
import csv,json,tempfile
from itertools import combinations
from pathlib import Path
import sys
from a350 import io12
from .io12_links import cables,Nets,cross_check,meter,W,save

def electronic():
    rows=cables()
    expected=cross_check(rows)
    assert len(expected)==12
    n=Nets(rows)
    # compare complete partition of all mated board nets after one open.
    active=[]
    for c in rows.values():
        for p in c.pins:
            if p[5]in n.pins:active.extend([p[3],p[5]])
    def nets(rows):
        g=Nets(rows)
        return {frozenset(k for k in active if g.root(k)==g.root(a))for a in active}
    baseline=nets(rows)
    visible=[];redundant=[]
    for k,c in rows.items():
        for j,p in enumerate(c.pins):
            if p[5]not in n.pins:continue
            trial=deepcopy(rows)
            trial[k].pins.pop(j)
            (redundant if nets(trial)==baseline else visible).append(p[0])
    assert set(redundant)=={'K09A-3','K09B-3'},redundant
    assert len(visible)==48 and len(active)==100
    assert 'S2.J7.3'not in {p[i]for c in rows.values()for p in c.pins for i in (3,5)}
    # Distinct board-level signal nodes and every inter-rail short at disconnected harness level.
    opened={p[0]for c in rows.values()for p in c.pins}
    checks=meter(rows)
    assert {r[2]for r in checks if r[1]=='C'}==opened
    groups={}
    for k,c in rows.items():
        groups.setdefault(k[:3]if k.startswith('K09')else k,[]).extend([p[3]for p in c.pins])
    pairs={tuple(sorted((r[3],r[4])))for r in checks if r[1]=='I'}
    assert pairs=={tuple(sorted(pair))for g in groups.values()for pair in combinations(g,2)}
    return dict(paths=len(expected),board_net_pairs=len(active)//2,changes=len(visible),
        single_open_hidden_in_mated_netlist=redundant,disconnected_cores=len(opened),intra_cable_pairs=len(pairs))

def records(d):
    head,*rows=io12.table((W/'Meter-blank.csv').read_bytes())
    path=d/'temporary.csv'
    def put(r,h=head):
        with path.open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f).writerows([h,*r])
    count=0
    def reject():
        nonlocal count
        try:io12.meter(path)
        except ValueError:count+=1
        else:raise AssertionError('corrupt meter log')
    put(rows);reject()
    for r in rows:r[-1]='1.000'if r[1]=='C'else'1000000.0'
    put(rows)
    a=io12.meter(path)
    assert a['continuity']==58 and a['over_range']==0 and a['min_cross_ohm']=='1000000.0'
    for r in rows:r[-1]='0'if r[1]=='C'else'OL'
    put(reversed(rows));b=io12.meter(path)
    assert b['over_range']==68 and b['min_cross_ohm']is None
    for ri,row in enumerate(rows):
        for c in (0,1,2,3,4,5,6,7):
            copy=deepcopy(rows)
            copy[ri][c]=copy[ri][c]+'x'if c<7 else('1.000000001'if row[1]=='C'else'999999.999999999')
            put(copy);reject()
    for idx in (0,3):
        for value in ('','NaN','+0','-1','Inf','0x0','1e7','-0.1','1.0 Ω','0.','1,0','0\n','MAX','0 0','０',' 1','ol','=0'):
            a=deepcopy(rows);a[idx][-1]=value;put(a);reject()
    for bad in (rows[1:],rows+[rows[0]],rows[:-1]+[rows[0]],[rows[0][:-1],*rows[1:]]):
        put(bad);reject()
    put(rows,['test',*head[1:]]);reject()
    put([rows[0][:-1]+['OL'],*rows[1:]]);reject()
    for raw in (b'',b'\xff',b'\x00'*131073,b'"x'):
        path.write_bytes(raw);reject()
    return dict(negative_cases=count,finite_boundary=True,all_overrange=True)

def lookups():
    valid=set()
    length=io12.ref_table('Lengths.csv')
    for r in io12.ref_table('Cores.csv'):
        for k in ('ID','Harness','A','B'):
            w=io12.wire(r[k].lower())
            assert r in w['cores']
            assert any(s['Harness']==r['Harness']for s in w['lengths'])
            valid.add(r[k])
    for r in io12.ref_table('Plugs.csv'):
        w=io12.wire(r['Board_ref'])
        assert r in w['plugs']
        valid.add(r['Board_ref'])
    assert len(io12.wire('k09')['cores'])==6
    assert len(io12.wire('IO12.J9')['plugs'])==3
    assert len(io12.wire('FIO1.J9')['cores'])==6
    assert len(io12.wire('S2.J7.3')['cores'])==2 and '留空'in io12.wire('RX')['tips'][-1]
    assert len(length)==21 and io12.check_file(io12.EXAMPLE)['frames']==375
    for x in ('','K99','..','RX-3','S2.J9.0','IO12.J17'):
        try:io12.wire(x)
        except ValueError:pass
        else:raise AssertionError(x)
    return dict(unique_tokens=len(valid),cable_legs=len(length),rx_pin3_empty=True)

def main(write=False):
    with tempfile.TemporaryDirectory()as tmp:
        data=dict(scope='Offline net partitions and synthetic data only. No measured electrical values.',
                  wiring=electronic(),meter=records(Path(tmp)),lookup=lookups())
    path=W/'Checks.json'
    if write:save(path,data)
    assert json.loads(path.read_bytes())==data
    print(json.dumps(data))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Requires assertions')
    main('--write'in sys.argv)
