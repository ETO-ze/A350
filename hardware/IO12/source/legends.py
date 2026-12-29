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
    def switch(j,x,y):
        # The two open sides coincide with the leads. Square pad at the upper left.
        for e in (-1,1):
            seg((x+e*2.90,y-2.48),(x+e*3.34,y-2.48),(x+e*3.34,y+2.48),(x+e*2.90,y+2.48))
        dot(x-4.19,y-3.81)
    def opto(j,x,y):
        for e in (-1,1):
            seg((x+e*2.24,y-2.49),(x+e*2.64,y-2.49),(x+e*2.64,y+2.49),(x+e*2.24,y+2.49))
        seg((x-.92,y+2.54),(x-.42,y+2.54),(x,y+2.15),(x+.42,y+2.54),(x+.92,y+2.54))
        dot(x-2.98,y+3.81)
        ref(f'U{j}',x-4.14,y,1.24,90)
        text('817C',x+4.22,y,1.08,90)
    top=['LOCK','UNLK','ID-A','ID-B','CLOSE','VAC','OPEN','PROOF']
    for i,x in enumerate(SENSE):
        j=i+1;k=4*i+1
        ref(f'J{j}',x-3.10,1.72,1.37);text(top[i],x+1.33,1.72,1.29)
        box(x,6.25,9.94,5.8);tick(x-2.5,4.49)
        text('+',x-2.50,7.84);text('I',x,7.84);text('-',x+2.50,7.84)
        ref(f'R{k}',x+2.69,10.8)
        ref(f'D{j}',x-3.25,13.30);pole(x+2.48,13.30)
        ref(f'D{j+8}',x-3.25,15.56,1.05);pole(x-1.56,15.56)
        for h in range(3):ref(f'R{k+1+h}',x+2.9,18.20+h*2.75)
        switch(j,x,32.)
        ref(f'S{j}',x-3.,38.62,1.42);text(top[i],x+1.36,38.62,1.27)
        if i<7:seg((x+5.3,10.42),(x+5.3,24.7),w=.15)
    seg((7.54,40.27),(91.46,40.27),w=.22)
    text('A350',4.04,17.28,2.33,90,w=.29)
    text('IO12',95.,17.28,2.33,90,w=.29)
    text('IN   /   01-08',4.04,32.,1.38,90,w=.18)
    text('LOOP   /   01',95.,32.,1.38,90,w=.18)
    for i,x in enumerate(COLS):
        k=33+i*7;j=i+1
        switch(j+8,x,47.)
        ref(f'S{j+8}',x+6.52,45.81,1.43)
        text(['UNLK','OPEN','VAC','LAMP'][i],x+6.52,48.19,1.13)
        for h in range(3):ref(f'R{k+h}',x-3.72,54.7+h*2.65)
        ref(f'R{k+3}',x+1.86,65.8)
        ref(f'R{k+4}',x-6.02,65.8,1.06,90)
        opto(j,x,74.3)
        ref(f'D{17+i}',x-4.2,81.35,1.06);pole(x+2.14,81.85,1.38)
        ref(f'D{21+i}',x+4.35,84.7);pole(x-2.00,84.70)
        ref(f'R{k+5}',x-6.22,85.50,1.09,90);ref(f'R{k+6}',x+4.82,88.65)
        ref(f'J{12+i}',x-5.15,94.5,1.27)
        box(x,94.70,6.25,4.63);seg((x-1.36,92.385),(x-1,92.87),(x-.64,92.385),w=.20)
        text('+',x-1,95.88);text('R',x+1,95.88)
        text(f'Q{j}',x+5.11,94.5,1.44)
        if i<3:seg((x+11.,53.75),(x+11.,96.86),w=.16)
    for j in (10,11):
        x,y,w,h,_=bodies[f'J{j}']
        box(x,y,w+.17,h+.15)
        ref(f'J{j}',x,y-5.56,1.32)
        text('+' if j==10 else '4',(1.78 if j==10 else 97.22),49.,1.23)
        text('1' if j==10 else '3',(1.78 if j==10 else 97.22),47.,1.23)
        text('2' if j==10 else '+',(1.78 if j==10 else 97.22),45.,1.23)
    box(5.4,68.,5.95,17.60)
    for y,s in zip([74.25,71.75,69.25,66.75,64.25,61.75],'120340'):text(s,6.98,y,1.08)
    ref('J9',5.4,57.44,1.42)
    text('S2  DI',5.40,78.74,1.42)
    text('25/26',5.40,81.34,1.33)
    box(93.5,57.50,7.36,7.40)
    ref('J16',93.5,52.39,1.24)
    text('+',91.1,59.25,1.42);text('-',91.1,55.75,1.42)
    text('24V',87.84,57.52,1.38,90)
    for k,y in [('D25',65.60),('C1',70.45),('R61',73.45),('D26',76.25),('D27',78.9)]:
        ref(k,89.33,y,1.08)
    pole(93.5,69.13,2.20,90);pole(95.63,76.25);pole(91.45,78.9)
    text('TEST',93.5,82.,1.32)
    text('DC',93.5,84.65,1.32)
    # Rear in reading order, mirrored by the board tool. Avoid all plated holes.
    def back(t,x,y,h=1.44):text(t,W-x,y,h,0,4,.18 if h<2 else .31)
    def panel(x1,y1,x2,y2,l=4):
        seg((W-x1,y1+2),(W-x1-2,y1),(W-x2,y1),(W-x2,y2-2),(W-x2+2,y2),
            (W-x1,y2),(W-x1,y1+2),l=l,w=.23)
    panel(6.84,9.22,92.16,24.63)
    back('A350   /   IO12',33.,15.33,3.46)
    back('BENCH ONLY',74.3,15.43,2.27)
    back('XH3   /   1 +24     2 INPUT     3 RETURN     /     S1 - S8',49.50,21.09,1.51)
    back('POWER OFF TO CHANGE CABLES',49.5,39.41,1.67)
    back('PH3    /    J10   1 +   2 Q1   3 Q2        J11   1 +   2 Q3   3 Q4',49.5,46.92,1.47)
    panel(9.9,54.31,89.10,66.9)
    back('J9    /    XH6      S2  DI  ONLY',49.5,58.12,2.11)
    back('1  2  3    TO    J25     /     4  5  6    TO    J26',49.5,63.50,1.55)
    back('NO  MOTORS     /     NO  VALVES     /     NO  AIR',49.5,74.23,1.55)
    panel(6.84,81.55,92.16,90.52)
    back('PH2    /    J12 - J15    +24   RET      /      13 mA  TYP.',49.50,86.07,1.48)
    if set(assigned)!=set(parts):raise ValueError(set(parts)-set(assigned))
    dump(WORK/'silk.json',assigned)
