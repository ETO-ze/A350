"""Pin-to-pin test harness, continuity coupons and functional chain validation.
Links refer to the actual delivered pads of all three boards. Internal connections
of a switch/opto/shift-register are represented logically, not as DC shorts.
"""
import math
import csv
import numpy as np
from collections import Counter,defaultdict
from itertools import product,combinations
import json
from .io12_layout import (actual,contact,FAMILIES,DATUM,point,OUT,DOC,STAND,ROOT,sha,read,outlet)
from .io12_loom import cables
from .io12_export import save,writecsv
from a350.io12 import route
W=OUT/'Wiring'
class Nets:
    def __init__(self,rows):
        self.pins=actual()[1]
        self.parent={}
        for t in rows.values():
            for _,_,_,a,na,b,nb,_ in t.pins:
                if b in self.pins:
                    u,v=self.root(a),self.root(b)
                    if u!=v:self.parent[u]=v
    def net(self,p):
        n=self.pins[p][0]
        assert n and n!='NC',p
        return p.split('.')[0]+':'+n
    def root(self,p):
        n=self.net(p)
        while n in self.parent:n=self.parent[n]
        return n
    def connect(self,*pins):
        assert len(set(map(self.root,pins)))==1,pins
        return self.root(pins[0])
    def separate(self,*pins):assert len(set(map(self.root,pins)))==len(pins),pins

