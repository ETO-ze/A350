"""Verify what '350 mm' can and cannot mean, with the production IK and
a separate FK. This is a bare kinematic section, not a collision envelope.
"""
from .final_tolerance import fk
from .final_model import *
from a350.kinematics import ik_vertical

def main():
    verify()
    check(B['offset_mm'][1:3]==[[0.,0.,194.],[0.,210.,0.]]and B['offset_mm'][4]==[0.,200.,0.],'arm links')
    # Restrict the branch at the elbow before the straight arm can be reached.
    A=210.;F=200.;H=194.;R=350.
    D2=A*A+F*F+2*A*F*math.cos(math.radians(LIM[2,1]))
    z_cap=H+math.sqrt(D2-R*R)
    top_radius=math.sqrt(D2-(438.-H)**2)
    def solve(r,z,t=0.):
        x=r*math.sin(math.radians(t));y=r*math.cos(math.radians(t))
        try:return np.deg2rad(ik_vertical((x,y,z)))
        except ValueError:return None
    check(solve(R,z_cap-.0001)is not None and solve(R,z_cap+.0001)is None and
          solve(top_radius-.0001,438)is not None and solve(top_radius+.0001,438)is None,'edges')
    a=[];p=[];rows=[]
    for z in range(265,439):
        keep=[]
        for r in range(1,351):
            q=solve(r,z)
            if q is not None:keep.append(r);a.append(q);p.append([0.,r,z])
        check(keep and keep==list(range(min(keep),max(keep)+1)),'disconnected',z)
        rows.append(dict(wrist_z_mm=z,min_radius_lattice_mm=min(keep),max_radius_lattice_mm=max(keep),
                         reachable_radii=len(keep),at_R350=int(350 in keep),J3_upper_bound_mm=num(min(350.,math.sqrt(D2-(z-H)**2)))))
    angles=[];ext_trials=0;ext_pass=0
    for z in (265,303,304,316,326,372,438):
        az=[]
        for t in range(-180,180):
            q=solve(R,z,t);ext_trials+=1
            if q is None:continue
            ext_pass+=1;az.append(t);a.append(q)
            p.append([R*math.sin(math.radians(t)),R*math.cos(math.radians(t)),z])
        check(az==([]if z>z_cap else list(range(-121,122))),'heading',z)
        angles.append(dict(wrist_z_mm=z,T1_tcp_z_mm=z-B['tcp_mm']['T1'],T2_tcp_z_mm=z-B['tcp_mm']['T2'],
                         samples=360,reachable=len(az),min_deg=min(az,default=''),max_deg=max(az,default='')))
    v,M=fk(np.asarray(a),'none')
    err=peak(v+[0.,0.,B['seam_mm']]-np.asarray(p))
    rotation=peak(M-np.eye(3))
    check(err<1.e-8 and rotation<1.e-10,'round trip',err,rotation)
    s=path('R350');w=s['wrist_mm'];rho=np.linalg.norm(w[:,:2],axis=1)
    outside=np.isclose(rho,350.,atol=1.e-7,rtol=0.)
    az=np.degrees(np.arctan2(w[outside,0],w[outside,1]))
    check(peak(az+36.86989764584402)<1.e-5 and max(rho)<350.000001,'actual test location')
    results=dict(radius_mm=R,arm_mm=[A,F],shoulder_mm=H,J3_limit_deg=LIM[2,1],
        kinematic_ceiling_at_R350_mm=num(z_cap),radius_at_wrist438_mm=num(top_radius),
        vertical_lattice_trials=174*350,azimuth_trials=ext_trials,azimuth_reachable=ext_pass,
        vertical_lattice_solutions=len(a)-ext_pass,fk_crosschecks=len(a),max_coord_error_mm=err,
        max_rotation_entry_error=rotation,actual=dict(outer_samples=int(outside.sum()),azimuth_deg=num(az[0]),
        wrist_z_min_mm=num(w[outside,2].min()),wrist_z_max_mm=num(w[outside,2].max())),
        method='Production zero-roll IK with fixed world heading and joint limits. At azimuth 0, integer radii 1..350 and heights 265..438, plus 360 azimuths at seven heights. Independent FK on every solution. No tool, power, collisions, stand or cable constraints. Positive results do not grant travel or a usable volume. R350 has one fixture only.',
        sources={k:filehash(ROOT/k)for k in ('a350/spec.py','a350/kinematics.py','engineering/final_tolerance.py','verification/Final/Inputs/R350.npz')})
    table('Dynamics/Height.csv',rows);table('Dynamics/Azimuth.csv',angles)
    data('Dynamics/Reach.json',results)
    print({k:v for k,v in results.items()if k not in ('method','sources')})
if __name__=='__main__':main()
