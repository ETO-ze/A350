"""Procedural component appearances. Positions, package sizes, rotation and pin 1 use assembly data.
The editable Blender proxies are for assembly visuals. For clearance use the STEP keep-outs.
"""
import math
from math import pi,sin,cos
class Body:
    def __init__(self):
        self.v=[];self.f=[];self.a=[]
    def face(self,mat,*ids):
        self.f.append(ids);self.a.append(mat)
    def block(self,mat,x,y,z,w,d,h):
        if min(w,d,h)<=.00001:raise ValueError((mat,w,d,h))
        n=len(self.v)
        self.v.extend((x+i*w/2,y+j*d/2,z+k*h/2)for k in(-1,1)for i,j in[(-1,-1),(1,-1),(1,1),(-1,1)])
        for l in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.face(mat,*(n+i for i in l))
    def tube(self,mat,x,y,z,r,h,vertices=32,orient='Z',phase=0):
        n=len(self.v)
        for k in (-1,1):
            for j in range(vertices):
                a=phase+2*pi*j/vertices
                u,v,t=r*cos(a),r*sin(a),k*h/2
                if orient=='Y':u,v,t=u,t,-v
                if orient=='X':u,v,t=t,u,v
                self.v.append((x+u,y+v,z+t))
        m=vertices
        self.face(mat,*[n+i for i in range(m-1,-1,-1)])
        self.face(mat,*[n+m+i for i in range(m)])
        for j in range(m):
            u=(j+1)%m
            self.face(mat,n+j,n+u,n+u+m,n+j+m)
    def stripe(self,mat,x,y,z,a,length,width,h):
        n=len(self.v)
        self.block(mat,0.,0.,z,length,width,h)
        for i in range(n,len(self.v)):
            u,v,t=self.v[i]
            self.v[i]=(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),t)
    def wire(self,mat,x,y,z0,z1,w=.42,d=.42):
        self.block(mat,x,y,(z1+z0)/2,w,d,z1-z0)
