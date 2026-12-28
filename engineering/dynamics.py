"""Estimate nominal and inertial shaft demands using body properties from the actual solids.

Rotational inertia is evaluated about each CAD centroid. Supplier parts use a
scaled uniform envelope and a specified mass. Wire allowance and payload are
lumped. No drive losses, internal reflected rotor inertia, impacts or hose drag.
SI internally. Tool engagement transfers weight while the joints are at rest.
"""
import numpy as np
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from a350.job import Job,DT
from a350.kinematics import offset,rx,frames,ik_vertical
from a350 import spec as s
from .export import writecsv
from .station import build_station

OUT=s.ROOT/"verification"
EXTRA=[("1",.135,[0,-112,132],"回转活动段和肩轴分支"),
       ("2",.130,[-48,78,28],"肩出口至上臂，含支承套"),
       ("3",.139,[-35,49,42],"肘部与分支线"),
       ("4",.079,[-62,153,0],"前臂与分支线"),
       ("5",.089,[-51,50,28],"腕部回转前半"),
       ("6",.118,[15,101,-21],"腕部回转后半，主盘气管与尾线"),
       ("T1",.043,[8,174,0],"夹具配件和传感线"),
       ("T2",.028,[8,184,0],"吸具配件")]
def rotate(R,v):return (R@v[...,None])[...,0]
def shift(r,m):
    return m*(np.eye(3)*(r@r)-np.outer(r,r))
def body_data(A,load_offset=24.,t1=.300,*,arm_wiring=True):
    rows={g:[] for g in ("1","2","3","4","5","6","T1","T2","loadT1","loadT2")}
    cache={}
    for i in A.items.values():
        k=i.group
        if k=="0" or k=="loadT2":continue
        if k in ("L","R"):k="T1"
        p=i.part;v,c,_,m=p.data
        if p.code not in cache:
            g=GProp_GProps();BRepGProp.VolumeProperties_s(p.solid,g)
            M=g.MatrixOfInertia()
            cache[p.code]=np.array([[M.Value(r+1,t+1)for t in range(3)] for r in range(3)])*m/(v*1e6)
        R=i.T[:3,:3]
        centre=(R@c+i.T[:3,3])*1e-3
        rows[k].append((m,centre,R@cache[p.code]@R.T))
    for k,m,r,_ in EXTRA:
        # The two tool allowances remain in the bodies when Drive
        # accounts for the six upstream harness groups separately.
        if arm_wiring or not k.isdigit():
            rows[k].append((m,np.array(r)*1e-3,np.zeros((3,3))))
    # Carrier mass comes from P01, P02, P11, P12 and bolts. The workpiece is additional.
    rows["loadT1"].append((t1,np.array([load_offset,0,-10])*1e-3,np.eye(3)*t1*.025**2))
    rows["loadT2"].append((s.PAYLOAD_KG["T2"],np.array([5,0,-1])*1e-3,np.eye(3)*.06*.016**2))
    out={}
    for k,r in rows.items():
        mass=sum(x[0] for x in r)
        cm=sum(m*c for m,c,_ in r)/mass
        inertia=sum(I+shift(c-cm,m) for m,c,I in r)
        assert np.all(np.linalg.eigvalsh(inertia)>0)
        out[k]=(mass,cm,inertia)
    return out

def grad(X,dt=DT):return np.gradient(X,dt,axis=0,edge_order=2)
def crossvec(A):
    return .5*np.column_stack((A[:,2,1]-A[:,1,2],A[:,0,2]-A[:,2,0],A[:,1,0]-A[:,0,1]))
