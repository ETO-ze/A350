"""Drive free-pose versus the actual T12 / PB3 / PB2L solids at capture.
Tests for overlap with stationary, rigid work BEFORE transfer. If the prescribed
pose intersects, a real body could move, deflect or jam. The geometric common
volume is not the indentation, force, retention or probability of a collision.
"""
from .final_coupling import map_pose,workloads,path,saved,filehash,verify,table,data,check,num,peak,IN,OUT,ROOT,B,DT
from .final_stock import read_step,volume
from .geometry import move,bbox,op
from .final_model import read
from a350.kinematics import rx,ry,rz,offset,transform
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from itertools import product
from scipy.spatial.transform import Rotation
import numpy as np

def geometry():
    paths={r['part']:r for r in read(OUT/'Fabrication/Parts.csv')}
    solids={};sources={}
    for k in ['PB3','PB2L','T12']:
        r=paths[k];p=ROOT/r['file'];h=filehash(p)
        check(h==r['sha256'],'released part changed',k)
        sources[r['file']]=h
        q=read_step(p)
        check(abs(volume(q)-float(r['volume_mm3']))<.0001,k,'units')
        if k=='T12':
            solids['L']=move(q,offset(z=14.4)@rx(-90.)@ry(180.))
            solids['R']=move(q,offset(z=14.4)@rx(-90.))
        else:solids[k]=move(q,offset(z=-7.4 if k=='PB3'else -12.))
    ref={'PB3':'P02','PB2L':'PB2L','L':'hook-L','R':'hook-R'}
    for k,name in ref.items():
        expected=next(q['box_mm']for q in B['envelopes']if q['id']==name)
        s=solids[k]
        if k in ('L','R'):s=move(s,offset(y=B['tcp_mm']['T1'])@rx(90.))
        check(peak(bbox(s)-expected)<.0001,'orientation',k)
    return solids,sources

def clearance(h,obj):
    search=BRepExtrema_DistShapeShape(h,obj)
    check(search.IsDone(),'extrema')
    gap=search.Value()
    v=0.
    if gap<.0001:
        v=abs(volume(op(BRepAlgoAPI_Common,h,obj)))
    return gap,v

def trial(solids,T,jaw,dx=0.,dy=0.,ang=0.,dt=0.):
    X=np.linalg.inv(offset(dx,dy)@rz(ang))@T
    gaps=[];common=[]
    for label,sign in [('L',-1),('R',1)]:
        finger=move(solids[label],X@offset(x=sign*(jaw+dt)))
        for k in ['PB3','PB2L']:
            g,v=clearance(finger,solids[k])
            gaps.append(g);common.append(v)
    return dict(jaw_travel_mm=num(jaw),offset_x_mm=dx,offset_y_mm=dy,offset_yaw_deg=ang,shim_error_mm=dt,
        free_dx_mm=num(T[0,3]),free_dy_mm=num(T[1,3]),relative_z_mm=num(T[2,3]),L_handle_gap_mm=num(gaps[0]),
        R_handle_gap_mm=num(gaps[2]),cover_gap_mm=num(min(gaps[1],gaps[3])),
        L_handle_common_mm3=num(common[0]),R_handle_common_mm3=num(common[2]),cover_common_mm3=num(common[1]+common[3]),
        overlap=int(max(common)>1e-5))

