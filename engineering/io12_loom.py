"""Bench cables. Bundle center lines are between wire exits, not contact datums.
The two PH3 branches of K09 terminate in the same XH6. No crimps shorted together.
"""
import math,csv
from dataclasses import dataclass
from itertools import combinations
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree
from .io12_layout import (actual,outlet,contact,FAMILIES,COLS,STAND,ROOT,read,by,
                         piece,plug,BLACK,RED,GOLD,WHITE,STEEL)
from .harness import bent
from .export import writecsv

RUBY='A51A30';COPPER='DFA455';DARK='364659';BLUE='317E9A'
@dataclass
class Cable:
    key:str
    title:str
    stage:str
    a:str
    b:str
    pins:list
    r:float
    color:str
    nodes:list
    curve:list
    segments:list
    bend:float
    length:float
    awg:int
    od:float
    reserve:int
    blank:int

EXTERNAL={'HOST':('GND','RX3V3'),'CTRL':('24V_C','0V_C'),'FIELD':('24V_F','0V_F'),'TEST':('24V_T','0V_T')}

def cables():
    rows={};pins=actual()[1]
    def add(key,title,stage,a,b,net_a,net_b,colors,rad,col,mid,R,external=None,branch=0):
        colors=colors.split();n=len(colors)
        assert n==len(net_a.split())==len(net_b.split())
        end=outlet(b,branch)if external is None else np.array(external,float)
        assert (external is None)==(b in FAMILIES)
        begin=outlet(a)
        pts=[begin,*mid,end]
        segments=[]
        v,bend=bent(pts,R,step=.28,segments=segments)
        # Exact centre length per tangent line or circular arc.
        length=0.
        for s in segments:
            if len(s)==2:length+=math.dist(*s)
            else:
                d=math.dist(s[0],s[1])
                angle=math.acos(np.clip((s[1]-s[0])@(s[2]-s[1])/(d*d),-1,1))
                length+=d*angle/math.sin(.5*angle)
        assert 0<=length-np.linalg.norm(np.diff(v,axis=0),axis=1).sum()+1e-7<.030
        if a in FAMILIES:
            _,_,awg,diam,qty,_=contact(a)
            assert n==qty or (a=='S2.J7' and n==2 and qty==3)
        else:awg,diam=20,1.76
        if b in FAMILIES:
            _,_,g,d,q,_=contact(b)
            assert g==awg and diam==d and q==(n*2 if branch else n)
        edges=[]
        for i,(na,nb,c) in enumerate(zip(net_a.split(),net_b.split(),colors),1):
            pin_a=a+'.'+str(i);idx=i+(3 if branch==2 else 0)
            pin_b=(b+'.'+str(idx))if b in FAMILIES else b+'.'+EXTERNAL[b][idx-1]
            assert pins[pin_a][0]==na,(pin_a,na,pins[pin_a])
            if b in FAMILIES:assert pins[pin_b][0]==nb,(pin_b,nb,pins[pin_b])
            else:assert EXTERNAL[b][idx-1]==nb
            edges.append([key+f'-{i}',key,title,pin_a,na,pin_b,nb,c])
        extra=0 if b in FAMILIES else (250 if b=='HOST'else 350)
        # Rough first-article stock only. Retain field tail until actual source is in place.
        blank=145 if key=='H01'else 5*math.ceil((length+extra+max(24,.08*length))/5)
        rows[key]=Cable(key,title,stage,a,b,edges,rad,col,[list(p)for p in pts],v,segments,bend,length,awg,diam,extra,blank)
    for i in range(1,9):
        a,b=f'FIO.J{i}',f'IO12.J{i}'
        x,y,z=outlet(a);u,v,w=outlet(b)
        assert x==u
        add(f'K{i:02d}',f'输入 {i}','11',a,b,f'P24 IN{i} 0VF',f'P{i} I{i} Z{i}',
            '棕 黑 蓝',1.58,RUBY if i%2 else DARK,[(x,v,z)],18.)
    add('H01','移位回读','09','S2.J9','FIO.J9','GND VEX CS3_N SCK3 MOSI3 MISO3','GND VEX PL_N CLOCK SER Q7',
        '黑 红 橙 黄 蓝 白',1.85,WHITE,[(-44.60,93.,132.65),(8.15,93.,115.50)],13.)
    for j in range(2):
        a='S2.J'+str(25+j)
        x,y,z=outlet(a);u,v,w=outlet('IO12.J9',j+1)
        add('K09'+'AB'[j],'回读 '+('1/2'if j==0 else'3/4'),'08',a,'IO12.J9',
            f'IN{1+2*j} IN{2+2*j} DI_COM',f'DI{1+2*j} DI{2+2*j} T0','白 黄 蓝',
            1.6,BLUE if j==0 else DARK,[(x,72.,z),(x,72.,75.),(x,v,75.),(u,v,75.)],13.5,branch=j+1)
    for j in range(2):
        a,b=f'FIO.J{10+j}',f'IO12.J{10+j}'
        x,y,z=outlet(a);u,v,w=outlet(b)
        edge=-27.5 if not j else 124.
        add('K'+str(10+j),'先导 '+('1/2'if j==0 else'3/4'),'10',a,b,
            ('VL12 DO1 DO2'if j==0 else'VL34 DO3 DO4'),('T24 LOW1 LOW2'if j==0 else'T24 LOW3 LOW4'),
            '红 白 黄',1.6,COPPER,[(x,114.,z),(edge,114.,z),(edge,v,z),(u,v,z)],13.5)
    for j in range(4):
        a,b=f'FIO.J{12+j}',f'IO12.J{12+j}'
        x,y,z=outlet(a);u,v,w=outlet(b)
        assert u==COLS[j]
        add('K'+str(12+j),'模拟负载 '+str(j+1),'06',a,b,f'P24 RET{j+1}',f'F{j+1} RET{j+1}',
            '红 黑',1.34,BLUE if j%2 else DARK,
            [(x,113.5,z),(x,113.5,17.),(u,86.,17.),(u,-23.,17.),(u,-23.,73.),(u,v,73.)],13.5)
    add('RX','只接收','12','S2.J7','HOST','GND TX2','GND RX3V3','黑 黄',1.04,WHITE,
        [(-22.7,110.,150.82),(-22.7,110.,186.)],12.,external=(-22.7,225.,186.))
    add('DC1','控制板电源','04','S2.J1','CTRL','VIN GND','24V_C 0V_C','红 黑',2.05,RUBY,
        [],20.,external=(-168.,139.6,148.075))
    add('DC2','现场板电源','05','FIO.J16','FIELD','RAW24 0VF','24V_F 0V_F','红 黑',2.05,RUBY,
        [(86.,139.5,26.)],20.,external=(165.,139.5,26.))
    add('DC3','测试板电源','07','IO12.J16','TEST','RAW T0','24V_T 0V_T','红 黑',2.05,RUBY,
        [],20.,external=(165.,41.5,40.1))
    assert len(rows)==21 and sum(len(t.pins)for t in rows.values())==58
    assert 118<=rows['H01'].length<=133 and rows['H01'].blank<=150
    terminal=[p[i]for t in rows.values()for p in t.pins for i in (3,5)]
    assert len(terminal)==len(set(terminal))
    assert set(c.rsplit('.',1)[0]for c in terminal if c.split('.')[0] in ('S2','FIO','IO12'))==set(FAMILIES)|{'S2.J1','FIO.J16','IO12.J16'}
    return rows

def plugs(rows):
    done=set()
    for t in rows.values():
        for r in (t.a,t.b):
            if r not in FAMILIES or r in done:continue
            done.add(r)
            yield plug(r,'08'if r=='IO12.J9' else '07'if 'IO12.'in r and t.stage=='06' else t.stage)
    assert done==set(FAMILIES)

def pair_clear(rows):
    rv=[]
    trees={k:cKDTree(t.curve)for k,t in rows.items()}
    for a,b in combinations(rows.values(),2):
        dist,ids=trees[b.key].query(a.curve)
        i=dist.argmin();j=ids[i]
        # Subtract half one sample interval on each bundle. Covers every point of either arc.
        rv.append((round(float(dist[i])-a.r-b.r-.28,5),a.key,b.key,
                  a.curve[i].round(3).tolist(),b.curve[j].round(3).tolist()))
    return sorted(rv)

if __name__=='__main__':
    rows=cables()
    for t in rows.values():
        print(t.key,round(t.length,2),t.blank,round(t.bend,3))
    print('plugs',len(list(plugs(rows))))
    for row in pair_clear(rows)[:4]:print(row)
