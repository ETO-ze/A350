"""Restore the displacement fields on a separate workstation in Gmsh.

Reassemble the internal force directly from quadrature, then write and
read back straight-sided, quadratic tetrahedra and six named data views.
"""
import hashlib
import json
import zipfile
import gmsh
import numpy as np
from PIL import Image
from .assist_bend import (D,CACHE,SEATS,LAM,MU,bore,pin,weighted_vm,read,n,
                          save,shapes,stress,forces,MESHES)
from .c6_structure import gradient,QUAD,TRIS,EDGES

RESULT=CACHE/'fields'
FIG=D.parents[1]/'build/blender/S48'
# Common scale, 0...40 MPa. Anything above the last swatch is clipped
# in print only. The numeric fields always retain the local extremes.
LUT=['112E50','245C87','258B9B','47B49A','B3DA86','FFE780','FFAD52','EF6745','B92742']
LEVEL=40.


def recover(g,ids,v,u):
    """Internal forces, independent of the packed stiffness matrix."""
    q=u[ids].transpose(0,2,1)
    result=np.zeros_like(u)
    for w in QUAD:
        B=gradient(g,w)
        h=q@B
        s=MU*(h+h.transpose(0,2,1))+LAM*np.trace(h,axis1=1,axis2=2)[:,None,None]*np.eye(3)
        val=(B@s)*(.25*v[:,None,None])
        np.add.at(result,ids.ravel(),val.reshape(-1,3))
    return result


def emit(file,xyz,cells,views):
    with file.open('w',encoding='ascii',newline='\n') as fp:
        fp.write(f'$MeshFormat\n2.2 0 8\n$EndMeshFormat\n$Nodes\n{len(xyz)}\n')
        np.savetxt(fp,np.c_[np.arange(1,len(xyz)+1),xyz],fmt='%d %.15g %.15g %.15g')
        fp.write(f'$EndNodes\n$Elements\n{len(cells)}\n')
        np.savetxt(fp,np.c_[np.arange(1,len(cells)+1),cells+1],fmt='%d 11 2 1 1'+' %d'*10)
        fp.write('$EndElements\n')
        for key,(kind,m) in views.items():
            a=m.reshape(len(m),-1)
            fp.write(f'\u0024{kind}\n1\n"{key}"\n1\n0\n3\n0\n{a.shape[1]}\n{len(a)}\n')
            np.savetxt(fp,np.c_[np.arange(1,len(a)+1),a],fmt='%d'+' %.15g'*a.shape[1])
            fp.write(f'$End{kind}\n')


def check(file,xyz,cells,views):
    gmsh.clear()
    gmsh.open(str(file))
    im=gmsh.model.mesh
    nodes,x,_=im.getNodes()
    assert np.array_equal(np.sort(nodes),np.arange(1,len(xyz)+1))
    assert np.max(abs(x.reshape(-1,3)-xyz[nodes-1]))<1.e-10
    el,con=im.getElementsByType(11)
    assert np.array_equal(np.sort(el),np.arange(1,len(cells)+1))
    assert np.array_equal(con.reshape(-1,10)-1,cells[el-1])
    assert len(gmsh.view.getTags())==len(views)
    seen=set()
    maximum=0.
    for tag in gmsh.view.getTags():
        key=gmsh.view.option.getString(tag,'Name')
        assert key not in seen
        seen.add(key)
        kind,m=views[key]
        typ,ids,values,time,count=gmsh.view.getModelData(tag,0)
        assert typ==kind and time==0 and count==(3 if m.ndim==2 else 1)
        assert np.array_equal(np.sort(ids),np.arange(1,len(m)+1))
        err=np.max(abs(np.array(values).ravel()-m[ids-1].ravel()))
        maximum=max(maximum,err)
    assert maximum<1.e-9
    return n(maximum,15)


