"""Feed the nominal six Drive plate deformations into pocket and dock geometry.
This is a sensitivity calculation conditional on successful grip and static
loads at transfer. It is not a compensation table or a controller command.
"""
from .final_flex import *
from .final_tolerance import fk,BOTTOM,CENTER,CARRIED,NESTS,screen,seat

def map_pose(f,s,name,label,level):
    # Separately accumulate rotations at the TCP, for the bottom datum,
    # for tool exchange and for transport of a placement offset.
    _,_,_,u=calculate(f,s,name,label,level)
    w=np.zeros_like(u)
    for i,k in enumerate(PLATES):
        d=meshdata(k,level)
        W=shift(f['W'][:,i],np.array(d['load_origin_mm']),np.array(d['body_origin_mm']))
        local=W@np.array(d['C'])[3:6].T
        w+=np.einsum('tij,tj->ti',f['R'][:,i],local)
    check(peak(w)<.02,'small rotations')
    return u,w

def run(name,label,level):
    s=path(name)
    with np.load(saved(name,label))as f:
        check(str(f['partition'])==filehash(IN/'Partitions.json')and str(f['source'])==B['paths'][name]['sha256'],'stale')
        u,w=map_pose(f,s,name,label,level)
    docks=[];drops=[];offsets=[]
    for i in np.where(np.diff(s['state'])!=0)[0]+1:
        state=s['state'][i-1:i+1]
        if min(state)!=0:continue
        tool='T'+str(max(state))
        for j,st in zip([i-1,i],state):
            distance=B['tcp_mm'][tool]-B['seam_mm']if st else 0.
            seam=u[j]+np.cross(w[j],[0,0,distance])
            alt=s['wrist_mm'][j,2]-B['sockets_mm'][tool][2]
            docks.append(dict(path=name,setup=label,mesh=level,tool=tool,mode='dock'if state[0]==0 else 'return',
                   state='with_tool'if st else 'bare',side='after'if j==i else 'before',
                   t_s=num(DT*j),nominal_gap_mm=num(alt),dx_mm=num(seam[0]),dy_mm=num(seam[1]),
                   dz_mm=num(seam[2]),xy_mm=num(np.linalg.norm(seam[:2])),
                   free_gap_mm=num(alt+seam[2]),tilt_deg=num(np.degrees(np.linalg.norm(w[j,:2])))))
    for tool,state in [('T1',3),('T2',4)]:
        rng=np.where(s['state']==state)[0]
        if not len(rng):continue
        ip,io=int(rng[0]),int(rng[-1])
        nest=seat('C6',tool)
        width,height,rad=NESTS[nest][0]
        check(s['state'][ip-1]==s['state'][io+1]==state-2,'transfer states')
        pickP,RP=fk(s['q'][ip-1:ip],tool)
        outP,RO=fk(s['q'][io:io+1],tool)
        check(abs(s['yaw_deg'][io])<1.e-8,'drop orientation')
        for phase,k,unloaded in [('pickup',ip,ip-1),('delivery',io,io+1)]:
            check(peak(s['wrist_mm'][k]-s['wrist_mm'][unloaded])<.001,'no step between samples')
            offsets.append(dict(path=name,setup=label,mesh=level,tool=tool,phase=phase,
               time_s=num(k*DT),loaded_xy_mm=num(np.linalg.norm(u[k,:2])),
               unloaded_xy_mm=num(np.linalg.norm(u[unloaded,:2])),
               difference_xy_mm=num(np.linalg.norm(u[k,:2]-u[unloaded,:2])),
               difference_3d_mm=num(np.linalg.norm(u[k]-u[unloaded])),
               difference_z_mm=num(u[k,2]-u[unloaded,2]),
               difference_rotation_deg=num(np.degrees(np.linalg.norm(w[k]-w[unloaded])))))
        for model in ['rigid','centered_on_tool','fixed_from_pick','empty_site_reference']:
            E=np.eye(3);bias=np.zeros(3)
            if model=='centered_on_tool':
                bias=u[io];E=Rotation.from_rotvec(w[io]).as_matrix()
            elif model=='fixed_from_pick':
                A=Rotation.from_rotvec(w[ip-1]).as_matrix()@RP[0]
                Z=Rotation.from_rotvec(w[io]).as_matrix()@RO[0]
                bias=u[io]-Z@A.T@u[ip-1]
                E=Z@A.T@RP[0]
            elif model=='empty_site_reference':
                # Optimistic lower-complexity comparison. Assume perfect
                # per-pose translation and angle calibration without load.
                bias=u[io]-u[io+1]
                E=Rotation.from_rotvec(w[io]-w[io+1]).as_matrix()
            bottom=np.array([0.,0.,BOTTOM[tool]])
            v=outP[0]+bias-CENTER[tool]+E@bottom-bottom
            yaw=math.degrees(math.atan2(E[1,0],E[0,0]))
            y=tuple(map(float,v[:2]))+(yaw,)
            nominal=screen(nest,y)
            worst=screen(nest,y,CARRIED)
            tilt_height=(width/2-rad)*abs(E[2,0])+(height/2-rad)*abs(E[2,1])+rad*math.hypot(E[2,0],E[2,1])
            drops.append(dict(path=name,setup=label,mesh=level,tool=tool,nest=nest,scenario=model,
                dx_mm=num(v[0]),dy_mm=num(v[1]),heading_deg=num(yaw),z_center_mm=num(v[2]),
                z_min_mm=num(v[2]-tilt_height),z_max_mm=num(v[2]+tilt_height),
                planar_without_extra_mm=nominal['minimum_mm'],with_extra_mm=worst['minimum_mm'],
                nearest=worst['nearest'],nonpositive=int(worst['minimum_mm']<=0)))
    return docks,drops,offsets

