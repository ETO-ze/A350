"""Single-stroke top labels and rear service legend, in mm."""
from board import *
def apply(add,ids,attrs):
    byref={r:k for k,r in ids.items()}
    assigned={}
    def text(s,x,y,h=1.20,a=0,l=3,w=.155):
        add('STRING',dict(partitionId='',groupId=0,layerId=l,x=mil(x),y=mil(H-y),
            text=s,fontFamily='default',fontSize=mil(h),strokeWidth=mil(w),bold=0,italic=0,
            origin='CENTER_MIDDLE',angle=a,reverse=False,expansion=0,mirror=False,locked=False,zIndex=-1))
    def ref(r,x,y,h=1.12,a=0):
        if r in assigned:raise ValueError(r)
        assigned[r]=[x,y,h,a]
        dx,dy=rot(-(.645 if len(r)==2 else .94)*h/1.12,.60*h/1.12,a)
        attrs[byref[r]]['Designator'].update(valueVisible=True,layerId=3,x=mil(x+dx),
            y=mil(H-y-dy),fontSize=mil(h),strokeWidth=mil(.155),angle=a,mirror=False)
    def seg(*pts,l=3,w=.16):
        p=[v for x,y in pts for v in [mil(x),mil(H-y)]]
        p.insert(2,'L')
        add('POLY',dict(partitionId='',groupId=0,layerId=l,width=mil(w),netName='',
            path=p,polyType='NORMAL',locked=False,zIndex=-1))
    def tick(x,y,side=1,l=3):
        seg((x-.37,y-.42*side),(x,y),(x+.37,y-.42*side),(x-.37,y-.42*side),l=l,w=.18)
    def box(x,y,w,h,l=3,t=.165):
        a,b,c,d=x-w/2,y-h/2,x+w/2,y+h/2
        seg((a,b),(c,b),(c,d),(a,d),(a,b),l=l,w=t)
    def dot(x,y):seg((x-.135,y),(x+.135,y),w=.48)
    def pole(x,y,w=1.25,angle=0):
        u,v=rot(0,w/2,angle)
        seg((x-u,y-v),(x+u,y+v),w=.26)
    def dip(x,y,j):
        for e in (-1,1):
            seg((x+2.43*e,y-2.78),(x+2.65*e,y-2.78),(x+2.65*e,y+2.78),(x+2.43*e,y+2.78))
        seg((x-.92,y-2.54),(x-.42,y-2.54),(x,y-2.15),(x+.42,y-2.54),(x+.92,y-2.54))
        dot(x+2.98,y-4.11)
        ref(f'U{j}',x+3.96,y,1.19,90)
    top=['LOCK','UNLK','ID-A','ID-B','CLOSE','VAC','OPEN','PROOF']
    for i,x in enumerate(SENSE):
        j=i+1;k=5*i+1
        ref('J'+str(j),x-3.08,1.85,1.32)
        text(top[i],x+1.29,1.85,1.28)
        box(x,6.18,9.94,5.80);tick(x-2.5,4.48)
        text('+',x-2.50,7.86);text('S',x,7.86);text('-',x+2.50,7.86)
        ref(f'R{k}',x-2.53,10.02,1.05);ref(f'R{k+1}',x+2.53,10.02,1.05)
        ref(f'R{k+2}',x-3.22,15.10)
        ref(f'D{j}',x-3.22,17.79)
        pole(x+2.07,17.80,1.38)
        dip(x,24.4,j)
        ref(f'R{k+3}',x-3.32,31.16)
        ref(f'R{k+4}',x-2.15,35.85,1.07);ref(f'D{j+8}',x+2.13,35.85,1.07)
        pole(x+4.40,34.02,1.44)
    seg((4.55,37.43),(41.1,37.43),(42.6,38.93))
    seg((58.07,38.93),(59.57,37.43),(94.45,37.43))
    box(8.2,44.5,4.56,13.9);ref('J9',4.55,40.12,1.35);tick(8.7,38.45)
    text('S2  SPI',4.55,46.77,1.39,90)
    ref('U9',49.5,44.32,1.54,90);dot(45.35,39.10)
    seg((48.23,39.41),(48.93,39.41),(49.5,39.96),(50.07,39.41),(50.77,39.41))
    seg((48.23,49.5),(50.77,49.5))
    ref('C1',56.10,37.23);ref('C2',15.55,39.84,1.1,90)
    for i,y in enumerate((43.50,46.15,48.8)):ref('R'+str(i+41),13.62,y)
    ref('R44',45.13,51.42)
    for i,y in enumerate((42.1,46.15,48.8)):ref('R'+str(i+45),26.05,y)
    # Stepped chevron emblem and version line keep the wiring legend uncluttered.
    seg((31.1,46.15),(33.9,40.52),(35.5,40.52),(38.3,46.15),(36.78,46.15),(34.7,41.96),(32.62,46.15),(31.1,46.15),w=.28)
    seg((34.01,45.0),(35.39,45.0),(34.70,46.2),(34.01,45.0),w=.29)
    text('A350',34.7,49.04,2.52,w=.315)
    text('FIELD  I/O',72.13,41.50,2.98,w=.36)
    text('FIO1   /   P1     +24V DC',72.13,46.55,1.63,w=.205)
    seg((57.85,49.68),(91.2,49.68),(93.65,47.23),(93.65,40.16),w=.28)
    for i,x in enumerate((22.20,59.00)):
        box(x,55.05,7.91,4.55)
        ref(f'J{10+i}',x-1.62,51.56,1.2)
        text(f'S2 J{21+i}',x+2.5,51.56,1.17)
        tick(x-2,53.52)
        text('+  1  2' if not i else '+  3  4',x,58.61)
    for i,x in enumerate(DRIVE):
        j=i+1;k=48+6*i
        ref(f'R{k}',x-2.53,53.42,1.08);ref(f'R{k+1}',x+2.53,53.42,1.08)
        ref(f'R{k+2}',x-3.44,58.6)
        ref(f'D{17+i}',x-3.44,61.33)
        pole(x+2.07,61.33,1.36)
        dip(x,68.15,j+9)
        ref(f'R{k+3}',x-6.56,75.15)
        ref(f'R{k+4}',x+1.09,78.10)
        ref(f'D{21+i}',x-8.38,79.98,1.12,90)
        pole(x-6.55,76.38,1.56,90)
        box(x-1.25,84.72,10.6,5.31)
        seg((x-6.43,82.62),(x+3.9,82.62),w=.35)
        ref(f'Q{j}',x-1.25,83.82,1.27)
        ref(f'D{25+i}',x+3.85,89.99,1.08,90)
        pole(x-4.88,90.10,2.12)
        ref(f'D{29+i}',x+8.31,87.12,1.1,90)
        pole(x+6.27,84.91,1.52,90)
        ref(f'R{k+5}',x+8.31,91.68,1.1,90)
        box(x-1.25,95.35,6.10,4.50)
        tick(x-2.25,94.01)
        ref(f'J{12+i}',x+4.52,94.8,1.20)
        text(['UNLOCK','OPEN','VAC','LIGHT'][i],x+4.59,96.96,1.24)
    ref('J16',86.,89.77,1.22)
    box(86.,94.83,7.32,7.20)
    text('+',84.25,92.52,1.58,w=.20);text('-',87.75,92.52,1.58,w=.20)
    text('24V IN',79.68,94.64,1.43,90,w=.19)
    ref('D33',79.12,84.,1.23,90)
    pole(82.4,78.82,3.84,90)
    ref('D34',95.06,83.58,1.22,90)
    pole(91.32,80.17,2.96,90)
    ref('C3',85.76,74.27)
    text('+',89.77,72.20,1.53,w=.18)
    points=[(91.02+3.52*math.cos(i*math.pi/24),74.30+3.52*math.sin(i*math.pi/24))for i in range(49)]
    seg(*points)
    ref('C4',87.42,68.65);ref('R72',82.10,64.70);ref('D35',95.12,64.70)
    pole(93.32,64.7,1.6)
    text('PWR',89.02,61.68,1.40,w=.20)
    seg((79.2,60.13),(95.68,60.13))
    text('P24   /   0VF',86.55,55.76,1.62,w=.20)
    # Rear plate. Geometry is entered in front coordinates, text mirrored by EasyEDA.
    for i,x in enumerate(SENSE):
        text(f'I{i+1}',x,10.22,1.30,0,4)
        text('-  S  +',x,12.61,1.28,0,4)
        tick(x-2.50,7.55,-1,4)
    for i,x in enumerate(DRIVE):
        text('RET    +',x-1.25,91.40,1.26,0,4)
        tick(x-2.25,93.66,1,4)
    def back(t,x,y,h=1.28):text(t,99-x,y,h,0,4,.18 if h<2 else .29)
    back('A350    /    FIO1',47,17.3,3.13)
    seg((8.,24.4),(91.,24.4),l=4,w=.24)
    seg((8.,68.15),(91.,68.15),l=4,w=.24)
    for i,(a,b) in enumerate([('INPUTS','PNP   /   24 V'),('J9','S2   /   J9'),('J10','S2   /   J21'),
        ('J11','S2   /   J22'),('J16','FUSED   /   DC'),('OUTPUTS','0.2 A   /   CH')]):
        x=21+42*(i//3);y=37+5*(i%3)
        back(a,x-7,y,1.55);back(b,x+8,y,1.4)
    back('CONFIGURE ONLY WITH SUPPLIES OFF',48.6,51.70)
    back('COMMON  LOW-SIDE  OUTPUTS     /     NO  MOTOR  POWER',49.5,76.96,1.58)
    if set(assigned)!=set(parts):raise ValueError(set(parts)-set(assigned))
    dump(WORK/'silk.json',assigned)
