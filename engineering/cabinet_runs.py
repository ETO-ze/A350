"""Secondary wiring and tube cut planning for CP01/CP02.

Cross-reference every baseline net. A coordinate marks a wire-entry region,
not a screw location. Rectilinear channels and service allowances determine
rough cuts. Final routing, bend radii, strip and crimp lengths need a fixture.
"""
from .cabinet_layout import *
from collections import defaultdict,Counter
from dataclasses import dataclass
from itertools import combinations
import heapq,re,json

ST=ROOT/'wiring'/'Station';CE=ROOT/'wiring'/'Cell'
ELECTRIC=read(ST/'Wires.csv')
AIR=read(ST/'Air.csv')
BASE={r[0]:r for r in read(CE/'Cut.csv')}
TAIL={r[0]:tuple(map(float,r[1:]))for r in read(CE/'Bench/Extensions.csv')}
POWER={int(r[0]):r for r in read('verification/BranchPower.csv')}
FAN={r[2]:(float(r[6]),float(r[7]))for r in read('wiring/Rack/Fanout.csv')}
def ceil5(v):return 5*math.ceil(v/5.)
def rectlen(a,b):return float(np.abs(np.subtract(a,b)).sum())
def via(*a):return sum(rectlen(b,c)for b,c in zip(a,a[1:]))
def digits(x):return int(re.search(r'\d+',x).group(0))
def plus(s):return s[0]if s[0]!='-'else s[1]
def pin(e):return e.split('.',1)[0]
def airpoint(u,v,n):return xyz('CP02',u,v,n)
def leg(point,track,branch=0):return point,track,branch
# Capture at the center of each channel. Upper/lower duct transitions have
# free spans. Signal and drive networks stay disjoint except the single bond.
LANES={'C81':(0,49,75,735),'C82':(0,49,735,1021),'LACE':(0,171,90,345),
       'C83':(0,199,44,312.5),'C84':(0,199,735,1021),
       'C85':(0,357,44,312.5),'C86':(0,357,735,1021),
       'C87':(0,549,345,735),'C88':(1,44,44,369),
       'C89':(1,345,49,549),'C90':(1,735,49,549)}
def axis(k,t):
    a,f,l,r=LANES[k];t=min(r,max(l,t))
    return (f,t,30.)if a else(t,f,30.)