def norm(X):return np.linalg.norm(X,axis=-1)
def dot(X,Y):return np.sum(X*Y,axis=-1)
def dynamics(A,j,*,bodies=None,output=OUT,fs=None,work=None,stride=10,trace=None):
    if bodies is None:bodies=body_data(A)
    writecsv(output/'HarnessMass.csv','frame kg X_mm Y_mm Z_mm allowance'.split(),
             [[g,m,*p,what]for g,m,p,what in EXTRA])
    N=len(j.frames)
    if fs is None:fs=np.array([frames(x.q)for x in j.frames])
    if len(fs)!=N:raise ValueError('frame count')
    coord={str(i):fs[:,i] for i in range(1,7)}
    act={str(i):np.ones((N,1)) for i in range(1,7)}
    for k in ("T1","T2"):
        coord[k]=fs[:,6]
        coord["load"+k]=fs[:,6]@offset(y=s.TCP[k])@rx(90)
        act[k]=np.array([[f.tool==k] for f in j.frames])
        act["load"+k]=np.array([[f.held==k] for f in j.frames])
    axes=[-fs[:,1,:3,2],fs[:,2,:3,0],fs[:,3,:3,0],fs[:,4,:3,1],
          fs[:,5,:3,0],fs[:,6,:3,1],fs[:,6,:3,1]]
    pts=[fs[:,i,:3,3]*1e-3 for i in range(1,7)]
    pts.append(pts[5]+axes[5]*s.SEAM*1e-3)
    T=np.zeros((7,N,3));F=np.zeros_like(T);TG=np.zeros_like(T)
    grav=np.array([0.,0.,9.80665]);energy=np.zeros(N);lift=0.
    for k,(m,c,I) in bodies.items():
        R=coord[k][:,:3,:3];p=coord[k][:,:3,3]*1e-3+R@c
        v=grad(p);acc=grad(v)
        omega=crossvec(grad(R)@R.swapaxes(1,2));alpha=grad(omega)
        Ip=R@I@R.swapaxes(1,2)
        # Angular momentum balance at the centre of mass.
        spin=rotate(Ip,alpha)+np.cross(omega,rotate(Ip,omega))
        force=m*(acc+grav)*act[k]
        energy+=(.5*m*dot(v,v)+.5*dot(omega,rotate(Ip,omega)))*act[k][:,0]
        if work is not None:
            # A latch event changes the set of coupled bodies. Count only
            # height changes *within* each contiguous coupled interval.
            mask=act[k][:,0].astype(bool)
            lift+=m*grav[2]*np.diff(p[:,2])[mask[:-1]&mask[1:]].sum()
        for b in range(int(k) if k.isdigit() else 7):
            F[b]+=force
            T[b]+=np.cross(p-pts[b],force)+spin*act[k]
            TG[b]+=np.cross(p-pts[b],grav*m)*act[k]
    # Translate the wrench from each kinematic reference to the real support.
    # For independent bearings include the whole moving group (even input hub
    # and slider). Separate motor bearing load paths require physical tests.
    report=[]
    for i,label,dist,dp,c0 in [(0,"RU85",-99.5,85.,29500.),(1,"RS03",8.5,None,None),
            (2,"RS06",27.5,None,None),(3,"RU42",122.1,41.5,8350.),
            (4,"RS00",26.1,None,None),(5,"RS05",88.,None,None),(6,"QC-11",0.,None,None)]:
        u=axes[i]
        w=T[i]-np.cross(u*dist*.001,F[i])
        mom=norm(w-u*dot(w,u)[:,None])
        af=abs(dot(F[i],u))
        rf=norm(F[i]-u*dot(F[i],u)[:,None])
        p0=rf+2000*mom/dp+.44*af if dp else None
        jmax=int(np.argmax(p0 if dp else mom))
        report.append([f"J{i+1}" if i<6 else "QC",label,dist,
          *np.round([max(mom),max(rf),max(af)],5),
          dp or "",c0 or "",round(max(p0),4) if dp else "",
          round(c0/(1.4*max(p0)),4) if dp else "",round(jmax*DT,3),j.frames[jmax].action])
    writecsv(output/"Supports.csv",
       "axis interface offset_along_axis_mm bend_Nm radial_N axial_N dp_mm C0_N P0_peak_N C0_over_scaled_1.4_P0 time_P0_or_M_s event".split(),report)
    data=[];all_tau=[];all_reaction=[]
    for i,(u,origin) in enumerate(zip(axes,pts)):
        tau=dot(T[i],u);stat=dot(TG[i],u);axial=dot(F[i],u)
        radial=norm(F[i]-u*axial[:,None])
        bend=norm(T[i]-u*tau[:,None])
        peak=max(abs(tau));t=np.argmax(abs(tau))
        rms=np.sqrt(np.mean(tau*tau))
        rating=s.REFERENCE_NM[i] if i<6 else 12.42
        data.append([f"J{i+1}" if i<6 else "QC",s.MODELS[i] if i<6 else "ATI QC-11",
              *np.round([max(abs(stat)),peak,rms,1.4*peak,rating,
                rating/(1.4*peak+1e-12),max(bend),max(radial),max(abs(axial)),t*DT],5),
                j.frames[t].action])
        if i<6:all_tau.append(tau)
        all_reaction.extend([bend,abs(axial),radial])
    writecsv(output/"Forces.csv",
       "axis module grav_peak_Nm rigid_peak_Nm time_rms_Nm scaled_1.4_Nm ref_Nm ref_over_scaled bend_peak_Nm radial_peak_N axial_peak_N peak_time_s event".split(),data)
    writecsv(output/"Mass.csv","frame kg Cx_mm Cy_mm Cz_mm Ixx_kgm2 Iyy_kgm2 Izz_kgm2".split(),
       [[k,round(m,5),*np.round(c*1000,3),*np.round(I.diagonal(),9)]for k,(m,c,I) in bodies.items()])
    q=np.radians(np.array([f.q for f in j.frames]))
    if trace is not None:
        trace.update(torque=np.stack(all_tau,axis=1),kinetic=energy,
                     gravity=np.stack([dot(TG[i],axes[i])for i in range(6)],axis=1))
    P=np.array(all_tau).T*grad(q)
    if work is not None:
        drawn=P.clip(min=0).sum(axis=1);released=-P.clip(max=0).sum(axis=1)
        plus=np.trapezoid(drawn,dx=DT);minus=np.trapezoid(released,dx=DT)
        delta_E=lift+energy[-1]-energy[0]
        work.update(samples=N,kinetic_J=energy.max(),positive_mech_W=drawn.max(),
            negative_magnitude_W=released.max(),positive_work_J=plus,negative_work_J=minus,
            delta_mech_J=delta_E,residual_J=plus-minus-delta_E)
    writecsv(output/"CycleLoads.csv",["time_s"]+[f"J{i+1}_Nm"for i in range(6)]+
        ["QC_bend_Nm","QC_axial_N","QC_radial_N","rigid_kinetic_J","positive_mech_W","negative_mech_W"],
       np.round(np.column_stack((np.arange(N)*DT,*all_tau,*all_reaction[-3:],energy,
           P.clip(min=0).sum(axis=1),-P.clip(max=0).sum(axis=1)))[::stride],6))
    print("J | gravity | rigid peak | RMS | scaled | ref | margin | bend | radial | axial")
    for row in data:print(row[0],*np.round(row[2:11],3))
    print("motion kinetic energy, J",round(max(energy),3))
    return data

