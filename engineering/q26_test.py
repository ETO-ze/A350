"""Independent YT1 oracle. Synthetic records only. No connected instruments."""
import argparse
import csv
import io
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from a350 import q26 as q


def edges(stage):
    pins=lambda name,n:{name+'.'+str(i)for i in range(1,n+1)}
    if stage=='cable':
        tags=pins('MT1',8)|pins('P1',8)
        closed=[('MT1.'+str(i),'P1.'+str(i))for i in range(1,9)]
    elif stage=='t2':
        tags=pins('MT2',8)
        closed=[('MT2.3','MT2.4')]
    else:
        k='J1'if stage=='board'else'MT1'
        tags=pins(k,8)|pins('J2',3)|pins('J3',4)
        closed=[(k+'.1',k+'.2'),(k+'.6','J2.2'),(k+'.7','J3.2')]
        closed+=list(combinations((k+'.5','J2.3','J3.3'),2))
        closed+=list(combinations((k+'.8','J2.1','J3.1'),2))
    return {frozenset(t):set(t)in list(map(set,closed))for t in combinations(tags,2)}


def encode(table):
    buf=io.StringIO()
    csv.writer(buf).writerows(table)
    return buf.getvalue().encode()


def exercise():
    totals=dict(pairs=0,within=0,mutations=0,invalid=0,swaps=0)
    def invalid(call,*args,**kw):
        try:call(*args,**kw)
        except (ValueError,OSError,csv.Error):totals['invalid']+=1
        else:raise AssertionError('accepted invalid data')
    for stage in q.STAGES:
        oracle=edges(stage)
        results=q.pairs(stage)
        assert {frozenset(k):v for k,v in results.items()}==oracle
        forms=q.template(stage,'S-001','M-002')
        invalid(q.check,stage,forms)
        header,*table=list(csv.reader(io.StringIO(forms.decode('utf-8-sig'))))
        demo=q.demonstration(stage)
        assert demo['status']=='simulated'and not demo['release'] and demo['example']
        totals['pairs']+=len(table)
        for row in table:
            on=oracle[frozenset(row[4:6])]
            row[6:]=['1.9','0.1']if on else ['>1000000.5','0.5']
        for rows in (table,[r[:4]+[r[5],r[4]]+r[6:] for r in reversed(table)]):
            data=encode([header,*rows])
            z=q.check(stage,data,'S-001','M-002')
            assert z['status']=='within_screen'and not z['release']
            totals['within']+=1
        raw=encode([header,*table])
        for i,row in enumerate(table):
            t=row[6]
            row[6]='9000000' if t[0]!='>'else '0.01'
            z=q.check(stage,encode([header,*table]))
            assert z['status']=='hold'and not z['release']and len(z['faults'])==1
            assert z['faults'][0]['row']==i+2
            row[6]=t
            totals['mutations']+=1
        if stage=='cable':
            for a,b in combinations(range(1,9),2):
                f={f'P1.{a}':f'P1.{b}',f'P1.{b}':f'P1.{a}'}
                wrong=[r[:4]+[f.get(x,x)for x in r[4:6]]+r[6:] for r in table]
                z=q.check(stage,encode([header,*wrong]))
                assert z['status']=='hold'and len(z['faults'])==4
                totals['swaps']+=1
        for bad in (b'',b'\xff',b'\x00'*100001,raw+b'\r\n',encode([header,table[0],*table]),
                    encode([header,*table[1:]]),encode([header[::-1],*table]),encode([header,*table,[]])):
            invalid(q.check,stage,bad)
        for col,values in enumerate([['1'],['other'],['S-002','=1+1','SYNTHETIC'],['UNKNOWN','M-003'],
                ['PAP.8',table[0][5]],['?'],['-1','inf','nan',' 0','0e1','OL','3,4','>','', '＝2','7Ω','00.1'],
                ['', 'NaN','1e0','-0.1','0.0000000001','<1']]):
            for s in values:
                r=table[0][:]
                r[col]=s
                invalid(q.check,stage,encode([header,r,*table[1:]]))
        invalid(q.check,stage,raw,serial='FOREIGN')
        invalid(q.check,stage,raw,closed='2.001')
        invalid(q.check,stage,raw,opened='999999')
        for on in (True,False):
            row=next(r for r in table if oracle[frozenset(r[4:6])]==on)
            old=row[6:]
            row[7]=str(float(old[1])+.001)
            assert q.check(stage,encode([header,*table]))['status']=='hold'
            if on:
                row[6:]=['>0','0']
                assert q.check(stage,encode([header,*table]))['status']=='hold'
            row[6:]=old
    assert totals['pairs']==totals['mutations']==358 and totals['swaps']==28
    ipc=q.IPC.read_bytes()
    pads=(q.YT/'Documents/Pads.csv').read_bytes()
    for orig,patch in [(b'317OPEN ',b'317TS24 '),(b'009449Y',b'009450Y'),(b'317N/C',b'317ID1')]:
        invalid(q.reconcile,ipc.replace(orig,patch,1),pads)
    with TemporaryDirectory() as d:
        bad=Path(d)/'sub.ipc'
        bad.write_bytes(ipc+b'\n')
        invalid(q.board,bad)
        p=argparse.ArgumentParser()
        q.command(p.add_subparsers())
        saved=Path(d)/'empty.csv'
        a=p.parse_args(['q26','board','--blank',str(saved),'--serial','UNIT','--meter','DMM'])
        assert q.run(a)['status']=='blank'
        saved.write_bytes(b'preserve')
        invalid(q.run,a)
        assert saved.read_bytes()==b'preserve'
    return totals


if __name__=='__main__':print(exercise())