ENTRY_N={'V1':118.,'V2':127.,'V3':136.,'PS0':59.,'PS1':49.,'PS2':39.,'PS6A':104.,'PS6B':80.}
def ports():
    e={}
    def link(n,x,y,z,k,extra=0):
        q=(float(x),float(y),float(z))
        e[n]=leg(q,(k,axis(k,q[LANES[k][0]])),extra)
    for n,(x,y)in FAN.items():
        link(n,PATCH[0]+x,PATCH[1]-math.copysign(151.2,y),47,'C81'if y>0 else'C87')
    for k,(r,t,u,v)in DIN.items():
        if k.startswith('X51.'):
            link(k+'F',u,111.8,32,'C81');link(k+'I',u,142.2,32,'LACE')
        elif k in ('REF1','REF2'):link(k,u,111.8,32,'C81')
        elif t=='CF':
            link(k+'.1',u,v-45,53,'C83'if r=='CR2'else'C84')
            link(k+'.2',u,v+45,53,'C85'if r=='CR2'else'C86')
        elif t in ('PT13+','PT13-','PT6'):
            # IN is the large feed. Number standard ports left to right in
            # two rows. Do not bridge adjacent distribution blocks.
            power=k in ('VM+','VM0')
            if t!='PT6':
                channel={'CR1':'LACE','CR2':'C85','CR5':'C86'}[r]
                link(k+'.IN',u,v+20,32.4,channel)
            for j in range(1,(6 if t=='PT6'else 12)+1):
                top=j<=6;delta=((j-1)%6-2.5)*4.
                layer=({'CR1':'C81','CR2':'C83','CR4':'C82','CR5':'C84'}if top else
                       {'CR1':'LACE','CR2':'C85','CR4':'C84','CR5':'C86'})[r]
                if k=='VM0' and j<=6:layer='C85'
                if k=='B0' and j in (5,6):layer='C81'
                link(k+'.'+str(j),u+delta,v+(-10 if top else 10),32.4,layer)
        elif t=='TG':
            # Project terminal numbering, viewed from the front. A and B sides
            # each have two internally common springs. No cross-jumper.
            for top in (True,False):
                for j,dy in [(1,36.),(2,25.)]:
                    link(k+('.P' if top else '.M')+str(j),u,v+(-dy if top else dy),
                         36.5,'C82' if top else 'C84')
        elif t=='PLC':
            for j in ['A1','A2','11','12','14']:
                trigger=j.startswith('A')
                link(k+'.'+j,u,v+(-32. if trigger else 32.),84.,'C82'if trigger else'C84')
        elif k in ['PS24','PS48']:
            for s,dx in [('+',-5),('-',5)]:
                link(k+'.'+s,u+dx,v-62,T[t].n-16,'C85'if k=='PS48'else'C86')
        elif k=='DC12':
            for side in ('IN','OUT'):
                for sign,dx in [('+',-3),('-',3)]:
                    link(k+'.'+side+sign,u+dx,v+(45 if side=='IN'else-45),58,
                         'C86'if side=='IN'else'C84')
    for j in (1,2):link('RD.'+str(j),RD[0]+(2*j-3)*14.3,RD[1],3.4,'C88')
    for j in [3,4,5,8]:link('DSR.'+str(j),DSR[0]-51.5,432.+(j-3)*8.,22,'C88')
    for j,t in enumerate(['13','14','23','24','33','34']):link('KQ.'+t,930.+j*10.,401,100,'C86',250)
    for j,t in enumerate(['13','14']):link('KOK.'+t,1000.+j*10.,401,100,'C86',250)
    for j,t in enumerate(['IN+','OUT+']):link('PROT.'+t,320.,440.+j*10.,110,'C85',650)
    for j,t in enumerate(['+','-']):link('PD4.T1'+t,850+j*4.,-15.,25.,'C82',760)
    for j,x,y,z,length in [('J14',-98.85,93.,21.15,44.85),('J16',-77.2,93.,20.75,45.43)]:
        for wire in (1,2,3):link('S2.'+j+'.'+str(wire),x+540,300-y,z+23,'C81',length)
    # Panel entry at the first supported break-out, not a connector.
    for k,u in [('P0',91.),('D1',99.),('D2',110.)]:link(k,u,49,30,'C81')
    link('BUS48',44,68,30,'C88')
    for name,n in ENTRY_N.items():link('HA-'+name,230.-n,29.,30.,'C81')
    return e
PORT=ports()
class Grid:
    def __init__(self,ports=None):
        self.port=PORT if ports is None else ports
        on=defaultdict(set)
        for k,(a,f,lo,hi)in LANES.items():
            on[k].update((axis(k,lo),axis(k,hi)))
        for _,(c,x),extra in self.port.values():on[c].add(x)
        for k,(a,f,lo,hi)in LANES.items():
            for j,(b,g,l,h)in LANES.items():
                if a!=b and lo<=g<=hi and l<=f<=h:on[k].add(axis(k,g))
        self.paths=defaultdict(list);self.points=on
        for tag,pts in on.items():
            a=sorted(pts)
            for p,q in zip(a,a[1:]):
                self.paths[p].append((q,tag));self.paths[q].append((p,tag))
    def path(self,a,b):
        (p,(j,x),e),(q,(k,y),f)=self.port[a],self.port[b]
        if {a,b}=={'B0.10','VM0.8'}:
            return via(p,(329,p[1],98),(329,q[1],98),q)+e+f,'BOND',[]
        done=set();s=[(0.,x,[])]
        while s:
            d,u,h=heapq.heappop(s)
            if u in done:continue
            done.add(u)
            if u==y:
                h2=[]
                for tag in [j]+[t for t,m,n in h]+[k]:
                    if not h2 or h2[-1]!=tag:h2.append(tag)
                return d+via(p,x)+via(q,y)+e+f,' '.join(h2),h
            for v,t in self.paths[u]:heapq.heappush(s,(d+rectlen(u,v),v,h+[(t,u,v)]))
        raise ValueError((a,b,j,k))