def cross_check(rows):
    n=Nets(rows)
    n.connect('S2.J9.1','FIO.U9.8','FIO.U9.15','S2.J7.1','S2.J1.2')
    n.connect('S2.J9.2','FIO.U9.16','FIO.C1.1')
    n.separate('S2.J9.1','S2.J9.2','FIO.J16.1','FIO.J16.2','FIO.D33.1','IO12.J16.1','IO12.D25.1','IO12.J16.2')
    n.connect('IO12.J16.2','IO12.J9.3','IO12.J9.6','S2.J25.3','S2.J26.3')
    n.connect('IO12.D25.1','FIO.J10.1','FIO.J11.1','IO12.C1.1')
    n.connect('S2.U3.87','S2.J7.2')
    for j,(mcu,sr)in enumerate(((78,1),(79,2),(81,10),(80,9))):
        n.connect(f'S2.U3.{mcu}',f'FIO.R{j+41}.1')
        n.connect(f'FIO.U9.{sr}',f'FIO.R{j+41}.2')
    shifts=[6,5,4,3,14,13,12,11]
    mcu=[7,8,9,86]
    outputs=[];path=[]
    def series(k,a,b):
        n.connect(a,f'FIO.R{k}.1')
        n.connect(f'FIO.R{k}.2',f'FIO.R{k+1}.1')
        n.connect(f'FIO.R{k+1}.2',b,f'FIO.R{k+2}.2')
    for j in range(1,9):
        k=5*j-4
        for num in range(4*j-2,4*j+1):
            n.connect('FIO.D33.1',f'IO12.R{num}.1',f'IO12.R{4*j-3}.1')
            n.connect(f'IO12.S{j}.1',f'IO12.R{num}.2')
        n.connect(f'IO12.D{j}.2','FIO.J16.2',f'FIO.U{j}.2',f'FIO.R{k+2}.1')
        series(k,f'IO12.S{j}.3',f'FIO.U{j}.1')
        n.connect(f'FIO.U{j}.3','FIO.U9.8')
        q=n.connect(f'FIO.U{j}.4',f'FIO.U9.{shifts[j-1]}',f'FIO.D{j+8}.2',f'FIO.R{k+3}.2')
        outputs.append(q)
        path.append([f'S{j}',f'J{j}.2',f'U{j}',f'U9.{shifts[j-1]}',f'D{j+8}',f'J9.6 / PC11',22,f'{1<<(j-1):02X}',q])
    for j in range(1,5):
        k=48+(j-1)*6;u=f'FIO.U{j+9}';q=f'FIO.Q{j}'
        n.connect(f'IO12.S{j+8}.1','IO12.J16.2')
        for num in range(7*j+26,7*j+29):
            n.connect(f'IO12.S{j+8}.3',f'IO12.R{num}.2')
            n.connect(f'IO12.R{num}.1',u+'.2',f'FIO.R{k+2}.1')
        series(k,'IO12.D25.1',u+'.1')
        n.connect(u+'.3',f'FIO.R{k+3}.1')
        n.connect(u+'.4','FIO.D33.1',f'IO12.R{7*j+31}.1',f'IO12.R{7*j+32}.1')
        n.connect(f'FIO.R{k+3}.2',q+'.1',f'FIO.R{k+4}.1')
        n.connect(q+'.3','FIO.J16.2',f'FIO.R{k+4}.2')
        n.connect(q+'.2',f'IO12.U{j}.2',f'IO12.R{7*j+32}.2')
        n.connect(f'IO12.R{7*j+31}.2',f'IO12.D{16+j}.1')
        n.connect(f'IO12.D{16+j}.2',f'IO12.U{j}.1')
        n.connect(f'IO12.U{j}.4',f'IO12.R{7*j+29}.2',f'IO12.R{7*j+30}.2')
        n.connect('IO12.D25.1',f'IO12.R{7*j+29}.1',f'IO12.R{7*j+30}.1')
        n.connect(f'IO12.U{j}.3',f'S2.R{51+j*2}.1')
        n.connect(f'S2.R{51+j*2}.2',f'S2.R{52+j*2}.1')
        n.connect(f'S2.R{52+j*2}.2',f'S2.U{11+j}.1')
        n.connect(f'S2.U{11+j}.2','IO12.J16.2')
        n.connect(f'S2.U{11+j}.3','S2.J9.1')
        out=n.connect(f'S2.U{11+j}.4',f'S2.R{j+60}.2',f'S2.U3.{mcu[j-1]}')
        outputs.append(out)
        path.append([f'S{j+8}',f'J{10+(j-1)//2}.{2+(j-1)%2}',f'U{9+j}',f'Q{j}',f'IO12 D{16+j}',
                     f'J{25+(j-1)//2}.{1+(j-1)%2} / '+['PC13','PC14','PC15','PD4'][j-1],23,f'{1<<(j-1):02X}',out])
    assert len(set(outputs))==12
    b={r['Designator']+'.'+r['Pin']:r['Pin_name']for r in read(ROOT/'hardware/S2/Documents/Pads.csv')}
    for p,name in zip([7,8,9,86,87,78,79,80,81],['PC13','PC14','PC15','PD4','PD5','PA15','PC10','PC11','PC12']):
        assert b['U3.'+str(p)].split('_')[0]==name
    for i,row in enumerate(path):
        q=route(i+1)
        assert q['key']==row[0] and int(row[-2],16)==q['fio' if row[-3]==22 else 'di']
        assert ('FIO1 '+row[1]) in q['path']
    return path

def meter(rows):
    sets=defaultdict(list)
    for t in rows.values():sets['K09'if t.key.startswith('K09')else t.key].extend(t.pins)
    tests=[]
    for bundle,cores in sets.items():
        for x in cores:
            tests.append([bundle,'C',x[0],x[3],x[5],'ohm_net','0..1.0',''])
        for n,(x,y)in enumerate(combinations(cores,2),1):
            tests.append([bundle,'I',bundle+'-I'+f'{n:02d}',x[3],y[3],'ohm','>=1000000 or OL',''])
    assert len(sets)==20 and Counter(q[1]for q in tests)=={'C':58,'I':68}
    return tests

