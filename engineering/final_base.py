"""Loads transmitted through J1 by moving Drive rigid bodies only.

Wrench on the fixed part, referred to the centre of B01 at the upper
surface of W01E. Compare Newton-Euler summation and engine reaction.
No prediction of bolt stresses, support capacity, slip or overturning.
"""
from .final_direct import balance
from .final_flex import workloads
from .final_model import *

def anchor():
    f=Q/'Station/Drive-Index.csv'
    src={z['key']:z for z in read(f)if z['group']=='Arm'}
    def box(k):
        return np.array([[float(src[k][axis+side]) for axis in 'xyz'] for side in ('min','max')])
    b=box('B01_B01')
    check(peak(b-[[-86,-86,0],[86,86,10]])<1.e-6 and box('W01_W01E')[1,2]==0,'base datum')
    c=[]
    for i in range(1,5):
        p=box(f'B01.0{i}_SH8-25')
        c.append(p.mean(axis=0)[:2])
    check({tuple(t)for t in c}=={(x,y)for x in (-74.,74.)for y in (-74.,74.)},'mount centres')
    return f,c

def measure(name,load):
    s=path(name)
    forces=np.zeros((s['n'],6));ref=np.empty_like(forces);delta=0.
    for state in np.unique(s['state']):
        m=get_model(False,int(state),load)
        d=mj.MjData(m);idx=m.body('link1').id
        hit=np.flatnonzero(s['state']==state)
        for i in hit:
            d.qpos[:]=s['q'][i];d.qvel[:]=s['v'][i];d.qacc[:]=s['a'][i]
            mj.mj_inverse(m,d)
            mj.mj_rnePostConstraint(m,d)
            forces[i,:3]=-d.cfrc_int[idx,3:]
            forces[i,3:]=-d.cfrc_int[idx,:3]
            ref[i,0:3]=d.subtree_com[idx]
            ref[i,3]=d.qfrc_inverse[0]
        forces[hit,3:]+=np.cross(ref[hit,:3],forces[hit,:3])
    for i in range(0,s['n'],512):
        j=min(i+512,s['n'])
        _,_,net=balance(s,i,j,load,with_base=True)
        delta=max(delta,peak(net-forces[i:j]))
    check(delta<1e-7 and peak(ref[:,3]-forces[:,5])<1e-7 and np.all(forces[:,2]<0),'balance',name,delta)
    lateral=np.linalg.norm(forces[:,:2],axis=1)
    bending=np.linalg.norm(forces[:,3:5],axis=1)
    torsion=abs(forces[:,5])
    fz=-forces[:,2]
    # Location at which the equivalent force would reproduce Mx and My
    # on z=0. It is not the centre of pressure of the finished assembly.
    x=forces[:,4]/fz;y=-forces[:,3]/fz
    check(peak(-y*fz-forces[:,3])<1e-8 and peak(x*fz-forces[:,4])<1e-8,'force line')
    out=[]
    for kind,signal in [('bending',bending),('torsion',torsion),('lateral',lateral),('down',fz),
                        ('resultant_projection',np.maximum(abs(x),abs(y)))]:
        i=int(np.argmax(signal))
        out.append(dict(path=name,load=load,extreme=kind,time_s=num(i*DT),stage=s['events'][i],
              state=int(s['state'][i]),Fx_N=num(forces[i,0]),Fy_N=num(forces[i,1]),Fz_N=num(forces[i,2]),
              Mx_Nm=num(forces[i,3]),My_Nm=num(forces[i,4]),Mz_Nm=num(forces[i,5]),
              lateral_N=num(lateral[i]),bending_Nm=num(bending[i]),force_line_x_mm=num(1000*x[i]),force_line_y_mm=num(1000*y[i])))
    return out,dict(path=name,load=load,frames=s['n'],max_difference=float(delta),
               downward_peak_N=num(max(fz)),max_lateral_N=num(max(lateral)),peak_bending_Nm=num(max(bending)),
               max_torsion_Nm=num(max(torsion)),moving_force_line_peak_coordinate_mm=num(1000*max(peak(x),peak(y))))

def main():
    verify()
    f,c=anchor();loads=[];stats=[]
    for name,load in workloads():
        events,info=measure(name,load)
        loads.extend(events);stats.append(info)
        print(name,load,info['peak_bending_Nm'],info['max_difference'])
    table('Structure/InterfaceLoads.csv',loads)
    table('Structure/InterfaceSummary.csv',stats)
    data('Structure/Interface.json',dict(samples=sum(s['frames'] for s in stats),max_difference=max(s['max_difference']for s in stats),
         bending=max(loads,key=lambda x:x['bending_Nm']),down_N=max(s['downward_peak_N']for s in stats),
         shear_N=max(s['max_lateral_N']for s in stats),yaw_Nm=max(s['max_torsion_Nm']for s in stats),
         sources={f.relative_to(ROOT).as_posix():filehash(f)},B01_fastener_xy_mm=c,
         method='World axes. Wrench transmitted by moving rigid bodies only, on the stationary structure about the J1 centre projected to z=0. Referred to B01/W01E datum. Negative Fz is down. X and Y coordinates reproduce the overturning moment without distributing load to fasteners. Rows retain simultaneous force and moment components at each extremum.',
         scope='Drive. No base or frame self weight, harness reactions, other equipment, support preload or flexibility, braking, impacts, contact or operator forces. Excludes S48. Not a floor, stability, motor or bolt qualification.'))
if __name__=='__main__':main()