GRID=Grid()
def extension(key):
    if key=='BUS48':base='P0'
    else:base=key
    x,y,z,u=TAIL[base]
    target=PORT[key][0]
    return u+rectlen(xyz('CP01',*target),(x,y,z))
# Resistors are loads, never zero-ohm links. Black-box comparisons use the
# original device ports with both component carriers unplugged.
LOAD_LINKS=[['BT.1','BT.5'],['B0.1','B0.11'],['RW4.P1','RW4.P2'],
            ['RW4.M1','RW4.M2'],['RW8.P1','RW8.P2'],['RW8.M1','RW8.M2']]
def load_wires():
    out=[]
    for n,g,a,b,c,s,r in ELECTRIC:
        if n=='LT-02':
            assert (a,b)==('K4.14','PD4.T1+')
            b='RW4.P1';r='K4 常开下游。上侧两孔同电位'
        if n=='LT-03':
            assert (a,b)==('DC12.OUT-','PD4.T1-')
            b='RW4.M1';r='触发负端。下侧两孔同电位，勿接 B0'
        out.append([n,g,a,b,c,s,r])
        if n=='VL-18':
            out.extend([['VL-19','VL','BT.5','RW8.P1','工具并载','0.34 mm² 棕','工具电源分支，位于两个许可触点之后'],
                        ['VL-20','VL','RW8.M1','B0.11','工具并载','0.34 mm² 蓝','回 24 V 控制负端，勿接 RW4']])
        if n=='LT-05':
            out.extend([['LT-06','LT','RW4.P2','PD4.T1+','触发并载','0.34 mm² 橙','触发正端，按实物端子核对'],
                        ['LT-07','LT','RW4.M2','PD4.T1-','触发并载','0.34 mm² 蓝','独立触发回线，按实物端子核对']])
    assert len(out)==161
    return out
def physical():
    rows=[]
    for n,g,a,b,c,s,r in load_wires():
        if g=='EQ':
            rows.append([n,g,a,b,c,s,r]);continue
        ends=[PIN51[e]+'I'if e in PIN51 else e for e in [a,b]]
        if ends!=[a,b]:
            r=('柜内侧。'if not r else r+'。')+'经 X51 到配气侧'
        if g=='TX'and n in ('TX-01','TX-03','TX-16','TX-02','TX-04','TX-17')or g=='LV'and n not in ('LV-01','LV-02'):
            s='18 AWG '+s.split()[-1]
        rows.append([n,g,*ends,c,s,r])
    for j,(a,x)in enumerate(PIN51.items(),1):
        k=pin(a);core='1'if a.endswith('.1')else'2'
        rows.append([f'SA{j:02d}','SA',x+'F',a,'HA-'+k,'芯 '+core+' / '+('0.5'if k in VALVES else'0.75')+' mm²','黄绿芯另见 EQ'])
    assert len(rows)==177
    return rows
WIRES=physical()
def verify():
    # Collapse every continuation and the 16 feed-throughs. Exactly match
    # 161 directed links after adding the two shunts.
    a={k[2][:-1]+'I':k[3] for k in WIRES if k[1]=='SA'}
    assert len(a)==len(PIN51)==16
    assert [[n,a.get(x,x),a.get(y,y)]for n,g,x,y,*_ in WIRES if g!='SA']==[[n,x,y]for n,g,x,y,*_ in load_wires()]
    count=Counter(s for r in WIRES for s in r[2:4]if s.startswith('X51.'))
    assert len(count)==32 and set(count.values())=={1}
    assert len(set(r[0]for r in WIRES))==len(WIRES)
    for r in WIRES:
        if r[1] in ('EQ','TC','AX','CN','SA')or r[4]in BASE:continue
        for s in r[2:4]:assert s in PORT,(s,r)
        GRID.path(*r[2:4])