def main():
    verify()
    shapes,src=geometry()
    reference=trial(shapes,offset(z=-1),0.)
    check(abs(reference['L_handle_gap_mm']-.65)<1.e-6 and abs(reference['R_handle_gap_mm']-.65)<1.e-6,'datum')
    neg=trial(shapes,offset(x=.8,z=-1.),0.)
    check(neg['overlap']and neg['L_handle_common_mm3']>0 and not neg['R_handle_common_mm3'],'positive control')
    samples=[];corners=[];stats=[]
    for name,label in workloads():
        if name=='T2':continue
        s=path(name);pick=np.array(B['paths'][name]['pick']['T1'])
        held=np.nonzero(s['state']==3)[0]
        idx=np.nonzero((s['state']==1)&(s['events']=='close'))[0]
        a,b=int(idx[0]),int(idx[-1]);end=int(held[0])-1
        R0=rz(-s['yaw_deg'][b])[:3,:3]
        seq={'descending':a-1,'half':int(idx[abs(s['jaw_mm'][idx]-1.5).argmin()]),
             'closed':b,'before_transfer':end}
        check(s['jaw_mm'][b]==0 and s['jaw_mm'][a-1]==3 and
               peak((s['wrist_mm'][b]-[0,0,B['tcp_mm']['T1']])-pick-[0,0,-1])<.00001 and
               s['state'][end]==1,'pickup stages',name)
        with np.load(saved(name,label))as f:
            check(str(f['partition'])==filehash(IN/'Partitions.json')and str(f['source'])==B['paths'][name]['sha256'],'stale')
            for mesh in ('base','fine'):
                u,w=map_pose(f,s,name,label,mesh)
                for condition in ['rigid','unreferenced','local_at_close']:
                    for phase,i in seq.items():
                        check(abs(s['yaw_deg'][i]-s['yaw_deg'][b])<1.e-5,'heading')
                        shift=u[i].copy();rot=w[i].copy()
                        if condition=='rigid':shift*=0;rot*=0
                        elif condition=='local_at_close':
                            # Deliberately ideal comparison, constant small translation
                            # and rotation removed at this one unloaded gauge pose.
                            shift-=u[b];rot-=w[b]
                        t=R0.T@(s['wrist_mm'][i]-[0.,0.,B['tcp_mm']['T1']]-pick+shift)
                        M=transform(R0.T@Rotation.from_rotvec(rot).as_matrix()@R0,t)
                        meta=dict(path=name,load=label,mesh=mesh,condition=condition,phase=phase,t_s=num(DT*i))
                        result=trial(shapes,M,s['jaw_mm'][i])
                        samples.append(dict(**meta,**result))
                        if phase!='closed'or mesh!='fine'or condition=='rigid':continue
                        zz=[]
                        for x,y,theta,h in product([-.36,.36],[-.36,.36],[-.4,.4],[-.04,.04]):
                            r=trial(shapes,M,s['jaw_mm'][i],x,y,theta,h)
                            zz.append(dict(**meta,**r))
                        corners+=zz
                        stats.append(dict(path=name,load=label,model=condition,closed_dx_mm=result['free_dx_mm'],
                              closed_dz_mm=result['relative_z_mm'],centred_overlap=result['overlap'],
                              centred_common_mm3=num(result['L_handle_common_mm3']+result['R_handle_common_mm3']),
                              corners=len(zz),overlap_cases=sum(z['overlap']for z in zz),
                              min_clear_mm=min(min(z['L_handle_gap_mm'],z['R_handle_gap_mm'],z['cover_gap_mm'])for z in zz),
                              max_common_mm3=max(z['L_handle_common_mm3']+z['R_handle_common_mm3']for z in zz)))
        print(name,label,stats[-2]['centred_common_mm3'],stats[-2]['overlap_cases'],stats[-1]['overlap_cases'],flush=True)
    table('Grip/SolidCapture.csv',samples)
    table('Grip/SolidCorners.csv',corners)
    table('Grip/SolidSummary.csv',stats)
    check(len(samples)==144 and len(corners)==192,'sample count')
    check(not any(r['overlap']for r in samples if r['condition']=='rigid'),'original geometry')
    check(all(r['overlap']for r in samples if r['condition']=='unreferenced'and r['phase']=='closed'),'closed')
    check(not any(r['overlap']for r in corners if r['condition']=='local_at_close'),'registration')
    data('Grip/Capture.json',dict(states=len(samples),corner_trials=len(corners),pairwise_checks=4*(len(samples)+len(corners)),
        unloaded_pick_events=len(stats)//2,nominal=reference,positive_control=neg,
        trials=stats,method='Direct STEP solids. Arms fixed at four selected poses from end of capture to the last unloaded instant. Tool and PB3 posts referred to local tray. Side shift, yaw, shim corners checked separately only at closure. Both meshes for centered trials. Drive six-plate free compliance as in Structure. Same pose can recur. No physical test.',
        limits='Only T12 against PB3 and PB2L. PB3 fixed at its intended pre-pick pose. A nonzero common volume implies the stationary geometry cannot reach the imposed free closure unchanged. Workpiece sliding, contact reactions, jaw compliance and stand displacement could alter it. Perfect local reference is only an ideal control. No pressure, jam, attachment or success inferred.',
        sources=src))
if __name__=='__main__':main()
