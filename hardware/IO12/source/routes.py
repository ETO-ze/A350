"""No vias. All layer changes use soldered connector, key or optocoupler pins."""
from board import *
from copper import *
for i,x in enumerate(SENSE):
    j=i+1;k=4*i+1
    p=f'J{j}.';s=f'S{j}.';r=lambda m:f'R{k+m}.';d=f'D{j}.';ld=f'D{8+j}.'
    rt(p+'1',*(r(a)+'1' for a in range(4)),w=.4)
    rt(r(0)+'2',d+'1',ld+'1',w=.32)
    rt(p+'3',d+'2',ld+'2',w=.32,end=True)
    rt(*(r(a)+'2' for a in (1,2,3)),s+'1',w=.4)
    rt(p+'2',(x,30.0),s+'3',w=.4,l=B)
for i,x in enumerate(COLS):
    j=i+1;k=33+7*i
    p=f'J{j+11}.';s=f'S{j+8}.';r=lambda m:f'R{k+m}.';d=f'D{16+j}.';ld=f'D{20+j}.';u=f'U{j}.'
    rt(s+'1',(x-2.54,41.2),l=B,w=.45)
    rt(s+'3',*(r(a)+'2'for a in range(3)),w=.40)
    rt(*(r(a)+'1' for a in range(3)),w=.4)
    for h in range(2):rt(r(3+h)+'1',(x-1.27-2.8*h,62.3),w=.42)
    rt(r(4)+'2',r(3)+'2',u+'4',w=.42)
    rt(p+'1',r(6)+'1',r(5)+'1',w=.42,end=True)
    rt(r(5)+'2',ld+'1',d+'1',w=.35)
    rt(d+'2',u+'1',w=.35,end=True)
    rt(p+'2',r(6)+'2',(x+3.55,86.575),(x+3.55,80.39),u+'2',w=.42)
    rt(ld+'2',(x+3.55,84.7),w=.35)
rt('J10.2',(7.5,47.),(15.2,54.7),'R33.1',w=.4,end=True)
rt('J10.3',(25.3,45.),(35.,54.7),'R40.1',w=.4)
rt('J11.2',(92.5,47.),(90.7,45.2),(56.3,45.2),(54.5,47.),(54.5,51.6),(57.6,54.7),'R47.1',w=.4)
rt('J11.3',(92.5,49.),(90.7,47.2),(78.3,47.2),(76.5,49.),(76.5,51.6),(79.6,54.7),'R54.1',w=.4)
rt('U1.3',(17.77,71.15),(15.92,73.),(6.25,73.),'J9.1',l=B,w=.35)
rt('U2.3',(39.77,69.4),(38.77,68.4),(11.,68.4),(7.65,71.75),'J9.2',l=B,w=.35)
rt('U3.3',(61.77,68.32),(60.2,66.75),'J9.4',l=B,w=.35)
rt('U4.3',(83.77,67.62),(80.4,64.25),'J9.5',l=B,w=.35)
rt('J9.3',(3.8,69.25),(2.25,67.7),(2.25,61.75),w=.5,l=B)
rt('J9.6',(2.25,61.75),(2.25,43.45),(4.5,41.2),(88.,41.2),(90.,43.2),(90.,52.25),'J16.2',w=.5,l=B)
rt('J11.1',(95.,45.),(96.75,46.75),(96.75,55.5),(94.75,57.5),(13.5,57.5),'J10.1',w=.5,l=B)
rt('J10.1',(5.,55.6),(11.7,62.3),(88.075,62.3),'D25.1',w=.6)
rt('J16.1','D25.2',w=.65)
rt('D25.1','C1.1','R61.1',w=.5,end=True)
rt('R61.2','D26.1','D27.1',w=.35)
rt('J16.2',(94.8,55.75),(96.5,57.45),(96.5,77.25),'D27.2',w=.45)
rt('C1.2',(96.5,70.45),w=.4)
rt('D26.2',(96.5,76.25),w=.4)
def split_tees():
    # JLCEDA splits a span at every T on synchronization. Author those vertices once.
    ends={(n,l,p)for n,l,_,points in tracks for p in (points[0],points[-1])}
    for n,l,w,points in tracks:
        out=[points[0]]
        for a,b in zip(points,points[1:]):
            def interior(c):
                return (c!=a and c!=b and abs(math.dist(c,a)+math.dist(c,b)-math.dist(a,b))<1e-7)
            out.extend(sorted((p for name,layer,p in ends if n==name and layer==l and interior(p)),key=lambda p:math.dist(p,a)))
            out.append(b)
        points[:]=out
split_tees()
if __name__=='__main__':
    statistics()
    faults=audit()
    preview(scale=12)
    if any(faults):raise ValueError('routing')