# Coordinates at the support, not a supplier-specific connector tail. Low
# voltage field ports can be shifted within their stated service allowance.
USERLINK={'CAM-USB':('V1',(390.,450.,-280.)), 'LDR-24':('V2',(250.,410.,-280.))}
FANOUT=('D1','D2','EM','SL7','SL8')
FIELD_PE={pin(r[3]):r[0] for r in WIRES if r[1]=='EQ'and pin(r[3])in {*VALVES,*PRESS}}
def harnesses():
    lengths={}
    usage={}
    for c,b in BASE.items():
        nm,src,dst,k,s,d,old,prep,total,kind,remark=b
        if c.startswith(('AH','AT')):continue
        d,prep=float(d),int(prep)
        paths=[];note='沿用原路径';tail=0.
        if c.endswith('-R')and c.startswith('C0'):
            paths=[GRID.path(src,dst)]
            d=0.;note='含盒内段。端子另一侧单独隔离，不跨接'
        if c.startswith('48-')or c in FANOUT or c in ('C01-A','C02-A'):
            kindkey='BUS48'if c.startswith('48-')else c if c in ('D1','D2')else'P0'
            tail=extension(kindkey)
            note='按较长一芯备料'if c.startswith('48-')else'按最远端子备料'
            if c=='SL7':src='X41 / X51'
            if kindkey=='P0'and c.startswith('C'):note='含盒内段至三通，不重复下料'
            for w in WIRES:
                if w[4]!=c:continue
                a,b=w[2:4];p=a if a in PORT else b
                paths.append(GRID.path(p,kindkey))
                usage[w[0]]=paths[-1]
        if c in USERLINK:
            tag,end=USERLINK[c];x,y,z,used=TAIL[tag]
            tail=used+rectlen((x,y,z),end);note=tag+' 穿台 → 机侧预留点'
        if paths:
            tail+=max(u[0]for u in paths)
        if c.startswith('C0')and c.endswith('-R'):usage[next(w[0]for w in WIRES if w[4]==c)]=paths[0]
        if kind=='毛坯'and tail>0:
            prep+=ceil5(tail*.08)
            total=ceil5(d+tail+prep)
        assert float(total)+.06>=d+tail+prep,(c,total,d,tail,prep)
        lengths[c]=[c,src,dst,k,s,round(d,2),round(tail,2),prep,int(total),kind,note,remark]
    lengths['ET2']=['ET2','MT2.3','MT2.4',1,'T2 M8 插头内接桥',0,0,'—','配作','插头内','单独带尾套密封','不可与 T1 对调']
    from .cabinet_air import cables
    field=cables()
    for key in [*VALVES,*PRESS]:
        tag='HA-'+key;cap=0.5 if key in VALVES else 0.75
        comment='上跨到左排，靠 CA3 固定护套' if key in VALVES else '插头前留检修环'
        tail=field[tag].L
        d=0.
        for w in WIRES:
            if w[4]==tag:
                usage[w[0]]=GRID.path(w[2],tag)
                d=max(d,tail+usage[w[0]][0])
        prep=ceil5(260+.08*d)
        lengths[tag]=[tag,'X51 / PE',key,3,f'3G{cap} mm²',0,round(d,2),prep,ceil5(d+prep),'毛坯',comment,
                      '两芯经 X51。黄绿芯 '+FIELD_PE[key]+' 直达现场保护端，先核长度和截面']
    return lengths,usage

def drops(lengths):
    rows=[]
    for i,v in sorted(POWER.items()):
        d=lengths['48-'+str(i)][8]*.001
        amp=float(v[3]);dv=amp*2*d*.024*(1+.00393*45)
        rows.append([i,v[1],round(d,3),amp,v[4],round(dv,4),round(dv*amp,4),round(100*dv/48,3),v[5]])
        assert FUSES['FM'+str(i)]==float(v[4])
    return rows
def validate_ends(rows):
    sockets=Counter(e for r in rows for e in r[2:4])
    assert max(sockets.values())==1,sockets.most_common(5)
    for k in sorted(set(sockets)&set(PORT)):
        if k.startswith(('VM','B'))and'.'in k:assert DIN[pin(k)][1].startswith('PT')
    assert set(FAN).issuperset(e for e in sockets if re.fullmatch(r'X[1234]\d\.\d+',e))
    assert all(n in sockets for n in PIN51)
