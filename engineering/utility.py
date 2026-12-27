"""Field interfaces on the ATI / SMC stack.

Hose volumes on individual tools are rigid only for collision screening.
Do not send the surrogates of pneumatic or electrical items to a machine shop.
"""
from .geometry import *
from .harness import bent
from .loom_cad import bend_solid
from a350 import spec as s

GOLD='d7ab5b'
def straight():
    hexagon=circle(8./math.sqrt(3),6,30)
    sh=join(path(hexagon[0],hexagon[1:],0.,5.),cyl(4.85,4.9,10.7),
            cyl(3.25,10.,13.),cyl(4.8,11.8,13.2))
    return Part('N51','QSM-M5-4 直通气接头',sh,'成品',STEEL,'外购',
         'Festo，按拧入后 13.2 伸出，M5 密封垫，接管 Ø4。实测螺纹长度及密封面。',.005)
def elbow(m):
    h,axis=(14.5,9.6) if m==5 else (15.5,10.6)
    sh=join(cyl(4.,0,h),move(join(cyl(4.1,0.,5.),cyl(4.9,4.,13.3),
        cyl(3.,12.,15.5),cyl(4.8,14.4,15.7)),offset(z=axis)@ry(90)))
    return Part('N5'+str(m),'QSML-M%d-4 弯头'%m,sh,'成品',GRAPHITE,'外购',
        'Festo，Ø4。外形按总高包络，拧紧后调整朝向，实物复测中心高和插深。',.006)
def radial(a,d,w):
    return offset(y=w)@ry(a)@offset(z=d)
def hose(A,key,k,nodes,rad=20.,r=2.,mat='PU',color='262f37',note=''):
    curves=[]
    path,mrad=bent(nodes,rad,.25,curves)
    L=np.linalg.norm(np.diff(path,axis=0),axis=1).sum()
    desc='Ø4 软管' if r==2. else '现场线套'
    p=Part(key,desc,bend_solid(curves,r),mat,color,'管线',
      f'外露中线 {L:.2f}，最小弯曲半径 {mrad:.2f}。另加两端插深，实配。'+note)
    if not hasattr(A,'hoses'):A.hoses=[]
    A.hoses.append((key,k,round(2*r,2),round(L,2),round(mrad,2),note))
    A.put(p,k)
def accessories(A):
    A.stage='07'
    j=s.SEAM
    # x+, v+ are physical right and up when looking from robot towards tool.
    # Tool manual view from EOAT reverses left/right.
    for tag,theta,d in [('LOCK',25.,5.),('UNLOCK',-25.,5.),
                    ('3',-65.,10.5),('4',65.,10.5),('5',90.,5.)]:
        A.put(straight(),6,radial(theta,25.,j-d),'MC-'+tag)
    A.stage='08'
    A.put(straight(),'T1',radial(90.,25.,j+10.),'T1-5')
    A.put(straight(),'T1',offset(15.3,s.GRIP+7.5,6.5)@ry(90),'T1-A')
    # Closing port on single acting C must breathe. Keep the return clear.
    hose(A,'AT1','T1',[(38.2,j+10.,0.),(78.,j+10.,0.),(78.,s.GRIP+7.5,6.5),
                       (28.5,s.GRIP+7.5,6.5)],19.,note='T1-5 至开爪口，向 +X 外绕')
    # Auto-switch protrusion allowance on the rear face. Always set electrically.
    sense=Part('AS','D-M9P PNP 磁性开关',rect(-2.4,2.4,-2.,2.,.8,0.,16.),
        '成品',BLACK,'外购','预留出槽空间。闭合与打开分别调节并固定，按实测执行件动作。',.005)
    for sign in (-1,1):
        A.put(sense,'T1',offset(sign*5.8,s.GRIP+5.,-13.8)@rx(-90),'T1-'+('C' if sign<0 else 'O'))
    A.stage='09'
    for sign,port in ((-1,3),(1,4)):
        # Thread along respective radial. Exit tangentially upwards.
        T=radial(sign*65.,25.,j+10.)@rz(180 if sign==1 else 0)
        a=A.put(elbow(5),'T2',T,f'T2-{port}')
        W=offset(sign*15.,s.TCP['T2']-38.5,0.)@rx(90)@rz(90)
        b=A.put(elbow(3),'T2',W,'T2-B'+str(port))
        tip=lambda M,h:M[:3,:3]@np.array([15.7,0.,h])+M[:3,3]
        p=tip(T,9.6); q=tip(W,10.6)
        f=p+T[:3,0]*31.
        g=q+W[:3,0]*(f[2]-q[2])
        hose(A,'AT'+str(port),'T2',[p,f,g,q],19.,note=f'T2-{port} 至同侧吸盘，朝 +Z 弯曲')