def main():
    W.mkdir(parents=True,exist_ok=True)
    rows=cables()
    path=cross_check(rows)
    writecsv(W/'Functions.csv','Key FIO_in FIO_opto FIO_stage On_lamp S2_in Byte Mask_hex Logic_net'.split(),path)
    writecsv(W/'Meter-blank.csv','Harness Type ID A B Unit Limit Measured'.split(),meter(rows))
    plugs=[];wire=[];lines=[];stock=Counter();ft=Counter()
    for t in rows.values():
        for ref in (t.a,t.b):
            if ref not in FAMILIES or ref in [q[0]for q in plugs]:continue
            name,pin,awg,od,n,h=contact(ref)
            occupied=n-1 if ref=='S2.J7'else n
            capture='K09A + K09B'if ref=='IO12.J9'else t.key
            plugs.append([ref,capture,name,pin,n,occupied,awg,od,h,*outlet(ref)])
            stock[name]+=1;ft[pin]+=occupied
        for r in t.pins:
            a=contact(t.a)[1]if t.a in FAMILIES else 'DC'
            b=contact(t.b)[1]if t.b in FAMILIES else ('3V3 UART RX/GND'if t.b=='HOST'else 'fused bench tail')
            wire.append([*r,t.awg,t.od,a,b,t.blank])
        lines.append([t.key,t.title,t.stage,t.a,t.b,len(t.pins),t.awg,t.od,2*t.r,
                      round(t.length,3),round(t.bend,3)if t.bend<999 else '',t.reserve,t.blank])
    assert len(plugs)==34 and ft.total()==102
    assert stock==Counter({'XHP-3':16,'XHP-6':1,'PHR-2':8,'PHR-3':6,'PHR-6':1,'SHR-03V-S':1,'SHR-06V-S':1})
    assert ft==Counter({'SXH-001T-P0.6':54,'SPH-002T-P0.5S':34,'SPH-004T-P0.5S':6,'SSH-003T-P0.2-H':8})
    writecsv(W/'Plugs.csv','Board_ref Harness Housing Terminal Cavities Loaded AWG OD_mm Model_height_mm OutletX OutletY OutletZ'.split(),plugs)
    writecsv(W/'Cores.csv','ID Harness Function A A_net B B_net Colour AWG OD_mm Contact_A Contact_B Trial_blank_mm'.split(),wire)
    writecsv(W/'Lengths.csv','Harness Function Stage A B Cores AWG OD_mm Bundle_D_mm Model_exit_to_exit_mm R_min_mm Tail_mm Trial_blank_mm'.split(),lines)
    buy=[]
    for tag,table in [('Housing',stock),('Contact',ft)]:
        for k,qty in sorted(table.items()):
            spare=(1 if tag=='Housing'else max(4,math.ceil(qty*.15)))
            buy.append([tag,k,qty,spare,qty+spare,'pcs'])
    cuts=Counter()
    for r in wire:cuts[(r[8],r[7])]+=r[-1]
    for (awg,c),n in sorted(cuts.items()):
        target=100*math.ceil((n*1.1+100)/100)
        buy.append(['Wire',f'AWG{awg} {c}',n,target-n,target,'mm'])
    writecsv(W/'Buy.csv','Category Part Exact Spare Trial_buy Unit'.split(),buy)
    paths={t.key:dict(nodes=[[round(float(n),6)for n in v]for v in t.nodes],length_mm=round(t.length,6),
        diameter_mm=2*t.r,legs=[np.round(np.array(seg),6).tolist()for seg in t.segments])for t in rows.values()}
    save(W/'Paths.json',paths)
    save(W/'Summary.json',dict(bench='A350-IO12',signal_paths=len(path),harnesses=20,curves=len(rows),cores=len(wire),
         housings=len(plugs),crimps=ft.total(),cut_mm=sum(cuts.values()),meter_rows=len(meter(rows)),
         excludes='external DC protection, wire-end treatment, serial adaptor, consumables and field supply installation',
         tables={p.name:sha(p)for p in sorted(W.glob('*.csv'))if p.name in {'Buy.csv','Cores.csv','Plugs.csv','Lengths.csv','Functions.csv','Meter-blank.csv'}}))
    print(len(path),'channels',len(plugs),'housings',ft.total(),'crimps',len(wire),'cores',sum(cuts.values()),'mm')
if __name__=='__main__':main()