def connections():
    rows=[]
    for end,x in PIN51.items():
        wc=next(r for r in WIRES if x+'I'in r[2:4])
        wf=next(r for r in WIRES if x+'F'in r[2:4])
        rows.append([x,fmt(DIN[x][2]),wc[0],next(p for p in wc[2:4]if p!=x+'I'),wf[0],wf[4],wf[5],end,FIELD_PE[pin(end)]])
    return rows
def inventory():
    # One row per screw or spring. Separate ferrule/tail specs at issue.
    sockets={e:(r[0],r[1],r[4],r[5],r[k+2])for r in WIRES for k,e in enumerate(r[2:4][::-1])}
    rows=[]
    for n,(p,(j,q),extra)in PORT.items():
        if n in ('P0','D1','D2','BUS48')or n.startswith('HA-'):continue
        w,g,c,s,b=sockets.get(n,('空','—','—','—','—'))
        rows.append([n,w,b,c,s,*[fmt(v)for v in p],j,extra])
    return sorted(rows,key=lambda x:(x[8],float(x[5]),x[0]))
def electrical(*,jacket=None):
    verify();validate_ends(WIRES)
    lengths,usage=harnesses()
    rows=[];report=[];maxes=defaultdict(dict)
    for n,g,a,b,c,s,rem in WIRES:
        # Conservative duct screen: for every cable charge the entire
        # unsplit jacket once in each lane traversed by any of its cores.
        if g=='EQ':
            t='HA-'+pin(b)if pin(b)in FIELD_PE else '实配'
            rows.append([n,g,a,b,t,s,'现场','保护接线',rem]);continue
        if c in lengths:
            tag=c;L=lengths[c][8]
            dist,op,sections=usage.get(n,(0.,'独立',[]))
            if g=='SA':op+=' → CP02'
            od={'EM':5.6,'SL7':3.7,'SL8':3.7,'D1':3.7,'D2':3.7}.get(c,
                2.65 if c.startswith('48-')else (5.1 if c.startswith('HA-V')else 7.) if c.startswith('HA-')else 1.5 if c.endswith('-R')else 3.2)
        else:
            tag=n;dist,op,sections=GRID.path(a,b)
            prep=ceil5(65+dist*.1)
            L=ceil5(dist+prep)
            lengths[tag]=[n,a,b,1,s,0,round(dist,2),prep,L,'毛坯',op,rem]
            od={'0.34':2.1,'0.5':2.3,'1.0':2.8,'1.5':3.3,'2.5':4.0,'18':2.7}[s.split()[0]]
        rows.append([n,g,a,b,tag,s,L,op,rem])
        if jacket:od=jacket.get(c,od)
        if dist:
            report.append([n,tag,fmt(dist),op])
            for k in op.split():
                if k in LANES:
                    maxes[k][tag if not c.startswith('48-')else n]=od
    ducts=[]
    for k,(_,u,v,L,desc)in DUCTS.items():
        d=maxes[k];A=sum(math.pi*r*r/4 for r in d.values());alloc=(duct_width(k)-7)*51
        ducts.append([k,desc,L,duct_width(k),len(d),fmt(A),alloc,round(A*100/alloc,1),' '.join(sorted(d))])
    return rows,lengths,report,ducts
def save_electrical():
    rows,lengths,report,ducts=electrical()
    write('WireList.csv','线号 组 A端 B端 下料号 线芯 毛坯或成品_mm 通道 说明',rows)
    write('X51.csv','端子 中心U_mm 柜侧线号 另一端 气侧线号 护套号 芯号 另一端口 黄绿芯PE',connections())
    write('Terminals.csv','端点 线号 另一端 位置或束号 规格 U_mm V_mm N_mm 方向 附加长度_mm',inventory())
    write('Runs.csv','线号 下料号 柜内规划_mm 途经',report)
    write('Duct-Fill.csv','线槽 用途 总长_mm 外宽_mm 折算根数 面积_mm2 预估可用_mm2 占用百分比 计入项',ducts)
    write('BranchPower.csv','轴 电机 毛坯单程_m 预算_A 候选熔体_A 往返压降_V 线损_W 占母线百分比 原基线压降_V',drops(lengths))
    return lengths