def main():
    verify()
    docks=[];drops=[];offsets=[]
    for name,label in workloads():
        for level in ('base','fine'):
            a,b,c=run(name,label,level)
            docks+=a;drops+=b;offsets+=c
    check([len(x)for x in (docks,drops,offsets)]==[80,80,40],'tally')
    for k,x in [('Seam',docks),('Delivery',drops),('LoadShift',offsets)]:table('Structure/'+k+'.csv',x)
    allcases=[]
    for lv in ('base','fine'):
        for variant in ('rigid','centered_on_tool','fixed_from_pick','empty_site_reference'):
            section=[x for x in drops if x['mesh']==lv and x['scenario']==variant]
            lowest=min(section,key=lambda t:t['with_extra_mm'])
            allcases.append(dict(mesh=lv,assumption=variant,cases=len(section),
                   nonpositive_without_extra=sum(y['planar_without_extra_mm']<=0 for y in section),
                   nonpositive_with_extra=sum(y['nonpositive']for y in section),
                   worst_path=lowest['path'],tool=lowest['tool'],min_screen_mm=lowest['with_extra_mm']))
    table('Structure/DeliverySummary.csv',allcases)
    print(allcases[4:])
    data('Structure/Calibration.json',dict(summary=allcases,
        min_free_dock_gap_mm=min(v['free_gap_mm']for v in docks if v['mesh']=='fine'and v['mode']=='dock'and v['state']=='bare'),
        max_free_bare_xy_mm=max(v['xy_mm']for v in docks if v['mesh']=='fine'and v['state']=='bare'),
        max_xy_shift_upon_loading_mm=max(v['difference_xy_mm']for v in offsets if v['mesh']=='fine'),
        max_xyz_shift_upon_loading_mm=max(v['difference_3d_mm']for v in offsets if v['mesh']=='fine'),
        scope='Six plates only. Free deformations before adding bearing, contact or stand reactions. Do not use these values as robot offsets. Mid-transition negative Z is a contact flag, not predicted penetration.',
        transfer='Rigid reference, fully recentred on tool, or work fixed relatively to the actual unloaded pick pose. Empty site reference hypothetically removes locally measured unloaded deformation at both stations. No controller changes.',
        limits='XY clearance after bottom-centre and heading projection. Corner height separately reported. Uncertain carry allowance may overlap elastic errors. Positive planar clearance cannot establish assembly, engagement, blind pickup or seating.'))
if __name__=='__main__':main()
