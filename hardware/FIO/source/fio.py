"""A350 FIO1 · source of the netlist, pad stacks, clearances and board coordinates.
Units are mm. NW corner (0,0); +Y runs towards the valve connectors. No hidden pad swaps.
"""
import math, os, csv, json, sys, subprocess
from pathlib import Path
from collections import Counter
PARENT=Path(__file__).resolve().parents[1]
WORK=Path(os.getenv("EV_A350",str(PARENT.parents[1]/"build"/"fio"))).resolve()
WORK.mkdir(parents=True,exist_ok=True)
PRJ="A350-FIO1"
W=H=99.
V,G,F,Z="VEX","GND","P24","0VF"
L1,L2="VL12","VL34"
MOUNTS=[(x,y) for x in (3.6,95.4) for y in (3.6,95.4)]
SENSE=[round(12.4+i*10.6,3) for i in range(8)]
DRIVE=[round(13+i*18.4,3) for i in range(4)]
def mil(mm):return round(mm/.0254,5)
def dump(file,obj):Path(file).write_text(json.dumps(obj,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
def read(file):return json.loads(Path(file).read_text(encoding="utf8"))
def ctext(file,header,rows):
    file.parent.mkdir(parents=True,exist_ok=True)
    with file.open('w',newline='',encoding='utf-8-sig') as stream:
        w=csv.writer(stream,lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
def rot(x,y,a):
    c,s=round(math.cos(math.radians(a))),round(math.sin(math.radians(a)))
    return round(c*x+s*y,6),round(-s*x+c*y,6)
# MPN · supplier reference (blank if sourced by MPN) · manufacturer · description · RMB engineering allowance
stock={
 '1k':('0805W8F1001T5E','C17513','UNI-ROYAL','1 kΩ 1% 1/8 W',.03),
 '1k5':('1206W4F1501T5E','C26030','UNI-ROYAL','1.50 kΩ 1% 1/4 W',.06),
 '4k7':('0805W8F4701T5E','C17673','UNI-ROYAL','4.70 kΩ 1% 1/8 W',.03),
 '6k8':('0805W8F6801T5E','C17772','UNI-ROYAL','6.80 kΩ 1% 1/8 W',.03),
 '10k':('0805W8F1002T5E','C17414','UNI-ROYAL','10 kΩ 1% 1/8 W',.03),
 '18k':('0805W8F1802T5E','C17506','UNI-ROYAL','18 kΩ 1% 1/8 W',.03),
 '100R':('0805W8F1000T5E','C17408','UNI-ROYAL','100 Ω 1% 1/8 W',.03),
 '100n':('CC0805KRX7R9BB104','C49678','YAGEO','100 nF 50 V X7R',.10),
 '4u7':('0805B475K160NT','C880382','FH','4.7 µF 16 V X7R',.35),
 '47u':('EEUFR1H470','','Panasonic','47 µF 50 V Φ6.3 P2.5',3.5),
 'EL816C':('EL816C-F','C181881','Everlight','DIP-4 光耦，1 A / 2 K / 3 E / 4 C',1.2),
 '74HCS165':('SN74HCS165DR','C2864745','Texas Instruments','SOIC-16 施密特并入串出',5.5),
 'Q60':('FQP30N06L','C243087','onsemi','60 V NMOS，1 G / 2 D / 3 S，背板 D',6.5),
 '4148WS':('1N4148WS-7-F','C60580','Diodes Inc.','快速反并联二极管，1 K / 2 A',.18),
 'Z10':('BZT52C10','C571378','High Diode','10 V 栅极钳位，1 K / 2 A',.2),
 'SS36':('SS36(SMA)','C7428237','NH','60 V 续流，1 K / 2 A',.50),
 'SS56':('SS56-SMC','C2848695','GOODWORK','60 V 电源防反，1 K / 2 A',.8),
 'TVS28':('SMBJ28A','C284012','DOWO','28 V 单向 TVS，1 K / 2 A',.85),
 'Green':('KT-0805G','C2297','KENTO','绿色，1 A / 2 K',.12),
 'Amber':('KT-0805Y','C2296','KENTO','黄色，1 A / 2 K',.12),
 'PNP':('B3B-XH-A(LF)(SN)','C144394','JST','XH 2.50 mm 3P 立式',1.6),
 'Load':('B2B-PH-K-S(LF)(SN)','C131337','JST','PH 2.00 mm 2P 立式',1.2),
 'Pilot':('B3B-PH-K-S(LF)(SN)','C131339','JST','PH 2.00 mm 3P 立式',1.4),
 'Serial':('B6B-PH-K-S(LF)(SN)','C131342','JST','PH 2.00 mm 6P 立式',1.8),
 'DC':('KF350-3.5-2P','C474892','Cixi Kefa Elec','3.5 mm 螺钉端子，导线从下边缘进入',1.4)}
datasheets={
 'EL816C':'https://www.lcsc.com/product-detail/C181881.html',
 '74HCS165':'https://www.ti.com/lit/ds/symlink/sn74hcs165.pdf',
 'Q60':'https://www.onsemi.com/download/data-sheet/pdf/fqp30n06l-d.pdf',
 'PNP':'https://www.jst-mfg.com/product/pdf/eng/eXH.pdf',
 '47u':'https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/models/EEUFR1H470',
 **{k:'https://www.jst-mfg.com/product/pdf/eng/ePH.pdf' for k in ('Load','Pilot','Serial')}}
def ref_url(key):return datasheets.get(key,'https://www.lcsc.com/product-detail/'+stock[key][1]+'.html')
def chip(name,pitch,pw,ph,w,h,z):
    return name,[(1,-pitch/2,0,pw,ph),(2,pitch/2,0,pw,ph)],w,h,z,0.,0.
R8=chip('R0805',1.95,1.1,1.4,2.,1.25,.65)
R12=chip('R1206',2.95,1.32,1.8,3.2,1.6,.65)
C8=chip('C0805',2.,1.1,1.48,2.,1.25,1.4)
LED=chip('LED0805',2.,1.1,1.4,2.,1.25,1.15)
DIO=chip('SOD323',2.35,.92,1.08,1.95,1.4,1.15)
Z10=chip('SOD123',3.35,1.3,1.38,2.85,1.82,1.35)
SMA=chip('SMA',4.25,1.9,2.04,4.6,2.9,2.65)
SMB=chip('SMB',4.4,2.1,2.62,4.7,3.96,2.7)
SMC=chip('SMC',6.8,2.4,3.45,7.,6.,2.7)
EL=('DIP4_P7.62',[(1,-3.81,-1.27,1.8,1.8,.95),(2,-3.81,1.27,1.8,1.8,.95),
    (3,3.81,1.27,1.8,1.8,.95),(4,3.81,-1.27,1.8,1.8,.95)],6.55,4.7,4.85,0.,0.)
SO=('SOIC16_D',[(1+i,-2.7,1.27*(i-3.5),1.6,.66) for i in range(8)]+
    [(9+i,2.7,1.27*(3.5-i),1.6,.66) for i in range(8)],3.99,10.,1.75,0.,0.)
TO=('TO220_GDS',[(i+1,(i-1)*2.54,0,2.15,2.15,1.30) for i in range(3)],10.5,4.9,22.2,0.,-1.28)
CAP=('RADIAL63',[(1,-1.25,0,1.8,1.8,.9),(2,1.25,0,1.8,1.8,.9)],6.6,6.6,12.8,0.,0.)
def connector(value):
    n,p,d,od,w,h,z,dy={'PNP':(3,2.5,.95,1.75,9.9,5.75,7.,.40),
        'Serial':(6,2,.8,1.40,13.9,4.5,6.,.55),'Load':(2,2,.8,1.4,5.9,4.5,6.,.55),
        'Pilot':(3,2,.8,1.4,7.9,4.5,6.,.55),'DC':(2,3.5,1.1,2.1,7.2,7.2,9.,0)}[value]
    return 'J_'+value,[(i+1,(i-(n-1)/2)*p,0,od,od,d)for i in range(n)],w,h,z,0.,dy
parts={};pads={};place={};sizes={};bodies={};notes={};groups={};choices={}
def put(r,val,nets,foot,x,y,angle=0,*,symbol=None,names='',L=None,R=None,pol='',note=''):
    assert r not in parts and val in stock,r
    if isinstance(nets,str):nets=nets.split()
    name,lands,dx,dy,dz,sx,sy=foot
    assert len(nets)==len(lands),(r,nets)
    if symbol is None:
        if not names:names=nets
        if isinstance(names,str):names=names.split()
        assert len(names)==len(nets),(names,nets)
        if L is None:L=list(range(1,len(nets)+1)) if r[0]=='J' else list(range(1,len(nets)//2+1))
        if R is None:R=[i for i in range(1,len(nets)+1) if i not in L]
        assert sorted(L+R)==list(range(1,len(nets)+1))
        pp=[str(q)+':'+names[q-1]+':P:'+s for s,seq in [('L',L),('R',R)] for q in reversed(seq)]
        symbol={'name':val+'_'+r,'designator':r[0],'groups':[{'pins':pp}],'pitch':200,'halfW':410 if val=='74HCS165' else 330}
    fp={'name':name,'designator':r[0],'pads':[[i,mil(u),mil(-v),mil(w),mil(h),*[mil(t) for t in hole]]for i,u,v,w,h,*hole in lands],
        'outline':[mil(sx-dx/2),mil(-sy-dy/2),mil(sx+dx/2),mil(-sy+dy/2)]}
    parts[r]={'id':r,'name':val,'value':val,'symbol':symbol,'footprint':fp,
              'pins':{str(i+1):n for i,n in enumerate(nets)},'pinoutSource':ref_url(val)}
    if pol:parts[r]['polarity']={str(i+1):c for i,c in enumerate(pol)}
    if val in ('TVS28','Z10','4148WS'):parts[r]['role']='shunt'
    place[r]=x,y,angle
    if angle%180:dx,dy=dy,dx
    sizes[r]=dx,dy
    u,v=rot(sx,sy,angle)
    bodies[r]=(round(x+u,6),round(y+v,6),dx,dy,dz)
    notes[r]=note
    groups[r]=region
    choices[r]=val
    for i,u,v,w,h,*hole in lands:
        a,b=rot(u,v,angle)
        if angle%180:w,h=h,w
        pads[r+'.'+str(i)]=(round(x+a,6),round(y+b,6),w,h,hole[0] if hole else 0,nets[i-1])
def res(i,key,a,b,x,y,ang=0):put('R'+str(i),key,[a,b],R12 if key=='1k5' else R8,x,y,ang,symbol='RES')
def diode(i,key,k,a,x,y,ang=0):
    put('D'+str(i),key,[k,a],{'4148WS':DIO,'Z10':Z10,'SS36':SMA,'SS56':SMC,'TVS28':SMB}[key],x,y,ang,symbol='DIODE',pol='-+')
def led(i,key,a,k,x,y,ang=0):put('D'+str(i),key,[a,k],LED,x,y,ang,symbol='LED',pol='+-')
def cap(i,key,a,b,x,y,ang=0):
    put('C'+str(i),key,[a,b],CAP if key=='47u'else C8,x,y,ang,symbol='CAP',pol='+-' if key=='47u'else '')
def con(i,key,net,x,y,ang=0,note=''):
    put('J'+str(i),key,net,connector(key),x,y,ang,note=note)