def edge_case(A,*,bodies=None,output=OUT):
    if bodies is None:bodies=body_data(A)
    data=[]
    for k in ("T1","T2"):
        for h in (s.PICK[k][2]+s.TCP[k],355.):
            q=ik_vertical((0.,350.,h))
            fs=frames(q)
            pulls=np.zeros(6)
            for g,(m,r,_) in bodies.items():
                if not g.isdigit() and not g.endswith(k):continue
                G=fs[int(g)] if g.isdigit() else fs[6]
                if g.startswith("load"):G=G@offset(y=s.TCP[k])@rx(90)
                c=G[:3,:3]@r+G[:3,3]*.001
                for i in range(1,1+(int(g) if g.isdigit() else 6)):
                    axis=fs[i][:3,[-1,0,0,1,0,1][i-1]]
                    pulls[i-1]+=np.dot(axis,np.cross(c-fs[i][:3,3]*.001,[0.,0.,9.80665*m]))
            data.append([k,h,*np.round(q,4),*np.round(pulls,5)])
    writecsv(output/"Edge350.csv","tool wrist_Z_mm J1_deg J2_deg J3_deg J4_deg J5_deg J6_deg J1_Nm J2_Nm J3_Nm J4_Nm J5_Nm J6_Nm".split(),data)
    print("350 mm, J2 static",np.array([x[9] for x in data]))

if __name__=="__main__":
    A=build_station();j=Job()
    dynamics(A,j);edge_case(A)
