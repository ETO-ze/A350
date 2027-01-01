"""Unmeasured joint zero offset sensitivity of the actual C6 / sheet jobs.
Output is a necessary planar side-clearance screen. It is not a guarantee
against contact during insertion, tilt, unseating or impacts.
"""
from .final_model import *
from a350.seating import screen,seat,NESTS,CARRIED,OBSERVED
from itertools import product

SIGNS=np.array(list(product([-1.,1.],repeat=6)))
PITCHES=(0.,.002,.005,.01,.02,.03,.05,.1)
BOTTOM={'T1':-27.,'T2':-1.6}
CENTER={'T1':np.array([-214.,155.,40.]),'T2':np.array([214.,155.,26.])}
def fk(q,tool):
    # Reconstruct the six transforms directly in millimetres. Undo the
    # installed downward wrist orientation at TCP, so Z is up when nominal.
    v=np.zeros((len(q),3))
    R=np.broadcast_to(np.eye(3),(len(q),3,3)).copy()
    for j,(axis,offset)in enumerate(zip(B['axis'],B['offset_mm'])):
        v+=R@np.asarray(offset,float)
        R=R@Rotation.from_rotvec(q[:,j,None]*axis).as_matrix()
    v+=R@[0.,B['tcp_mm'][tool],0.]
    return v,R@np.array([[1,0,0],[0,0,-1],[0,1,0]])

def gap(n,u,yaw):
    # Maximise both planar half extents over the auxiliary yaw interval.
    (w,h,r),(m,k,R)=NESTS[n]
    W=w/2-r;H=h/2-r
    e,b=CARRIED
    check(peak(yaw)+b<5. and r>=R,'angular range')
    t=np.deg2rad(abs(yaw)+b)
    check(t.max()<min(math.atan2(W,H),math.atan2(H,W)),'yaw monotonic')
    x=m/2-r-e-W*np.cos(t)-H*np.sin(t)-abs(u[:,0])
    y=k/2-r-e-H*np.cos(t)-W*np.sin(t)-abs(u[:,1])
    return np.minimum(x,y)

def run(s,tool,ip,io,scenario,degrees,signs=SIGNS):
    sign=np.atleast_2d(signs)
    qerr=np.deg2rad(degrees*sign)
    v,R=fk(s['q'][io]+qerr,tool)
    if scenario=='fixed_from_pick':
        t,A=fk(s['q'][ip]+qerr,tool)
        n,P=fk(s['q'][ip,None],tool)
        M=R@A.transpose(0,2,1)
        v+=np.einsum('nij,nj->ni',M,n-t)
        R=M@P
    else:check(scenario=='centered_on_tool','method')
    z=BOTTOM[tool]
    lower=v+R@[0.,0.,z]-CENTER[tool]-[0.,0.,z]
    yaw=np.degrees(np.arctan2(R[:,1,0],R[:,0,0]))
    n=seat('C6',tool)
    gaps=gap(n,lower,yaw)
    i=gaps.argmin()
    bound=screen(n,tuple(float(y)for y in (*lower[i,:2],yaw[i])),CARRIED)
    check(abs(bound['minimum_mm']-gaps[i])<.00000051,'independent rectangular check')
    w,h,r=NESTS[n][0]
    rise=abs(R[:,2,0])*(w/2-r)+abs(R[:,2,1])*(h/2-r)+r*np.hypot(R[:,2,0],R[:,2,1])
    return dict(path=s['name'],tool=tool,nest=n,transfer=scenario,offset_deg=degrees,corners=len(sign),
         planar_nonpositive=int(np.sum(gaps<=0)),worst_gap_mm=num(gaps[i]),edge=bound['nearest'],
         signs=''.join('P'if x>0 else 'N'if x<0 else '0'for x in sign[i]),
         worst_dx_mm=num(lower[i,0]),worst_dy_mm=num(lower[i,1]),worst_yaw_deg=num(yaw[i]),
         max_abs_bottom_z_error_mm=num(max(abs(lower[:,2])+rise)),max_abs_heading_deg=num(peak(yaw)))

