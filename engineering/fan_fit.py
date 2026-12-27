"""Q1-C. Sensitivity to shifted M8 axes and MC-5, seated and axial release.

Separate scenarios. The supplier owns the unknown terms, which are not
assumed tolerances. Bodies use the nominal external envelope, no seals.
"""
import numpy as np
from .fan_step import local,build_station,nominal,contacts,fan,move,get,solid
from .wrist_parts import distance,offset,bbox,save,D
from .loom_cad import bend_solid
from a350.wrist import paths
from a350.spec import SEAM
from .assembly import carrying
from a350.kinematics import ik_vertical,vertical
from a350 import spec as s
from .geometry import props,valid
from .fan_geometry import Form

def tail(side):
    F=carrying()
    q=ik_vertical(F['6'][:3,3])
    et=paths(q,F,only={'ET'},side=side,n=10)['ET']
    p=et.p
    curves=[];last=p[0]
    for i in range(1,len(p)-1,10):
        a,b,c=p[i],p[i+5],p[i+9]
        curves.extend([(last,a),(a,b,c)])
        last=c
    curves.append((last,p[-1]))
    shape=bend_solid(curves,et.radius)
    assert valid(shape)
    return shape,props(shape)[0]/(np.pi*et.radius**2),et.bend

def across(a,base,side,port):
    app={}
    move_x=['M8-cable-main','T1-M8-tail','T2-M8-tail','M8M','T1-M8','T2-M8']
    for name,i in a.items.items():
        if i.group not in ('6','T1','L','R','T2'):continue
        sh=get(a,name)
        if name in move_x:sh=move(sh,offset(x=side))
        if name=='MC-5':sh=move(sh,offset(y=10.5-port))
        app[name]=sh
    guides=fan.guides(side,port)
    wires=base.copy()
    if side:wires['EM']=solid(guides['EM'])
    if port!=10.5:wires['AH5']=solid(guides['AH5'])
    et,lenet,ret=tail(side)
    allhits=[]
    def pair(v,w,tag):
        hits=contacts(list(v.items()),list(w.items()))
        allhits.extend([[tag,*row]for row in hits])
    def selfcheck(v,tag):
        left=v.copy()
        while left:
            n,y=left.popitem()
            pair({n:y},left,tag)
    active={n:app[n] for n in move_x[:1]+['M8M','MC-5']}
    keep={n:x for n,x in app.items() if a.items[n].group=='6' and n not in active}
    pair(active,keep,'robot')
    selfcheck(active,'robot')
    pair(wires,{**active,**keep},'wrist')
    for tool in ('T1','T2'):
        gr={'T1','L','R'} if tool=='T1'else{'T2'}
        carried={n:x for n,x in app.items() if a.items[n].group in gr}
        probe={n:carried[n]for n in [tool+'-M8',tool+'-M8-tail']}
        if tool=='T1':probe['ET']=et
        pair(probe,{n:x for n,x in carried.items()if n not in probe},tool)
        selfcheck(probe,tool)
        rack={}
        for k,i in a.items.items():
            if k.startswith(tool+'-') and i.group=='0':
                rack[k]=move(get(a,k),np.linalg.inv(vertical(s.DOCKS[tool])))
        assert rack
        pair(probe,rack,tool+' dock')
        carried.update(probe)
        # All changed items against opposite side only. No false positives
        # from normal stop faces or coaxial sleeves on existing hardware.
        for step in (0.,.5,2.,5.,10.,16.):
            T=offset(y=step)
            tag=tool+' +'+str(step)
            pair({**wires,**active},{k:move(x,T)for k,x in {**carried,**rack}.items()},tag)
            pair(keep,{k:move(x,T)for k,x in probe.items()},tag)
    result=[side,port,*[round(distance(app['M01'],app[v]),4)for v in ('M8M','MC-5')],
            round(distance(app['MC-4'],app['MC-5']),4),
            round(distance(app['M8-cable-main'],app['T1-M8-tail']),4),
            round(distance(wires['EM'],et),4),
            *[round(Form(guides[n]).measure(),4)for n in ('EM','AH5')],
            round(lenet,4),round(ret,4),len(allhits)]
    return result,allhits

def main():
    a=nominal(build_station())
    base={n:item for n,item,_ in local()}
    out=[];hits=[]
    for side in (0.,-10.,10.):
        for port in (10.5,5.):
            row,clash=across(a,base,side,port)
            print(row,clash[:3],flush=True)
            out.append(row)
            hits.extend([[side,port,*h]for h in clash])
    save('Offsets','横移X 5口退距 SIP到M8 SIP到MC5 MC4到MC5 两尾壳 EM到ET EM自由长 AH5自由长 ET自由长 ET弯曲R 交叠对次',out)
    save('OffsetHits','横移X 5口退距 机构与退离mm 物体A 物体B mm3',hits)
    assert out[0][-1]==0
if __name__=='__main__':main()
