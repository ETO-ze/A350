"""Probe fields on both faces. Text authored in the mounting view except when rear() is used."""
from board import *
def apply(add,ids,attrs):
    refs={r:k for k,r in ids.items()}
    assigned={}
    def text(s,x,y,h=1.28,w=.17,a=0,l=3):
        add('STRING',dict(partitionId='',groupId=0,layerId=l,x=mil(x),y=mil(H-y),
            text=s,fontFamily='default',fontSize=mil(h),strokeWidth=mil(w),bold=0,italic=0,
            origin='CENTER_MIDDLE',angle=a,reverse=False,expansion=0,mirror=False,locked=False,zIndex=-1))
    def seg(*pts,l=3,w=.18):
        p=[v for x,y in pts for v in (mil(x),mil(H-y))]
        p.insert(2,'L')
        add('POLY',dict(partitionId='',groupId=0,layerId=l,width=mil(w),netName='',
            path=p,polyType='NORMAL',locked=False,zIndex=-1))
    def dot(x,y):seg((x-.125,y),(x+.125,y),w=.52)
    def ref(r,x,y,h=1.22,a=0):
        assert r not in assigned
        assigned[r]=[x,y,h,a]
        dx,dy=rot(-.58*h,.535*h,a)
        attrs[refs[r]]['Designator'].update(valueVisible=True,layerId=3,x=mil(x+dx),
            y=mil(H-y-dy),fontSize=mil(h),strokeWidth=mil(.17),angle=a,mirror=False)
    def rear(s,x,y,h=1.28,w=.17):text(s,W-x,y,h,w,l=4)
    def field_mark(x,y,f,l=3):
        if f in '+-':
            seg((x-1.13,y),(x+1.13,y),l=l,w=.38)
            if f=='+':seg((x,y-1.13),(x,y+1.13),l=l,w=.38)
        else:text(f,x,y,2.20,.29,l=l)
    def corner(s,y):
        seg((1.05,y-3.85),(4.18,y-3.85),(5.07,y-2.96),(5.07,y+3.85),
            (1.94,y+3.85),(1.05,y+2.96),(1.05,y-3.85),w=.22)
        text(s,3.06,y,2.47,.34)
    # Top rail and maker's chevron.
    seg((9,5.13),(10.86,1.55),(11.76,1.55),(13.62,5.13),(12.49,5.13),
        (11.31,2.79),(10.13,5.13),(9,5.13),w=.26)
    text('A350',18.68,3.39,2.42,.31)
    seg((24.35,1.55),(24.35,5.25),w=.26)
    text('MT4  /  01',31.29,3.5,1.66,.22)
    seg((39.6,1.32),(61.43,1.32),(62.87,2.76),(62.87,5.65),(41.04,5.65),(39.6,4.21),(39.6,1.32),w=.26)
    text('NO POWER',51.22,3.52,2.15,.30)
    seg((7.93,6.92),(64.06,6.92))
    for i,y in enumerate((15.,33.)):
        corner('AB'[i],y)
        ref(f'X{i+1}',30.45,y,1.26,90)
        seg((28.65,y-6.55),(28.65,y+6.55),w=.18)
        for x,f,k in zip((35,45,55,65),'+-HL',('VBAT','RET','CAN H','CAN L')):
            for l in (3,4):field_mark(x,y-4.93,f,l)
            text(k,x,y+4.72,1.32,.175)
            text(k,x,y+4.72,1.32,.175,l=4)
            for l in (3,4):
                for a in (-1,1):
                    seg((x+3.18*a,y-.61),(x+3.18*a,y+.61),l=l,w=.19)
        seg((50,y-6.25),(50,y+6.02),w=.155)
        text('BANK '+'AB'[i],40.0,y,1.50,.21,l=4,a=90)
    # J1 keyed profile and identifying features. Pin 1 (positive) is square.
    ref('J1',8.20,15.,1.24,90)
    seg((9.34,12.02),(25.46,12.02),(25.46,17.98),(16.38,17.98),(15.65,17.25),
        (14.92,17.98),(9.34,17.98),(9.34,12.02),w=.20)
    dot(11.09,11.26)
    field_mark(13.15,9.69,'+')
    field_mark(18.15,9.69,'-')
    text('L',26.97,13.78,1.51,.21)
    text('H',26.97,16.22,1.51,.21)
    text('M1  M3  M4  M5  M6',17.4,19.81,1.27,.18)
    # The J2 chamfer is always on the left. J3 no. 1 has its own dot.
    ref('J2',7.22,27.96)
    text('M2V',12.37,27.96,1.52,.20)
    seg((7.22,29.78),(16.53,29.78),(16.53,36.22),(7.22,36.22),(5.58,34.58),(5.58,31.42),(7.22,29.78),w=.20)
    text('-',8.5,37.9,1.71,.28)
    text('+',13.5,37.9,1.71,.28)
    dot(15.67,37.03)
    ref('J3',20.93,27.96)
    text('M2D',25.41,27.96,1.52,.20)
    seg((20.56,35.48),(20.56,30.15),(22.79,30.15),(23.24,29.70),(24.76,29.70),
        (25.21,30.15),(27.44,30.15),(27.44,35.48),w=.195)
    dot(22.17,35.82)
    text('H    L',24,37.94,1.42,.19)
    for l in (3,4):
        seg((1.2,23.95),(27.63,23.95),(28.48,23.10),(43.52,23.10),(44.37,23.95),(70.8,23.95),w=.24,l=l)
        seg((8.,41.05),(64.,41.05),l=l,w=.18)
    text('UNPLUG BOTH ENDS    /    METER ONLY',36.,44.62,1.57,.214)
    # Rear legend follows the actual drill positions as viewed through the board.
    rear('A350    MT4      /      SOLDER SIDE',36.,3.52,2.04,.275)
    seg((8.,6.92),(64.,6.92),l=4)
    for x in (13.15,18.15,8.5,13.5):
        y=15. if x in (13.15,18.15) else 33.
        field_mark(x,y-4.35,'+' if x in (13.15,13.5) else '-',4)
    for f,y in [('L',14.),('H',16.)]:text(f,24.14,y,1.31,.18,l=4)
    rear('J1   /   2+2',W-15.65,19.8,1.50,.20)
    rear('J2  /  M2V',W-11.,37.8,1.50,.20)
    rear('J3',W-23.5,29.0,1.56,.21)
    rear('M2D',W-23.5,32.32,1.38,.19)
    rear('TOP',W-23.5,35.64,1.38,.19)
    rear('ISOLATED   /   NO POWER   /   REMOVE AFTER TEST',36.,44.62,1.39,.184)
    assert set(assigned)==set(parts)
    dump(WORK/'silk.json',assigned)
