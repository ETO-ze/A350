"""All transitions through soldered PA pins. No vias, pours or plane nets."""
from board import *
from copper import *
rt('J1.1','J1.2',w=.45)
rt('J1.8',(10.,11.4),(9.2,12.2),'J2.1',w=.52)
rt('J1.6',(14.,11.4),(11.2,14.2),'J2.2',w=.40)
rt('J1.5',(16.,11.4),(13.2,14.2),'J2.3',w=.52)
rt((16.,11.4),'J3.3',w=.52)
rt('J1.7',(12.,9.9),(21.8,19.7),'J3.2',l=B,w=.40)
rt('J2.1',(9.2,20.6),(10.8,19.),(18.2,19.),(19.8,20.6),'J3.1',l=B,w=.52)

def check():
    errors=audit()
    if any(errors):raise ValueError(errors)
    for ref,x,y in BOSSES:
        for tag,layer,n,obj in shapes():
            if n=='NPTH':continue
            g=Point(x,y).distance(obj)-.575
            if g<.35:raise ValueError((ref,tag,g))
    assert len(tracks)==7 and not vias
    print('segments',sum(len(p)-1 for *_,p in tracks))
if __name__=='__main__':
    check()
    preview(scale=24,labels=True)
