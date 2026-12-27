"""Mated connector projection for fit, with separate split power and CAN for J2.

Three coordinates locate the mating face in stator coordinates. Length is the
reserved mated extension. Use original RobStride looms and limit bundle OD at
the tail to 6.5 mm, 4.3 for the CAN-only lead. No pin genders inferred from CAD.
"""
from .geometry import *
# id, station, face centre, exit, housing
PLUGS=[
    ('M1',1,( 27.1, .57,-44.793),'+X','XT22'),
    ('M2V',2,(-38.3,-6.91,-50.45),'-X','XT30'),
    ('M2D',2,(-38.3, 6.89,-50.0),'-X','GH2'),
    ('M3',3,(-.07, 33.11,-38.93),'+Y','XT22'),
    ('M4',4,(-27.2,-.59,-44.793),'-X','XT22'),
    ('M5',5,( 27.1, .57,-44.793),'+X','XT22'),
    ('M6',6,(-22.5,.09,-36.43),'-X','XT22')]
SIZES={'XT22':(13.1,5.1,16.),'XT30':(11.,5.,16.),'GH2':(6.7,4.4,10.)}

def connectors(A):
    for tag,num,xyz,direction,code in PLUGS:
        w,h,l=SIZES[code]
        m=A.items['J%dS'%num]
        kind=dict(XT22='XT30(2+2)-F.G.B',XT30='XT30UW-F.G.B',GH2='GH 1.25 2P')[code]
        w2=2.15 if code=='GH2' else 3.25
        # The reserved external zone starts 0.05 beyond the rounded face
        # datum. Do not include any part of the mating contacts in this fit.
        raw=join(rect(-w/2,w/2,-h/2,h/2,.85,.05,l-4),
                 rect(-w/2-.35,w/2+.35,-h/2-.45,h/2+.45,1.,l-5,l-2),
                 cyl(w2,l-2.5,l))
        plug=Part('MP-'+code,kind+' 线端带尾套',raw,'成品',BLACK if code=='GH2' else BRASS,'外购',
          '电机配套线，尾套按占用包络。端子定义须对照铭牌及实物。',.002 if code=='GH2' else .006)
        T={'+X':XP,'-X':rz(180)@XP,'+Y':rz(90)@XP}[direction]
        A.stage='0'+str(num)
        A.put(plug,m.group,m.T@offset(*xyz)@T,tag)
