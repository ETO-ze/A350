"""Plane centres and rotating local frames for manual harness layout."""
import numpy as np
from .strand_path import spans,save,mag
NAMES={'P1':('A','B'),'P2':('B','C'),'P3':('C','D'),'P4':('D','E'),'P5':('E','F')}
def marks():
    data=[]
    def add(id_,tag,k,note,role=''):
        a=g[tag]
        p,t,u,v=[x[0]for x in a.frame(k)]
        R=np.array([u,v,t])
        assert np.linalg.norm(R@R.T-np.eye(3))<1.e-8 and np.linalg.det(R)>.99999
        data.append([id_,tag,round(k,6),note,role,*p.round(6),*u.round(9),*v.round(9),*t.round(9)])
    g=spans()
    for key,a in g.items():
        first,last=NAMES[key]
        add(first+'+',key,0.,'入口')
        if key=='P2':
            add('BV',key,77.5,'M2V','AX-03 / 04')
            add('BD',key,98.7,'Y12','C01-B / C01-C / C01-S2')
        if key=='P3':
            add('C3',key,130.5,'M3','AX-05 / 06 / C01-C')
            add('C4',key,349.,'M4 / Y21','AX-07 / 08 / C02-A / C02-B / C02-S1')
        if key=='P5':add('EK',key,a.twist,'终端 205 起点')
        if key in ('P2','P3','P5'):
            add(first+'1',key,a.start,'换位开始')
            add(first+'2',key,a.start+a.blend,'换位结束')
        add(last+'-',key,a.L,'出口' if key!='P3'else 'M5 / M6 / Y22',
            'AX-09 / 10 / 11 / 12 / C02-B / C02-C / C02-S2'if key=='P3'else '')
    order=sorted(data,key=lambda r:(r[1],r[2]))
    assert len(order)==len({line[0]for line in order})==21
    for letter in 'BCDE':
        a,b=[line for line in order if line[0] in (letter+'-',letter+'+')]
        assert mag(np.asarray(a[5:])-np.asarray(b[5:]))<.000001,letter
    save('StrandMarks','位置 线段 轴上里程_mm 说明 引出或交接 中心X 中心Y 中心Z uX uY uZ vX vY vZ tX tY tZ',order)
    return order
if __name__=='__main__':marks()
