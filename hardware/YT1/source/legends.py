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
    # Pin 1 triangles, screw-safe side labels, board identity on the gap between rows.
    ref('J1',28.2,9.8,1.14)
    ref('J2',5.,20.4,1.14)
    ref('J3',29.2,20.4,1.14)
    for x,y,s in [(24.,9.90,1),(9.20,20.02,-1),(19.8,20.02,-1)]:
        tick(x,y,-s)
    text('ET',5.8,9.8)
    text('A350',10.7,14.9,1.94,w=.26)
    text('YT1',24.,14.9,1.94,w=.26)
    seg((16.3,16.),(18.5,13.8),w=.22)
    for x in [4.2,29.8]:
        seg((x-1.,14.86),(x+1.,14.86),w=.25)
    text('C',5.,18.35,1.2)
    text('O',29.2,18.35,1.2)
    # Back: the board is flipped about local Y. A letter sits over each actual pin.
    def back(s,x,y,h=1.05):
        text(s,x,y,h,0,4,.15 if h<1.4 else .18)
    for j in parts:
        for n in parts[j]['pins']:
            x,y=pads[j+'.'+n][:2]
            back(n,x,y+1.95*(1 if j=='J1' else -1))
    back('01     ET    /    M8',17.,3.3,1.44)
    back('ID  1-2      5+  8-',17.,13.45,1.29)
    back('6  CLOSE      7  OPEN',17.,16.25,1.28)
    back('CLOSE',11.2,26.8,1.36)
    back('OPEN',22.8,26.8,1.36)
    seg((16.5,25.),(16.5,28.3),l=4)
    if set(assigned)!=set(parts):raise ValueError(assigned)
    dump(WORK/'silk.json',assigned)
