"""Size external cut stock from CAD. Project cable ends to their carrier centrelines.
The extra length is consumed at the stationary end. Never add it to active bends.
"""
from collections import defaultdict
import numpy as np
import csv,math
from a350 import spec as s
from .export import writecsv
D=s.ROOT/'wiring'/'Cell'
def source(name,folder=D):
    with (folder/name).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def prepare():
    pts=defaultdict(list)
    for row in source('Centreline.csv'):
        pts[row['line']].append([float(row[x+'_mm'])for x in 'XYZ'])
    L={r['id']:float(r['ref_mm'])for r in source('Route.csv')}
    if len(pts)!=29 or set(pts)!=set(L):raise ValueError('stale CAD')
    P=['P'+str(i) for i in range(7)]
    # P0 starts at the cabinet-side edge of the CAD. Stations are cumulative.
    start=np.cumsum([0]+[L[k] for k in P])
    for a,b in zip(P,P[1:]):
        if np.linalg.norm(np.subtract(pts[a][-1],pts[b][0]))>.01:raise ValueError((a,b))
    split=[]; stations={}
    for branch,main in [('M1',0),('M2V',2),('M2D',2),('M3',3),('M4',3),('M5',3),('M6',3),
                        ('SL7',6),('EM',6),('SL8',6)]+[('AH'+x,6)for x in ('LOCK','UNLOCK','3','4','5')]:
        p=np.array(pts[P[main]]);d=np.diff(p,axis=0);u=pts[branch][-1]-p[:-1]
        l=np.linalg.norm(d,axis=1)
        t=np.clip((u*d).sum(axis=1)/(l*l),0,1)
        r=np.linalg.norm(d*t[:,None]-u,axis=1);i=np.argmin(r)
        a=(l[:i].sum()+l[i]*t[i])*L[P[main]]/l.sum()
        if r[i]>11:raise ValueError(('join',branch))
        b=start[main]+a
        stations[branch]=b
        split.append([branch,P[main],round(a,1),round(b,1),round(r[i],1),L[branch],round(b+L[branch],1)])
    writecsv(D/'Breakouts.csv','branch on at_mm chainage_mm radial_mm exposed_mm combined_mm'.split(),split)
    # Baseline at the cabinet-side edge + 650 mm allowance to the chosen fixed rail.
    # Additional separate entry allowance included in the two direct S2 leads.
    rows=[]
    def cut(tag,a,b,n,style,length,plus,note,tail=0,buy=None):
        raw=5*math.ceil((length+tail+plus)/5)
        if buy and buy<raw:raise ValueError((tag,buy,raw))
        rows.append([tag,a,b,n,style,round(length,1),tail,plus,buy or raw,'成品'if buy else '毛坯',note])
    for i,z in enumerate(s.MODELS,1):
        k='M2V' if i==2 else 'M'+str(i)
        cut('48-'+str(i),'FM'+str(i)+' / VM0',k,2,'18 AWG 单芯一红一黑',stations[k]+L[k],120,z+' 单独回线，双端标号',650)
    for j,(nodes,wire) in enumerate([(['M1','M2D','M3'],'C01'),(['M4','M6','M5'],'C02')],1):
        prev=0.
        for m,k in enumerate(nodes):
            last=m==2;st=stations[k]
            loc='Y'+str(j)+str(m+1)
            if st<prev or st==prev and not last:raise ValueError((k,prev,st))
            # Keep the far terminator at the end of its own lead. No passive star.
            cut(wire+'-'+chr(65+m),'S2.J'+str(12+2*j) if m==0 else 'Y'+str(j)+str(m),
                k if last else loc,1,'CAN 120 Ω 双绞对',st-prev+(L[k]if last else 0),
                70 if m==0 else 35,'末端并 120 Ω，核实原装终端' if last else 'H、L 两个独立三通压接，错开',700 if m==0 else 0)
            if not last:
                cut(wire+'-S'+str(m+1),loc,k,1,'26 AWG 信号对'if k=='M2D' else 'CAN 柔性短支线',L[k],35,
                    '压接后实测三通至收发器，含插头和板内走线小于 300')
                if L[k]+60>=300:raise ValueError('stub '+k)
            prev=st
        cut(wire+'-R','S2.J'+str(12+2*j)+'.3','REF'+str(j),1,'24 AWG 黑',45,55,'柜内参考点，禁止承担动力回流',240)
    for tag,n,ref in [('EM',8,'MT'),('SL7',3,'LS7'),('SL8',3,'LS8')]:
        cut(tag,{'EM':'X41 / BT','SL7':'X41 / PS2','SL8':'X41 / B8'}[tag],ref,n,'M8 直出柔性成品' if n==8 else 'SQ 配套柔性线',stations[tag]+L[tag],140,'插头外径及成型尾套先试配。多余长度留在柜端',650,5000)
    for k,a in zip(['AHLOCK','AHUNLOCK','AH5','AH3','AH4'],['TL.A','TU.A','V2.2','TV3.A','TV4.A']):
        cut(k,a,'MC-'+k[2:],1,'PU Ø4 × 0.75',stations[k]+L[k],120,'管壁热缩双端标号。套管避开插入段，按实物加计插深并方切',650)
    for x in source('ToolTubes.csv'):
        t=x['tube']
        cut(t,'T1-5'if t=='AT1' else 'T2-'+t[-1],'MH16.A'if t=='AT1'else 'ZP'+t[-1],1,'PU Ø4 × 0.75',
            float(x['exposed_mm']),40,'净露出长度另加两端实测插深，先插一端再量另一端')
    for k,a,b,cores,style in [('ET','MT1','YT',8,'M8 公头尾线'),('DSC','T1-C','YT',3,'D-M9P 自带线'),('DSO','T1-O','YT',3,'D-M9P 自带线')]:
        cut(k,a,b,cores,style,L[k],30,'线端留给分接与绝缘。夹具上禁止盘余线')
    for i in [1,2]:
        tag='D'+str(i)
        cut(tag,'D04-T'+str(i),'X12 / DI 电源',3,'PNP 自带线',L[tag],80,'走台下，避开支脚和检修盖',650,2000)
    cut('CAM-USB','CAM','PC',1,'USB 3 相机锁紧线',L['V1'],150,'路径名 V1，勿与电磁阀 V1 混接。接口和最小弯曲半径依成品核对',650,3000)
    cut('LDR-24','LDR','PD4',1,'CCS 原配线与延长线组合',L['V2'],150,'路径名 V2。含灯上自带 300 和拟用 2 m 延长线，核实外径和固定插接点',650,2300)
    writecsv(D/'Cut.csv','编号 起点 终点 根或芯数 规格 路径_mm 柜端预留_mm 修整_mm 备料每根_mm 形式 要求'.split(),rows)
    for i,k in enumerate(P):
        print(k,round(start[i],1),round(start[i+1],1))
    print('breakouts',len(split),'scheduled items',len(rows))
if __name__=='__main__':prepare()
