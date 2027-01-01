"""Break rigid links at the six plate interfaces without changing the inertias."""
from .final_source import complete,mounted,fitted,item
from .final_model import *
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp

PLATES=['A11','A21','A31','A42','A52','A61']

def section(i,code,label,center):
    """Proximal hardware, distributed plate with fittings, or carried mass.

    Small accessories on a link are grouped by the axial station of the COM.
    The three inertias, reduced back to the joint frame, must be identical to
    the original link. Actuator outputs are on the next link.
    """
    x,y,z=center*1000.
    if label==code:return 'plate'
    if i==1:
        if label.startswith(('J2S','M2','A11.')):return 'head'
        return 'plate'if z>130. else 'foot'
    if i==2:return 'foot'if y<25. else 'head'if y>165. else 'plate'
    if i==3:return 'foot'if y<20. else 'head'if y>54. else 'plate'
    if i==4:return 'foot'if y<145. else 'head'if y>175. else 'plate'
    if i==5:return 'foot'if y<15. else 'head'if y>25. else 'plate'
    return 'foot'if y<88. else 'head'if y>100. else 'plate'

def generate():
    verify()
    A=mounted(fitted(),complete()[0])
    out={}
    for i,code in enumerate(PLATES,1):
        parts={p:[]for p in ('foot','plate','head')}
        keys={p:[]for p in parts}
        for n,o in A.items.items():
            if o.group!=str(i):continue
            V,c,_,m=o.part.data
            g=GProp_GProps();BRepGProp.VolumeProperties_s(o.part.solid,g)
            M=g.MatrixOfInertia()
            I=np.array([[M.Value(a+1,b+1)for b in range(3)]for a in range(3)])*m/(V*1.e6)
            R=o.T[:3,:3]
            center=(R@c+o.T[:3,3])*.001
            key=section(i,code,n,center)
            parts[key].append(dict(kg=m,com_m=center,inertia_kgm2=R@I@R.T))
            keys[key].append(n)
        groups={k:item(combine(v))for k,v in parts.items()}
        for a,b in zip(combine(groups.values()),comp(B['links'][str(i)])):
            check(peak(a-b)<2.e-10,code,a,b)
        out[code]=dict(frame=i,pose=A.items[code].T[:3],groups=groups,members=keys)
        print(code,[round(v['kg'],5)for v in groups.values()],flush=True)
    data('Inputs/Partitions.json',dict(plates=out,base=filehash(IN/'Bodies.json'),
         comments='Accessories grouped by station. Each three-way partition exactly preserves total mass, COM and inertia. Load distribution within each station is an approximation.'))

if __name__=='__main__':generate()