def envelope(tool):
    nest=seat('C6',tool)
    # |yaw|=0..800 mdeg. For fixed yaw, extremal Cartesian values of a
    # disk of integer commands are achievable on each coordinate axis.
    bound=873 if tool=='T1'else 721
    rows=[]
    for i in range(801):
        radius=750-((i*bound+999)//1000)
        test=screen(nest,(radius/1000.,radius/1000.,i/1000.),OBSERVED)
        rows.append((test['minimum_mm'],i,radius,test['nearest']))
    mg,i,r,side=min(rows)
    axis=0 if side.startswith('X')else 1
    real=[0.,0.,i/1000.];real[axis]=r/1000.
    check(screen(nest,tuple(real),OBSERVED)['minimum_mm']==mg,'axis extrema')
    return dict(tool=tool,nest=nest,min_input_mm=mg,realizable_input_at_min=real,
        pickup_yaw_levels_nonpositive=sum(x[0]<=0 for x in rows),levels=801,
        drop_min_command_envelope_mm=screen(nest,(.4,.4,0.),CARRIED)['minimum_mm'],
        drop_centered_mm=screen(nest,error=CARRIED)['minimum_mm'])

def main():
    verify();trials=[];edge=[];single=[]
    for name in NAMES:
        s=path(name)
        for tool,st in [('T1',3),('T2',4)]:
            a=np.where(s['state']==st)[0]
            if not len(a):continue
            ip,io=a[0],a[-1]
            v,R=fk(s['q'][[ip,io]],tool)
            check(peak(v-s['wrist_mm'][[ip,io]]+[0.,0.,B['tcp_mm'][tool]])<.000001 and
                peak(R[:,2]-[0,0,1])<1.e-9 and abs(s['yaw_deg'][io])<1.e-8,'axis agreement')
            for scenario in ['centered_on_tool','fixed_from_pick']:
                zs=[run(s,tool,ip,io,scenario,d)for d in PITCHES]
                trials.extend(zs)
                lo=0.;hi=.25
                check(zs[0]['worst_gap_mm']>0,'nominal')
                if run(s,tool,ip,io,scenario,hi)['worst_gap_mm']<=0:
                    for _ in range(18):
                        mid=(lo+hi)/2
                        if run(s,tool,ip,io,scenario,mid)['worst_gap_mm']>0:lo=mid
                        else:hi=mid
                    threshold=round(hi,7)
                else:threshold=''
                edge.append(dict(path=name,tool=tool,transfer=scenario,
                    pick_tick=ip,drop_tick=io,zero_extra_deg_mm=zs[0]['worst_gap_mm'],
                    at_0p01deg_mm=zs[3]['worst_gap_mm'],at_0p02deg_mm=zs[4]['worst_gap_mm'],
                    at_0p05deg_mm=zs[6]['worst_gap_mm'],sample_corner_zero_crossing_deg=threshold))
                for j in range(6):
                    single.append(run(s,tool,ip,io,scenario,.02,np.array([-1.,1.])[:,None]*np.eye(6)[j]))
    inputs=[envelope(tool)for tool in ('T1','T2')]
    check(len(trials)==144 and len(edge)==18 and len(single)==108,'sensitivity count')
    for nm,rows in [('Corners',trials),('Threshold',edge),('SingleAxis',single)]:
        table('Tolerance/'+nm+'.csv',rows)
    data('Tolerance/Summary.json',dict(placements=len(edge)//2,scenarios=len(edge),
      samples=sum(i['corners']for i in trials+single),main_sweep_deg=PITCHES,secondary_allowance=CARRIED,
      centered='Load fully recentres on the tool. Apply residual joint zero deviation at drop only.',
      fixed_from_pick='Same joint zero errors at pickup and delivery. Load starts at nominal pick and stays rigid relative to the biased TCP from capture onward.',
      datum_mm=BOTTOM,models=inputs,minimum_at_no_extra_mm=min(z['zero_extra_deg_mm']for z in edge),
      corrected=[i for i in edge if i['path']=='corrected'],
      limitations='Extra residual biases selected for sensitivity, not measured. Corner samples only. Bisection estimates a sign change for these corners. The additional planar allowance can overlap actual zero error. Bottom-centre and heading projected into 2D. Out-of-plane corner error separate. No compliant contact or failure probability.',
      sources={k:filehash(ROOT/k)for k in ['a350/seating.py','firmware/control.c','engineering/seat_test.py']}))
    print(inputs)
    for row in edge:
        if row['path']=='corrected':print(row)
if __name__=='__main__':main()