def plot(file,p,t,data,look):
    """Orthographic surface plot with a true per-pixel depth buffer."""
    tr=t[:,TRIS].reshape(-1,3)
    _,ind,cnt=np.unique(np.sort(tr,axis=1),axis=0,return_index=True,return_counts=True)
    ii=ind[cnt==1]
    tri=tr[ii]
    norm=lambda a:a/np.linalg.norm(a)
    z=norm(np.array(look))
    x=norm(np.cross([0.,0.,1.],z))
    y=np.cross(x,z)
    proj=p@np.column_stack([x,y,z])
    lo=proj[:,:2].min(axis=0)
    aspect=np.ptp(proj[:,:2],axis=0)
    ratio=2800/max(aspect)
    proj[:,:2]=(proj[:,:2]-lo)*ratio+18
    w,h=np.ceil(aspect*ratio+36).astype(int)
    depth=np.full((h,w),-1.e10)
    canvas=np.full((h,w,3),255,'u1')
    lut=np.array([list(bytes.fromhex(a))for a in LUT])
    rgb=np.array([np.interp(data[ii//4],np.linspace(0.,LEVEL,len(lut)),q)for q in lut.T]).T
    boundary=proj[tri]
    normals=np.cross(boundary[:,1]-boundary[:,0],boundary[:,2]-boundary[:,0])
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    normals*=np.sign(normals[:,2,None])
    # Small shaded relief preserves the bore and fillet boundaries.
    light=np.clip(normals@norm(np.array([-.35,-.65,.8])),0.,1.)
    rgb=(rgb*(.82+.18*light[:,None])).astype('u1')
    for (a,b,c),color in zip(boundary,rgb):
        m=b-a
        k=c-a
        den=m[0]*k[1]-m[1]*k[0]
        if abs(den)<1.e-7:continue
        xs,ys=np.ceil(np.minimum(np.minimum(a,b),c)[:2]).astype(int)
        xe,ye=np.floor(np.maximum(np.maximum(a,b),c)[:2]).astype(int)+1
        if xs>=xe or ys>=ye:continue
        dx=np.arange(xs,xe)-a[0]
        dy=np.arange(ys,ye)[:,None]-a[1]
        u=(dx*k[1]-dy*k[0])/den
        v=(dy*m[0]-dx*m[1])/den
        new=a[2]+u*m[2]+v*k[2]
        dst=depth[ys:ye,xs:xe]
        mask=(u>=-1.e-8)&(v>=-1.e-8)&(u+v<=1.00000001)&(new>dst)
        dst[mask]=new[mask]
        canvas[ys:ye,xs:xe][mask]=color
    Image.fromarray(canvas).resize((w//2,h//2),Image.Resampling.LANCZOS).save(file)


def one(tag,how):
    name='S48-'+tag+'-'+how
    a=np.load(CACHE/(name+'.npz'),allow_pickle=False)
    p,t,v,u=a['p'],a['t'],a['v'],a['u']
    X,ids,_,g=shapes(p,t)
    assert np.array_equal(X,a['X'])
    case=next(row for row in read(D/'BendCases.csv') if row['piece']=='S48-'+tag and
              float(row['h'])==MESHES[-1] and row['support']==how and float(row['deg'])==39.)
    ref=next(row for row in read(D/'Bend.csv') if row['piece']=='S48-'+tag and
             float(row['h'])==MESHES[-1] and row['support']==how)
    f,pivot,nwall=bore(X,SEATS[tag])
    angles,loads=forces(tag)
    assert abs(np.degrees(angles[0])-39.)<1.e-7 and np.max(abs(a['frame']-loads[0]))<1.e-8
    fixed=pin(X,SEATS[tag][0],how)[::3]//3
    held=np.zeros(len(X),bool)
    held[fixed]=True
    assert np.max(abs(u[held]))==0.
    P=(a['frame']@f).reshape(-1,3)
    reaction=recover(g,ids,v,u)-P
    residual=np.linalg.norm(reaction[~held])
    assert residual<1.e-6
    reaction[~held]=0.
    tot=reaction+P
    balance=np.linalg.norm(tot.sum(0))
    moment=np.linalg.norm(np.cross(X-pivot,tot).sum(0))
    assert balance<1.e-6 and moment<1.e-5
    tip=f@u.ravel()
    vm=stress(g,ids,LAM,MU,u.ravel()).max(1)
    values=dict(FU_N=a['frame'][0],FV_N=a['frame'][1],tipU_mm=tip[0],tipV_mm=tip[1],
                tip_norm_mm=np.linalg.norm(tip),vm99_MPa=weighted_vm(vm,v),
                vm_peak_MPa=vm.max(),energy_mJ=.5*(P*u).sum())
    assert max(abs(float(case[k])-val)for k,val in values.items())<1.e-7
    assert np.max(vm-a['vm'])<1.e-7 and abs(float(ref['vm99_bound_MPa'])-weighted_vm(a['vm'],v))<1.e-7
    cells=ids[:,[0,1,2,3,4,7,5,6,9,8]]
    local=gmsh.model.mesh.getElementProperties(11)[4].reshape(-1,3)
    assert np.max(abs(X[cells]-(p[t[:,0:1]]+local@(p[t[:,1:]]-p[t[:,:1]]))))<1.e-10
    views={'VM_39_MPa':('ElementData',vm),'Displacement_mm':('NodeData',u),
           'Force_N':('NodeData',P),'Constrained_xyz':('NodeData',held.astype('f8')),
           'Reaction_N':('NodeData',reaction),'VM_bound_MPa':('ElementData',a['vm'])}
    target=RESULT/(name+'.msh')
    emit(target,X,cells,views)
    error=check(target,X,cells,views)
    if how=='pads':
        plot(FIG/('Stress-'+tag+'.png'),p,t,vm,(.95,-1.1,.86) if tag=='L'else(-.68,-1.25,1.05))
    return dict(file=target.name,sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                cells=len(t),nodes=len(X),fixed=len(fixed),bore=nwall,pivot=pivot.tolist(),
                deg=39.,**{k:n(val) for k,val in values.items()},residual_N=n(residual,12),
                balance_N=n(balance,12),moment_Nmm=n(moment,12),read_error=error,views=list(views))


NOTE="""A350    /    S48    /    两支座局部静力场    /    mm · N · MPa

用 Gmsh 打开其中一份 .msh，左侧 Post-processing 每次只勾选一项。
S48-L 为下座，S48-U 为上座。face 固定整个底面，pads 仅固定螺钉
中心距小于 4.75 mm 的底面节点。两种均为理想固支。不要叠加两者。
网格坐标为单件图 U / V / N，本地正 N 指向外侧。位移图若放大需标明倍率。

39.0° 取自 Travel.csv 第一行的力上界。球心距支座外表面 8.5 mm。
VM_39_MPa        各单元 4 个积分点等效应力最大值，非节点外推值
Displacement_mm  各节点位移分量（球心在网格外，见 Fields.json）
Force_N          孔壁等效节点力，满足球心处合力及力矩
Constrained_xyz  1 表示三个平移自由度均固定
Reaction_N       独立从积分点应力重建的支反力，约束外清零
VM_bound_MPa     以两单位响应范数和最大合力计算的方向无关上界

10 节点直边四面体，名义网格 1.75 mm。理想均质各向同性小变形弹性。
E = 72000 MPa，ν = 0.33。Fields.json 记录单位、球心、合力、读回误差。
原始点位由 STEP 划分。三档网格和中间角度见同版 Bend.csv、BendCases.csv。
仅估计支座本身柔度。未解接触、紧固件、预紧、滑移、撞挡、疲劳和整机。
峰值受孔壁加载分配和约束尖角影响。不得据此指定拧紧力矩、额定载荷或带压试验。
格式说明 https://gmsh.info/doc/texinfo/gmsh.html#MSH-file-format
"""


def main():
    RESULT.mkdir(parents=True,exist_ok=True)
    FIG.mkdir(parents=True,exist_ok=True)
    gmsh.initialize()
    gmsh.option.setNumber('General.Terminal',0)
    try:
        data=[]
        for tag in 'LU':
            for mode in ('face','pads'):
                row=one(tag,mode)
                print(row['file'],row['read_error'],row['residual_N'],flush=True)
                data.append(row)
    finally:gmsh.finalize()
    save('Fields',dict(format='MSH 2.2 ASCII',gmsh=gmsh.__version__,axes='U V N / mm',
                       cases=data,checked_views=sum(len(k['views'])for k in data)))
    archive=D/'S48-Fields.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as pack:
        for row in data:
            key=row['file']
            pack.writestr(key,(RESULT/key).read_bytes())
        pack.writestr('Fields.json',(D/'Fields.json').read_bytes())
        pack.writestr('README.txt',NOTE.encode('utf-8-sig'))
    with zipfile.ZipFile(archive)as pack:
        assert pack.testzip()is None
        for row in data:
            assert hashlib.sha256(pack.read(row['file'])).hexdigest()==row['sha256']
    print(archive.name,archive.stat().st_size)


if __name__=='__main__':main()
