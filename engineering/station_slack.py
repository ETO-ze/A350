"""Try reversible clear space for the ten soft-line contacts.
Model only the indicated temporary straight lengths. Downward for cabinet
tails, along the positive wrist exit at K26. The rest needs separate support.
"""
from .station_dry import *
from itertools import combinations
import math,time
from OCP.BRepExtrema import BRepExtrema_DistShapeShape


T=ROOT/'wiring'/'Wrist'
def groups():
    arm={};bottom={};opening={}
    for key,stock,_,dd,_,_,_,_,_,_,x,y,z in read(T/'StrandList.csv'):
        if abs(float(x)+56.)<1.e-5:
            arm['02/'+key]=list(map(float,(x,y,z,dd)));opening['02/'+key]='K26'
    for key,code,x,y,u,v,d,*_ in read(T/'P0.csv'):
        k=('06/'if key.startswith('AH')else'08/')+key
        bottom[k]=[float(x),float(y),-126.,float(d)]
        opening[k]='P0'
    for key,_,start,_,x,y,z,*r in read(T/'Leads.csv'):
        k='08/'+key
        a=list(map(float,(x,y,z,r[6])))
        if k in bottom:assert bottom[k]==a,(bottom[k],a)
        else:
            assert start in ('V1','V2','D1','D2')
            bottom[k]=a;opening[k]='V'if start in ('V1','V2')else start
    assert len(arm)==8 and len(bottom)==26 and FIVE<=set(bottom)
    return arm,bottom,opening
def cylinder(pt,normal,r,L):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*pt),gp_Dir(*normal)),r,L).Shape()
def dist(a,b):
    d=BRepExtrema_DistShapeShape(a,b)
    assert d.IsDone()
    return d.Value()
def run():
    st=time.monotonic()
    f=step();doc,nodes=model(f)
    p=Plan().schedule(list(nodes));raw=axes(nodes)
    arm,bot,places=groups()
    boxes={k:bbox(v)for k,v in nodes.items()}
    count=0;trials=[];straight=[];paths=[];clearances=[];hits=[]
    print('solids',len(nodes),'start',flush=True)
    for code,work,allfree,n,length,od,reach in [('K26',['LK','LQ'],arm,(1.,0.,0.),80.,6.5,90.),('H',['HP0','HD','HV'],bot,(0.,0.,-1.),130.,9.2,118.)]:
        free={k:cylinder(pos[:3],n,pos[3]/2,length)for k,pos in allfree.items()}
        active=use(p,p.steps[work[-1]])
        assert free.keys()<=active
        env={k:nodes[k]for k in nodes if k in active and k not in free}
        for k in free:
            # Check the initial cross-section is attached to the corresponding STEP route.
            start=allfree[k][:3]
            lo,hi=boxes[k]
            assert np.all(np.asarray(start)>=lo-.001)and np.all(np.asarray(start)<=hi+.001),(k,start,lo,hi)
            paths.append([places[k],k,*start,*n,length,allfree[k][3]])
        pairs={}
        for a,b in combinations(free,2):
            h=math.dist(allfree[a][:3],allfree[b][:3])-(allfree[a][3]+allfree[b][3])/2
            assert h>0,(a,b,h)
            pairs[a,b]=h
        print(code,'closest pair',min(pairs.items(),key=lambda x:x[1]),flush=True)
        for k,solid in free.items():
            base,top=bbox(solid)
            checked=0
            for j,z in env.items():
                lo,hi=boxes[j]
                if (lo>top+1.e-6).any()or(hi<base-1.e-6).any():continue
                vol=volume(solid,z)
                checked+=1;count+=1
                if vol:hits.append([code,k,'straight',j,vol]);print('LINE',k,j,vol,flush=True)
            gap,near=min((v,a if b==k else b)for (a,b),v in pairs.items()if k in (a,b))
            straight.append([places[k],k,near,round(gap,6),checked])
        for wi in work:
            w=p.steps[wi]
            members=use(p,w)
            for key in w.bolts:
                data=raw[key];r=p.screws[key];_,_,_,h,_,*pts=data
                axis=np.array(pts[3:]);face=np.array(pts[:3])+h*axis
                tool=cylinder(face+.01*axis,axis,od*.5,reach-.01)
                for kind,probe in ([(s,k)for s,k,*_ in probes(data)]+[('gauge',tool)]):
                    lo,hi=bbox(probe)
                    tested=0;conflicts=[]
                    for a,b in env.items():
                        if a not in members or a==key:continue
                        low,high=boxes[a]
                        if (low>hi+1.e-6).any()or(high<lo-1.e-6).any():continue
                        vol=volume(probe,b);tested+=1;count+=1
                        if vol:
                            hits.append([code,key,kind,a,vol]);conflicts.append(a);print('HARD',key,kind,a,vol,flush=True)
                    line_gaps=[]
                    for a,b in free.items():
                        d=dist(b,probe)
                        line_gaps.append((d,a))
                        if d<.00001:
                            vol=volume(probe,b)
                            if vol:
                                hits.append([code,key,kind,a,vol]);conflicts.append(a);print('SOFT',key,kind,a,vol,flush=True)
                    nearest,id=min(line_gaps)
                    trials.append([wi,r[0],r[3],kind,od if kind=='gauge'else '',reach if kind=='gauge'else '',tested,len(line_gaps),id,round(nearest,6),' '.join(conflicts)])
            print(wi,len(trials),count,len(hits),round(time.monotonic()-st,2),flush=True)
    print('nearest',sorted((v[-2],v[2],v[3],v[-3])for v in trials)[:6],flush=True)
    if hits:
        TMP.mkdir(parents=True,exist_ok=True)
        (TMP/'ShiftHits.json').write_text(json.dumps(hits,indent=1),encoding='utf8')
        raise ValueError(len(hits))
    write('Rests','位置 STEP 起X 起Y 起Z 方向X 方向Y 方向Z 暂置直线_mm OD_mm',paths)
    write('Separation','位置 STEP 最近路径 外缘间隙_mm 刚性候选',straight)
    write('Clearance','工序 袋号 位号 探针 加大圆柱直径 加大圆柱行程 刚性候选 软线数 最近路径 线至探针_mm 占道物',trials)
    result={'source':sha(f),'lines':len(paths),'independent_fasteners':len(trials)//3,'probes':len(trials),
            'active_BRep_pairs':count,'line_probe_distances':sum(v[7]for v in trials),'interference':len(hits),
            'minimum_tail_to_tool_mm':min(v[-2]for v in trials),'min_tail_separation_mm':min(v[3]for v in straight),
            'limits':'Nominal straight temporary segments only. No allowance for fastening actual tools, line deformation, unmodeled slack, gravity, hands, cut length, tolerance or supplier fittings.'}
    (OUT/'Staging.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(result)
if __name__=='__main__':run()
