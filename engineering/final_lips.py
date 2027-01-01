"""T2 ZP16 envelope vs P03 flat and the ID12 sticker, at pickup.
Bound in-plane translation and yaw analytically. The rubber and seal are not
solved. Z deltas are travel that would be required for a fixed flat position.
"""
from .final_coupling import map_pose,workloads,path,saved,filehash,verify,table,data,check,num,peak,IN,OUT,ROOT,B
from .final_tolerance import fk,SIGNS,CARRIED
from .final_contacts import envelope
from a350.spec import PIECES
from a350.kinematics import rz
from a350.seating import NESTS,OBSERVED
from scipy.spatial.transform import Rotation
import numpy as np
import math

def main():
    verify()
    check(PIECES[12]==('T2',12.,0.,15.,26.)and 'guide(x,y,52,64,3,0,15,12)'in(ROOT/'engineering/targets.py').read_text(encoding='utf-8'),'sticker')
    check(NESTS['W12'][0]==(64.,52.,3.)and peak(envelope('P03')-[[-32,-26,-1.6],[32,26,0]])<1.e-6,'blank')
    sticker=np.array([0.,15.]);half=8.;radius=8.
    records=[]
    for name,label in workloads():
        s=path(name);pre=np.flatnonzero(s['state']==4)
        if not len(pre):continue
        i=int(pre[0])-1;goal=np.array(B['paths'][name]['pick']['T2']);R0=rz(-s['yaw_deg'][i])[:3,:3]
        check(s['state'][i]==2,'mounted')
        with np.load(saved(name,label))as f:
            check(str(f['partition'])==filehash(IN/'Partitions.json')and str(f['source'])==B['paths'][name]['sha256'],'stale')
            for mesh in ['base','fine']:
                u,w=map_pose(f,s,name,label,mesh)
                for condition in ['rigid','unreferenced']:
                    for deg in ([0.]if condition=='rigid'else [0.,.01,.02]):
                        qs=s['q'][i]+np.deg2rad(deg*(SIGNS if deg else SIGNS[:1]))
                        tcp,R=fk(qs,'T2')
                        if not deg:check(peak(tcp-goal)<1.e-6 and peak(R-R0)<1.e-6,'nominal')
                        if condition=='unreferenced':
                            tcp+=u[i]
                            R=Rotation.from_rotvec(w[i]).as_matrix()@R
                        tip=(tcp-goal)@R0
                        tilt=R0.T@R
                        for k,sgn in enumerate([-1.,1.],1):
                            pad=envelope('pad-'+str(k))
                            check(abs((pad[0,0]+pad[1,0])*.5-15*sgn)<1.e-7 and
                                  abs(pad[1,1]-B['tcp_mm']['T2'])<1.e-7 and pad[1,2]==radius,'pad')
                            centres=tip+tilt[:,:,0]*15*sgn
                            dz=radius*np.linalg.norm(tilt[:,2,:2],axis=1)
                            # Bounding circle of the projected lip. By triangle
                            # inequality, yaw can translate the centre by at
                            # most 2*r*sin(angle/2) in the frame of the sheet.
                            for tag,(d,psi) in [('exact',(0,0)),('observed',OBSERVED),('extra',CARRIED)]:
                                p=centres[:,:2]
                                err=math.sqrt(2)*d+2*np.linalg.norm(p,axis=1)*np.sin(np.deg2rad(psi/2))
                                edge=np.minimum(32.-abs(p[:,0]),26.-abs(p[:,1]))-radius-err
                                check(max(abs(p[:,1])+err+radius)<23.,'outside straight edges')
                                label_hi=np.maximum(np.abs(p-sticker)-half,0.)
                                label_gap=np.linalg.norm(label_hi,axis=1)-radius-err
                                records.append(dict(path=name,mesh=mesh,case=condition,residual_deg=deg,samples=len(qs),
                                  geometry=tag,side='left'if k==1 else'right',sheet_bound_mm=num(min(edge)),
                                  sticker_bound_mm=num(min(label_gap)),low_z_mm=num(min(centres[:,2]-dz)),
                                  high_z_mm=num(max(centres[:,2]+dz)),max_xy_envelope_mm=num(max(err)),
                                  max_centre_difference_mm=num(30*peak(tilt[:,2,0]))))
    check(len(records)==192,'cases',len(records))
    table('Grip/Lips.csv',records)
    d=[r for r in records if r['mesh']=='fine'and r['case']=='unreferenced'and not r['residual_deg']and r['geometry']=='extra']
    check(len(d)==8,'lips')
    result=dict(cases=len(records),radii_mm=[8,8],centres_x_mm=[-15,15],sheet_mm=[64,52,1.6],
                white_sticker_mm=[16,16],sticker_xy_mm=[0,15],minimum_sheet_mm=min(r['sheet_bound_mm']for r in d),
                minimum_sticker_mm=min(r['sticker_bound_mm']for r in d),lowest_mm=min(r['low_z_mm']for r in d),
                highest_mm=max(r['high_z_mm']for r in d),maximum_centre_gap_mm=max(r['max_centre_difference_mm']for r in d),
                method='Values above are for the unreferenced fine model at the four unloaded T2 pickup occurrences, using extra planar scatter and zero additional encoder bias. T2 cups bounded by projected 8 mm radius circles. The entire ID12 16 mm white backing is avoided. XY shift and yaw bounded by Euclidean displacement. Additional angular offsets use only signed joint corners.',
                limits='Nominal CAD envelope, ideal flat sheet with centred sticker, no tolerance in sticker location or thickness. Z below 0 is free approach into the plane without reaction. No inference about seal, suction, height settings, rubber stiffness or actual compression.',
                sources={k:filehash(ROOT/k)for k in ['engineering/targets.py','a350/spec.py','a350/seating.py','verification/Final/Inputs/Bodies.json']})
    data('Grip/Lips.json',result)
    print({k:v for k,v in result.items()if type(v)in (int,float)})
if __name__=='__main__':main()
