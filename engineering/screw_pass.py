"""Recheck the 24 longer hanger and split-guide tool cylinders on the C6 archive."""
from .screw_list import OUT,ROOT,DR,num,sha,rows,write,indexed,xyz
from .screw_model import model,step,CUT
from .screw_guard import witness
from .geometry import bbox,sub,cyl,BRepAlgoAPI_Common,props,np
import json,math
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

def main():
    doc,nodes=model(step())
    old=indexed('wiring/Wrist/Tools.csv','钉位')
    narrow=indexed(OUT/'Places.csv','位号')
    print('loaded',len(nodes),flush=True)
    boxes={k:bbox(s)for k,s in nodes.items()}
    checks=[];cand=[];difference=[];inside=[]
    hits=rows(OUT/'Hits.csv')
    for k,r in old.items():
        loc=narrow[k]
        v=xyz(loc,'帽下X 帽下Y 帽下Z')
        assert np.linalg.norm(xyz(loc,'工具向X 工具向Y 工具向Z')-[0.,0.,-1.])<1.e-8
        x,y,z=v+[0.,0.,.8]
        assert abs(x-float(r['X']))+abs(y-float(r['Y']))<.0002,(k,v)
        probe=cyl(4.6,z-118,z,x,y)
        lo,hi=bbox(probe);affected=[]
        for name,(u,b)in boxes.items():
            if name in ('08/'+k,'08/'+k+'-face'):continue
            if np.any(np.minimum(b,hi)-np.maximum(u,lo)<1.e-6):continue
            comp=BRepAlgoAPI_Common(probe,nodes[name]);assert comp.IsDone()
            body=comp.Shape();vol=abs(props(body)[0])if any(True for _ in sub(body))else 0.
            near=BRepExtrema_DistShapeShape(probe,nodes[name]);assert near.IsDone()
            lower=0.
            if k in ('H-D1-1','H-D1-2')and name=='06/AHLOCK':
                record=witness(k,probe,nodes[name])
                inside.append([k,name,*record])
                lower=record[-1]
            if max(vol,lower)>CUT:affected.append(name)
            cand.append([k,name,round(near.Value(),7),round(vol,7),lower])
        def token(s):return ('CP01/'if s.startswith('04/')else'')+s[3:]
        def lite(names):return ' / '.join(sorted(names))
        before=set(r['接毕后遮挡'].split(' / '))if r['接毕后遮挡']else set()
        after=set(map(token,affected))
        inner={a['body']for a in hits if a['step']==loc['STEP']}
        print(k,'extra',after-before,'removed',before-after,'inner only',inner-set(affected),flush=True)
        checks.append([k,*np.round([x,y,z],6),9.2,118,lite(affected),lite(after-before),lite(before-after),lite(inner-set(affected))])
        if before!=after:difference.append(k)
    write(OUT/'HGuide.csv','位号 X Y 顶面Z 外径 长度 挡件STEP 比旧表多 比旧表少 细探柱单独检出',checks)
    write(OUT/'HPairs.csv','位号 实体STEP 最近距离_mm 交叠_mm3 内切球下界_mm3',cand)
    write(OUT/'Witness.csv','位号 实体STEP X Y Z 到工具表面_mm 到气管表面_mm 内球半径_mm 内球体积_mm3',inside)
    assert len(inside)==2 and not difference and not any(r[-1]for r in checks),difference
    print(len(checks),len(cand),difference,flush=True)
if __name__=='__main__':main()
