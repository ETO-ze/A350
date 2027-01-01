"""Independent direct force balance and tool deflection by virtual work.

No engine calls for forces or kinematics. Sum gravity, translational inertia and
Euler rotational inertia around the world origin using the three mass groups
and every distal part. Compare to the spatial force cache from final_flex.
Compare tool displacements by reciprocal work to the direct displacement.
"""
from .final_flex import PLATES,PART,workloads,saved,meshdata
from .final_model import ROOT,B,IN,OUT,G,DT,C6,verify,path,read,check,num,data,table,filehash,peak
from scipy.spatial.transform import Rotation
import numpy as np

def mul(R,v):return np.einsum('bij,bj->bi',R,v)
def backward(R,v):return np.einsum('bji,bj->bi',R,v)
def rot(q,axis):
    # Rodrigues without using the MJCF rotation matrices
    a,b,c=axis;S=np.array([[0.,-c,b],[c,0.,-a],[-b,a,0.]])
    return np.eye(3)+np.sin(q)[:,None,None]*S+(1-np.cos(q))[:,None,None]*(S@S)
def balance(x,i,j,label,*,with_base=False):
    n=j-i
    Z=np.zeros((n,3))
    at,acc,w,alpha=Z,Z,Z,Z
    R=np.broadcast_to(np.eye(3),(n,3,3))
    kinematics=[]
    for k in range(6):
        q=x['q'][i:j,k];qd=x['v'][i:j,k,None];qdd=x['a'][i:j,k,None]
        p=R@(np.asarray(B['offset_mm'][k])*.001)
        axis=R@np.asarray(B['axis'][k],float)
        at=at+p
        acc=acc+np.cross(alpha,p)+np.cross(w,np.cross(w,p))
        alpha=alpha+axis*qdd+np.cross(w,axis)*qd
        w=w+axis*qd
        R=R@rot(q,B['axis'][k])
        kinematics.append((R,at,acc,w,alpha))
    def wrench(obj,frame,where=None,clock=None):
        rot_,o,a,om,al=frame
        m=obj['kg'];u=np.asarray(obj['com_m']);I=np.asarray(obj['inertia_kgm2'])
        if clock is not None:u=clock@u;I=clock@I@clock.T
        if where is not None:u=u+where
        r=rot_@u
        inertia=rot_@I@rot_.transpose(0,2,1)
        force=m*([0.,0.,-G]-a-np.cross(al,r)-np.cross(om,np.cross(om,r)))
        torque=np.cross(o+r,force)-mul(inertia,al)-np.cross(om,mul(inertia,om))
        return np.c_[force,torque]
    s=x['state'][i:j]
    tail=np.zeros((n,6))
    tcp=at+(R[:,:,1]*(B['seam_mm']*.001))
    for st,tool in [(1,'T1'),(2,'T2')]:
        k=(s==st)|(s==st+2);h=s==st+2
        if not np.any(k):continue
        tail[k]+=wrench(B['links'][tool],kinematics[-1])[k]
        d=B['tcp_mm'][tool]*.001
        tcp[k]=at[k]+R[k,:,1]*d
        if np.any(h):
            mass=B['loads']['sheet'if st==2 else label]
            tail[h]+=wrench(mass,kinematics[-1],np.array([0,d,0]),np.array([[1,0,0],[0,0,-1],[0,1,0]]))[h]
    result=np.empty((n,6,12));bases=[]
    for k in range(5,-1,-1):
        plate=PART['plates'][PLATES[k]];g=plate['groups'];pose=np.asarray(plate['pose'])
        frame=kinematics[k];M=frame[0]@pose[:,:3];O=frame[1]+frame[0]@(pose[:,3]*.001)
        tail+=wrench(g['head'],frame)
        distributed=wrench(g['plate'],frame)
        for u,ff in ((0,tail),(6,distributed)):
            result[:,k,u:u+3]=backward(M,ff[:,:3])
            result[:,k,u+3:u+6]=1000*backward(M,ff[:,3:]-np.cross(O,ff[:,:3]))
        bases.append((M,1000*backward(M,tcp-O)))
        tail+=distributed+wrench(g['foot'],frame)
    if with_base:return result,bases[::-1],tail
    return result,bases[::-1]