def body_of(label,row):
    ref=row['Designator'];fp=row['Footprint'];val=row['Value'];letter=ref[0]
    zmin,zmax=float(row['Z_min_mm']),float(row['Z_max_mm'])
    h=float(row['Height_from_selected_surface_mm'])
    top=row['Layer']=='Top'
    a=math.radians(float(row['EDA_rotation_deg']))
    w,d=map(float,(row['Width_X_mm'],row['Depth_Y_mm']))
    x,y=map(float,(row['Body_center_X_mm'],row['Body_center_Y_mm']))
    tx,ty=float(row['Pad1_X_mm'])-x,float(row['Pad1_Y_mm'])-y
    if fp.startswith(('PH_','SH_','KF_')):a-=pi/2
    if fp.startswith('KF_'):a=pi/2 if ref not in ('J1','J20')else -pi/2
    if abs(sin(a))>.5:w,d=d,w
    px,py=tx*cos(a)+ty*sin(a),-tx*sin(a)+ty*cos(a)
    b=Body();box=b.block;t=b.tube;beam=b.wire
    c='Silicon';white='Ivory';pin='Tin';rough=.06
    pth=row['Process']=='THT'
    if letter=='J' and fp=='DIP_SPST_127':
        box('Crimson',0,0,h/2,w,d,h)
        box('Ink',0,0,h,3.4,1.55,.24);box(white,-.84,0,h+.28,1.25,1.16,.59)
    elif fp.startswith('USB_'):
        box('Nickel',0,-.36,1.55,w,d-.72,2.97)
        box('Ink',0,d/2-.53,1.56,w-.38,.98,2.55)
        box('Silicon',0,d/2-.7,1.56,6.9,.96,.75)
        for j in range(12):box('Gold',.5*(j-5.5),d/2-.38,1.889,.27,.8,.072)
        for side in [-1,1]:
            box('Steel',side*(w/2-.12),.37,1.5,.24,d-.75,2.91)
            box('Steel',0,.37,1.55+1.39*side,w-.15,d-.75,.20)
            for v in [-2.5,1.9]:box('Nickel',side*(w/2-.3),v,-.5,.43,1.26,2.62)
    elif fp.startswith('KF_')or fp=='J_DC':
        count=2 if label=='FIO' else int(fp.split('x')[1].split('_')[0])
        box('Marine',0,.05,h*.44,w,d-.30,h*.88)
        for q in range(count):
            u=3.5*(q-(count-1)/2)
            t('Marine',u,.15,h*.866,1.66,h*.26)
            t('Ink',u,.15,h*.996,1.41,.08)
            t('Tin',u,.15,h+.047,1.21,.10)
            b.stripe('Ink',u,.15,h+.102,.6+q*.3,2.18,.25,.04)
            box('Ink',u,-d/2+.139,3.55,2.74,.21,3.72)
            box('Nickel',u,-d/2-.005,3.28,2.24,.10,.84)
            beam('Tin',u,py,-3.,.35,.75,.56)
        rough=.14
    elif letter=='J':
        if label=='FIO':count={'J_PNP':3,'J_Load':2,'J_Pilot':3,'J_Serial':6}[fp]
        else:count=int(fp.split('x')[1].split('_')[0])
        pitch=2.5 if fp=='J_PNP'else 1. if fp.startswith('SH_')else 2.
        thick=.61 if pitch>1.5 else .34
        z=.24*h
        sh=fp.startswith('SH_')
        box(white,0,0,z/2,w,d,z)
        box(white,0,d*.5-thick/2,(z+h)/2,w,thick,h-z)
        for side in (-1,1):
            box(white,side*(w-thick)/2,0,(z+h)/2,thick,d,h-z)
            box(white,side*.367*w,-d/2+thick/2,(z+h)/2,.255*w,thick,h-z)
            if sh:box('Tin',side*w/2,-.17*d,.43,.28,1.22,.75)
        box(white,0,-d/2+thick/2,h*.44,w*.53,thick,h*.63)
        box(white,0,-d/2-.08,h*.68,w*.36,.35,.42)
        for q in range(count):
            u=pitch*(q-(count-1)*.5)
            if sh:
                beam('Gold',u,0,z-.15,h-.89 if h>2.2 else h-.2,.24,.24)
                box('Tin',u,py,.15,.36,1.,.30)
            else:
                thick=.59 if pitch>2 else .48
                beam('Nickel',u,py,-3.05,h-1.38,thick,thick)
        rough=.074
    elif fp.startswith('RAD'):
        r=.48*w
        t('Ink',0,0,h/2,r,h-.19,48)
        t('Steel',0,0,h-.12,r*.87,.22,48)
        for i in (-1,1):b.stripe('Ash',0,0,h-.001,i*pi/4,w*.69,.11,.029)
        box('Steel',r*.96,0,h/2,.25,r*.52,h*.91)
        for i in (-1,1):t('Tin',i*abs(px),0,-1.37,.24,3.23,12)
    elif fp.startswith('TO220'):
        for j in (-1,0,1):
            u=j*2.54
            beam('Tin',u,py,-3.15,6.7,.86,.53)
            beam('Steel',u,py,4.1,6.88,1.4,.55)
        box('Silicon',0,.21,11.61,10.14,4.11,10.93)
        box('Nickel',0,1.76,14.46,9.95,1.25,15.2)
        for k in (1,-1):
            t('Ash',0,1.76+k*.634,18.89,1.96,.035,48,'Y')
            t('Ink',0,1.76+k*.661,18.89,1.71,.035,40,'Y')
        for j in range(3):box('Ash',-.92,-1.862,14.0-1.01*j,5.1-.77*j,.034,.29)
        rough=.18
    elif fp=='DIP4_P7.62':
        box('Silicon',0,0,2.67,6.46,4.52,4.01)
        for side in (-1,1):
            for j in (-1,1):
                x0=side*3.81;y0=j*1.27
                beam('Nickel',x0,y0,-2.78,2.48,.34,.62)
                box('Tin',side*3.50,y0,2.27,1.06,.71,.34)
        t('Ash',-2.16,1.16,4.68,.48,.04,24)
        for i in range(2):box('Nickel',.25,.37-.84*i,4.684,3.21-i*.72,.13,.027)
        rough=.18
    elif letter in 'UQ' and ('LGA'not in fp):
        quad='LQFP'in fp
        if quad:pitch=.50;count=25
        elif 'SOT' in fp:pitch=.95;count=2 if fp.endswith('_3') else 3
        elif 'VSSOP'in fp:pitch=.5;count=5
        elif 'TSSOP'in fp:pitch=.65;count=10 if '20'in fp else 7
        else:
            pitch=2.54 if 'SOP4_'in fp else 1.27
            count=2 if 'SOP4_'in fp else 9 if '18'in fp else 8 if '16'in fp else 4
        box('Silicon',0,0,(h+.18)/2,w,d,h-.18)
        dot=.51 if quad else min(.33,.14*w)
        t('Ash',-w/2+dot*1.8,d/2-dot*1.95,h+.006,dot,.028,24)
        pinw=min(.45,pitch*.50)
        for side in [-1,1]:
            for j in range(count):
                v=(j-(count-1)/2)*pitch
                if 'SOT'in fp and fp.endswith('_3'):
                    if side==1 and j==1:continue
                    v=0 if side==1 else 2*v
                if 'SOT'in fp and '_5'in fp and side==1 and j==1:continue
                u=side*(w/2+.16)
                length=max(.34,abs(px)-w/2+.06)
                box('Tin',side*(w/2+.22),v,h*.45,.55,pinw,.14)
                box('Tin',side*(w/2+.41),v,h*.25,.14,pinw,h*.48)
                box('Tin',side*(w/2+length*.5+.31),v,.089,length,pinw,.166)
                if quad:
                    box('Tin',v,u,h*.45,pinw,.47,.14)
                    box('Tin',v,side*(d/2+.31),h*.25,pinw,.14,h*.46)
                    box('Tin',v,side*(d/2+.63),.079,pinw,.81,.145)
        rough=.052
    elif letter=='L':
        box('Ash',0,0,h/2,w,d,h)
        for i in [-1,1]:box('Steel',i*(w/2-.43),0,.23,1.,d*.72,.46)
        rough=.56
    elif letter=='Y' or 'LGA'in fp:
        box(c,0,0,h*.46,w,d,h*.92)
        box('Steel' if letter=='Y'else 'Ash',0,0,h*.951,w*.9,d*.88,h*.1)
    else:
        if letter=='D' and 'LED'in fp:
            col='GlassGreen' if val.lower()=='green' else 'Amber'
            box(white,0,0,h*.23,w,d,h*.46)
            box(col,0,0,h*.657,w*.79,d*.83,h*.68)
            box('Silicon',w*.37,0,h*.99,.12,d*.71,.05)
        elif letter=='D':
            box(c,0,0,h/2,w,d,h)
            box('Nickel',-w*.33,0,h+.008,max(.18,.09*w),d*.97,.02)
        else:
            c='Ceramic' if letter=='C' else 'Ivory' if letter=='F'else c
            box(c,0,0,h/2,w*.849,d*.98,h*.98)
        for i in (-1,1):
            u=max(.14,w*.165)
            box(pin,i*(w/2-u*.46),0,h*.31,u,d,h*.62)
            if abs(px)>w*.46:
                box(pin,i*abs(px),0,.073,max(.26,min(1.02,abs(px)-w*.5+.44)),d*.77,.146)
        rough=.048
    return b,(x,y,zmin if top else zmax),a,top,rough
