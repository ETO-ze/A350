"""Reconcile labels, connectors and Q1-C cut lengths. Pure document checks."""
import csv
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from a350 import linebook as w
from a350.vision import write

D=w.W.parent/'assembly'/'Q1C'
def save(p,h,rows):
    with p.open('w',newline='',encoding='utf-8-sig')as f:
        csv.writer(f,lineterminator='\n').writerows([h,*rows])
def test():
    lines,cut,members=w.records()
    tags={r[0]:r for r in lines}
    allinks=w.read(w.W/'Cabinet'/'Links.csv')
    result={}
    for i in (1,2):
        base='S2.J'+str(12+2*i)+'.'
        motors=['M1','M2D','M3'] if i==1 else ['M4','M6','M5']
        for j,part in enumerate(('H','L'),1):
            rows=w.trace(base+str(j))['routes']
            ends={x[k]for x in rows for k in ('a','b') if x[k].startswith('M')}
            assert len(rows)==5 and ends=={m+'.'+part for m in motors},ends
            result[f'CAN{i}{part}']=[x['id']for x in rows]
        ref=w.trace(base+'3')['routes']
        assert len(ref)==1 and ref[0]['b']=='REF'+str(i)
    for first,expected in [
        ('LS7.4','VL-17 SA11'),('LS8.4','VL-10 VL-11 TX-35 I08-2'),
        ('X41.08','TX-26 I03-2'),('MT.7','TX-32 I07-2'),('MT1.1','TC-01'),
        ('MT2.3','TC-02'),('X31.03','S02-3'),('PS2.3','TX-23 SA12 I02-2'),
        ('RW8.P1','VL-13 VL-14 VL-15 VL-16 VL-19'),('RW4.P2','LT-02 LT-06'),
        ('RW4.M2','LT-03 LT-07'),('V2.PE','EQ-09'),('AHLOCK','AHLOCK'),('T2-3','AT3')]:
        ids=[d['id']for d in w.trace(first)['routes']]
        assert set(ids)==set(expected.split()),(first,ids)
        result[first]=ids
    for k in ('X41.03','X31.03'):
        assert k in w.trace(k)['unused']
    for i in (1,2,3):
        k='V'+str(i)+'.1'
        a=w.trace(k,direct=True)
        assert len(a['found'])==2 and len(w.trace(k,family='AIR')['routes'])==1
        assert all(r['family']!='AIR'for r in w.trace(k,family='CP')['routes'])
    assert 'REF1 / OUT'in w.trace('S2.J14')['unused']
    assert w.trace('KY1.12')['unused'] and not w.trace('KY1.12')['routes']
    assert len(w.trace('C01-B',direct=True)['cut_references'])==1
    assert len(w.trace('C01-1',direct=True)['routes'])==1
    for row in lines:
        group=row[1]
        found,links=w.net(lines,allinks,[row])
        assert row in found
        if group in ('PE','AIR'):assert len(found)==1 and not links
        else:
            assert {g[1]for g in found}<={'CP','IN'}
            assert not any(k.startswith(('FU','FM'))for j in links for k in j)
        assert len({x[0]for x in found})==len(found)
    # Work in scratch copies, do not touch records at the workstation.
    tests=[]
    with TemporaryDirectory()as tmp:
        src=Path(tmp)
        for name in ('Cabinet/TubeList','Cabinet/WireList','Cabinet/Continuity','Cabinet/X51','Cabinet/TagData',
               'Cabinet/Bonding','Wrist/Termination','Wrist/Cut','Wrist/Stock','Wrist/Trim','Conductors','Terminals'):
            dest=src/(name+'.csv');dest.parent.mkdir(exist_ok=True)
            dest.write_bytes((w.W/(name+'.csv')).read_bytes())
        w.records(src)
        for file,tok,col,value in [
          ('Cabinet/TagData','TX-01',4,'FIO.J4.1'),('Cabinet/TubeList','AH3',2,'MC-4'),
          ('Cabinet/Bonding','EQ-01',2,'VM0.01'),('Wrist/Termination','SL7',2,'4'),
          ('Wrist/Stock','LINE-25',3,'1'),('Wrist/Cut','AH5',8,'1500'),('Wrist/Trim','SL7',13,'1'),
          ('Cabinet/WireList','TX-28',3,'MT.2'),('Cabinet/Continuity','TX-01',1,'X11.02'),
          ('Cabinet/X51','X51.01',7,'V3.1'),('Terminals','X41.04',2,'FIO.J1.1'),
          ('Conductors','I02-1',8,'X41.06')]:
            p=src/(file+'.csv');orig=p.read_bytes()
            table=list(csv.reader(orig.decode('utf-8-sig').splitlines()))
            entry=next(row for row in table if tok in row)
            entry[col]=value
            save(p,table[0],table[1:])
            try:w.records(src)
            except ValueError:tests.append([file,tok])
            else:raise AssertionError((tok,col))
            finally:p.write_bytes(orig)
    return lines,cut,members,result,tests
def main():
    D.mkdir(exist_ok=True,parents=True)
    lines,cut,members,res,tests=test()
    order=['IN','CP','PE','AIR']
    rows=sorted(lines,key=lambda r:(order.index(r[1]),r[0]))
    unused={k.split(' / ')[0]:note for k,note in w.read(w.W/'Cabinet'/'Unused.csv')}
    names=['线号','域','A端','B端','备料键','按键查长度_mm','形式','规格或延长芯色','原端标','通道','功能','同线别名','空位处理']
    sheets=[[ *r,' / '.join(unused[t]for t in r[2:4]if t in unused)]for r in rows]
    save(D/'Lines.csv',names,sheets)
    log=[]
    for key,kind,a,b,tag,mm,*_ in rows:
        what={'IN':'两端编号、连续性、相邻绝缘和拉检','CP':'端接或成品确认、通断、隔离和固定',
             'PE':'现场保护联结设计及独立检验记录号','AIR':'口号方向、插入或排气处理、泄漏记录号'}[kind]
        log.append([key,kind,a,b,tag,what,'','','','','',''])
    save(D/'PointCheck.csv',['线号','域','A端','B端','备料键','检查内容','实际标记或管色','实测或报告号','不符项','复核结果','人员','日期'],log)
    # The shared length is issued once per cut key. Each endpoint can then
    # look back to the one physical cable without extending a second order.
    pick=[]
    for k,r in cut.items():
        m=sorted(members[k])
        assert len(m)>0
        pick.append([k,r[8],r[9],' '.join(m),len(m),'','','','',''])
    save(D/'CutRecord.csv',['Wrist_Cut键','Q1C每根备料_mm','形式','使用该料的线号或管号','引用行数非数量',
              '实物料号','实际下料规格和根数','实测路径_mm','端部余量','签收日期'],pick)
    data=dict(scope='Desk check only. Air, PE and electrical endpoints remain distinct. Through-links only, no continuity inferred across fuses, shunts, relays or a tool. Seven additional site bonding topics not physical line IDs.',
        records=len(rows),kinds=dict(Counter(r[1]for r in rows)),stock_count=len(pick),
        two_ended_labels=265,exhaust=8,local_aliases=6,terms=44,through=36,parked=8,
        X51=16,additional_bonds=7,paths=res,synthetic_changes_rejected=tests)
    write(D/'Lines.json',data)
    print('Q1-C',len(rows),data['kinds'],len(pick),'cuts',len(tests),'rejections')
if __name__=='__main__':main()