def virtual(W,M,v,info):
    # Work at each of three world unit forces acting at the TCP.
    C=np.array(info['C'])
    f=W.copy()
    for col,centre in [(0,'load_origin_mm'),(6,'body_origin_mm')]:
        f[:,col+3:col+6]+=np.cross(f[:,col:col+3],info[centre])
    r=v-info['load_origin_mm']
    du=np.empty_like(r)
    for k in range(3):
        unit=np.zeros_like(W)
        unit[:,:3]=M[:,k,:]
        unit[:,3:6]=np.cross(r,unit[:,:3])
        du[:,k]=np.sum(f*(unit@C.T),axis=1)
    return du

def main():
    verify()
    totals=[];segments=[];rows=[];count=0
    capture=[r for r in read(OUT/'Grip/SolidCapture.csv')if r['mesh']=='fine'and r['phase']=='closed'and r['condition']=='unreferenced']
    ref=[r for r in read(OUT/'Structure/Systems.csv')if r['mesh']=='fine']
    maps=[meshdata(k,'fine')for k in PLATES]
    for name,label in workloads():
        s=path(name);n=s['n']
        with np.load(saved(name,label))as archive:
            check(str(archive['partition'])==filehash(IN/'Partitions.json')and str(archive['source'])==B['paths'][name]['sha256'],'stale')
            cache=dict(archive)
        xyz=np.empty((n,6,3))
        errs=np.zeros((6,12));rot_err=lever_err=0.
        for i in range(0,n,512):
            j=min(n,i+512)
            W,bases=balance(s,i,j,label)
            errs=np.maximum(errs,np.max(abs(W-cache['W'][i:j]),axis=0))
            for k,(R,vec)in enumerate(bases):
                rot_err=max(rot_err,peak(R-cache['R'][i:j,k]))
                lever_err=max(lever_err,peak(vec-cache['tcp'][i:j,k]))
                xyz[i:j,k]=virtual(W[:,k],R,vec,maps[k])
        count+=n
        dx=xyz.sum(axis=1)
        for k,key in enumerate(PLATES):
            rows.append(dict(path=name,load=label,plate=key,samples=n,
                 max_force_error_N=float(max(errs[k,[0,1,2,6,7,8]])),
                 max_moment_error_Nmm=float(max(errs[k,[3,4,5,9,10,11]])),
                 max_tcp_contribution_mm=num(max(np.linalg.norm(xyz[:,k],axis=1)))))
        source=next(r for r in ref if r['path']==name and r['load']==label)
        delta=abs(max(np.linalg.norm(dx,axis=1))-float(source['max_combined_mm']))
        totals.append(dict(path=name,load=label,samples=n,rotation_difference=rot_err,lever_difference_mm=lever_err,
                          max_travel_displacement_error_mm=float(delta)))
        for c in capture:
            if c['path']!=name or c['load']!=label:continue
            t=int(round(float(c['t_s'])/DT))
            h=np.deg2rad(s['yaw_deg'][t])
            xaxis=np.array([np.cos(h),-np.sin(h),0.])
            check(abs(dx[t]@xaxis-float(c['free_dx_mm']))<1.e-6,'capture drift')
            for k,key in enumerate(PLATES):
                a=xyz[t,k]
                segments.append(dict(path=name,load=label,plate=key,t_s=c['t_s'],dx_world_mm=num(a[0]),
                     dy_world_mm=num(a[1]),dz_world_mm=num(a[2]),dx_grasp_mm=num(a@xaxis),
                     net_dx_grasp_mm=num(dx[t]@xaxis)))
    table('Structure/Direct.csv',rows)
    table('Structure/Work.csv',totals)
    table('Structure/AtClosure.csv',segments)
    verify_err=dict(force_N=max(r['max_force_error_N']for r in rows),moment_Nmm=max(r['max_moment_error_Nmm']for r in rows),
         displacement_mm=max(r['max_travel_displacement_error_mm']for r in totals),
         rotation=max(r['rotation_difference']for r in totals),lever_mm=max(r['lever_difference_mm']for r in totals))
    print(count,verify_err,flush=True)
    check(max(verify_err.values())<1.e-6 and count==85923 and len(segments)==36,'balance or virtual work')
    data('Structure/Direct.json',dict(samples=count,plate_states=count*6,traction_components=count*6*12,
       largest_differences=verify_err,scope='Independent direct force and Euler moment sums using the same rigid masses, supplied trajectories and offsets. Reciprocal virtual work on the original six fine flexibility matrices. Checks sign, reference, units and transforms. Cannot check actual compliance, mass grouping or constraints.',
       sources={k:filehash(ROOT/k)for k in ['verification/Final/Inputs/Partitions.json','verification/Final/Structure/Systems.csv','verification/Final/Grip/SolidCapture.csv']}))
if __name__=='__main__':main()
