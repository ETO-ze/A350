"""A350 Q26.1. Stock envelopes from individual solids, grouped by release condition.

The output is a set of alternatives for a quotation, never a saw or CNC program.
Run from the project root with python -m engineering.q26_billet.
"""
import csv, math, hashlib, json
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from dataclasses import dataclass
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2,gp_Dir,gp_Pnt
from .projection import read_step,bbox,props
from .geometry import sub
from a350.spec import ROOT

FOLDER=ROOT/'fabrication/Q26'
OUT=FOLDER/'Stock'
MODES={'Drive':('D',169,330),'S48':('S',177,350),'Tools':('T',6,8)}
GATES={'试制首件':'L','配对首件':'P','试配首件':'M','待快换认可图':'Q',
       '核实原厂接口或试配':'Q','核台架后配作':'F','按母料截取':'C',
       '工装配套':'K','与 S48 成套试装':'S','实测选厚':'T','已有时复用':'R'}
LEGEND={'L':'先试一件','P':'成对复核','M':'实物试配','Q':'仅询价','F':'核实机架',
        'C':'型材原表','K':'工装配套','S':'助力肩专用','T':'实测后选厚','R':'查库存'}
ROUTES={'SLS':'SLS 打印','MJF':'MJF 打印','FDM':'FDM 打印','Duct':'线槽下料',
        'Rail':'导轨下料','Tube':'管材下料','Shim':'配磨选片'}
# Blank X,Y,thickness are parallel to the indicated local STEP axes.
# The permutation describes the three lengths only, not a machine coordinate frame.
AXES={'A54':'XZY','A62Q':'XZY','V02E':'ZXY','V03E':'ZXY','CA7':'ZXY',
      'H04':'ZXY','H05':'ZXY'}
WIDTH,HEIGHT,BORDER,KERF=2000,1250,10,4
LEAD,TAIL,BAR_CAP=10,60,1000
PALETTE=(3,4,5,6,8,10,12,15,16,18,20,22,25,28,30,32,35,40,45,50,55,60,65,70,75,80,85,90,100,110,120,125,130,135,140,150,160)

def require(flag,*args):
    if not flag:raise ValueError(args)

def read(p):
    with open(p,encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))

def dump(p,items):
    if not items:return
    with open(p,'w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(items)

def ceil(x):return math.ceil(x-1e-6)
def scale(x):return next(t for t in PALETTE if t>=x-1.e-6)
def fmt(x):return f'{x:.5f}'.rstrip('0').rstrip('.')
def qnum(x):return round(float(x),5)

@lru_cache(None)
def sizes(k,file,digest,process):
    p=ROOT/file
    require(p.suffix.lower()=='.step'and hashlib.sha256(p.read_bytes()).hexdigest()==digest,k,p)
    shape=read_step(p)
    lo,hi=bbox(shape)
    dims=tuple(qnum(v)for v in hi-lo)
    vol=round(props(shape)[0],3)
    x,y,z=dims
    if process=='Turn' or k=='CR7':
        # A41 has lobes. A transverse AABB width alone is not the turning diameter.
        start=scale(max(hi[0],hi[1],-lo[0],-lo[1])*2+2)
        center=gp_Ax2(gp_Pnt(0,0,float(lo[2])-1),gp_Dir(0,0,1))
        for od in PALETTE:
            if od<start:continue
            # Keep at least 1.0 radial. An inset of .999 avoids coincident surfaces.
            gauge=BRepPrimAPI_MakeCylinder(center,od*.5-.999,z+2).Shape()
            diff=BRepAlgoAPI_Cut(shape,gauge)
            diff.Build()
            require(diff.IsDone(),k,od)
            if not list(sub(diff.Shape())):break
        else:raise ValueError(('round stock',k))
        return ('圆棒','XYZ',od,ceil(z+2),0,dims,vol)
    axes=AXES.get(k,'XYZ')
    a,b,c=[dims['XYZ'.index(ax)]for ax in axes]
    flat=process=='Flat'
    edge=5 if max(a,b)>=500 else 2
    thick=c if flat else scale(c+(4 if max(a,b)>=500 else 2))
    return ('原厚板'if flat else'方料',axes,thick,ceil(a+2*edge),ceil(b+2*edge),dims,vol)

@dataclass(frozen=True)
class Blank:
    uid:str
    key:str
    phase:str
    material:str
    form:str
    axis:str
    t:float
    w:int
    h:int
    dims:tuple
    vol:float
    page:str
    idx:int
    def group(self):
        return self.phase,self.material,self.form,self.t
    def size(self):
        return f'Ø{fmt(self.t)} × {self.w}'if not self.h else f'{self.w} × {self.h} × {fmt(self.t)}'

def prepare(mode):
    prefix,n,q=MODES[mode]
    inv=read(FOLDER/mode/'Parts.csv')
    require(len(inv)==len({i['图号']for i in inv})==n and sum(int(i['数量'])for i in inv)==q,mode)
    groups=defaultdict(list)
    routes=[]
    for r in inv:
        k,num,p=r['图号'],int(r['数量']),r['工法']
        ph=GATES[r['条件']]
        note=LEGEND[ph]
        unit=axis=''
        dim=('','','')
        vol=''
        ref=''
        if p in ('Turn','Flat','CNC'):
            route,axis,t,w,h,dim,vol=sizes(k,r['主文件'],r['SHA256'],p)
            if route=='圆棒' and num==1 and t>40:
                route='短圆坯'
                w=max(14,ceil(dim[2]+6))
            for i in range(1,num+1):
                b=Blank(f'{prefix}-{k}-{i:02d}',k,ph,r['材料'],route,axis,t,w,h,dim,vol,r['起页'],i)
                groups[b.group()].append(b)
            unit=b.size()
            ref='Slots.csv'
        else:
            route=ROUTES[p]
            if ph=='C':ref='fabrication/Drive/Cut.csv'
            elif ph=='T':ref='量两侧后按图分配'
            else:ref='Files.csv'
        routes.append({'图号':k,'名称':r['名称'],'数量':num,'批':ph,'先决':note,'原条件':r['条件'],
                       '工法':p,'材料':r['材料'],'来源':route,'参考':ref,'图页':r['起页'],'STEP_X':dim[0],
                       'STEP_Y':dim[1],'STEP_Z':dim[2],'成品体积_mm3':vol,'料轴':axis,'单件参考_mm':unit,
                       '主文件':r['主文件'],'SHA256':r['SHA256']})
    return groups,routes

def bar(bag):
    bins=[]
    for b in sorted(bag,key=lambda x:(-x.w,x.uid)):
        fit=[(n,i)for i,(n,row)in enumerate(bins) if n+b.w+KERF+TAIL<=BAR_CAP]
        if not fit:
            bins.append([LEAD,[]])
            i=len(bins)-1
        else:i=max(fit)[1]
        n,row=bins[i]
        row.append((b,n,0,1))
        bins[i][0]+=b.w+KERF
    return [(n+TAIL,0,row)for n,row in bins]

def plate(bag):
    # A partition into guillotine strips. Minimize the rectangular stock area.
    # Preserve local axes throughout. Each subset of contiguous sorted pieces may be
    # a row. For equal or smaller row spans the dynamic program minimizes total depth.
    def nest(items):
        spans=set()
        n=len(items)
        for a in range(n):
            w=2*BORDER-KERF
            for b in items[a:]:
                w+=b.w+KERF
                if w>WIDTH:break
                spans.add(w)
        best=None
        for w in sorted(spans):
            y=[(BORDER,0)]+[(math.inf,None)]*n
            for j in range(1,n+1):
                width=2*BORDER-KERF
                high=0
                for i in reversed(range(j)):
                    width+=items[i].w+KERF
                    if width>w:break
                    high=max(high,items[i].h)
                    val=y[i][0]+high+KERF
                    if val<y[j][0]:y[j]=(val,i)
            h=y[-1][0]-KERF+BORDER
            if h>HEIGHT:continue
            score=(w*h,max(w,h),w)
            if best and best[0]<=score:continue
            cuts=[]
            j=n
            while j:
                i=y[j][1]
                cuts.append((i,j))
                j=i
            row=[]
            for k,(i,j)in enumerate(reversed(cuts),1):
                x=BORDER
                for b in items[i:j]:
                    row.append((b,x,y[i][0],k))
                    x+=b.w+KERF
            best=(score,w,h,row)
        return best
    # All delivered groups fit one made-to-size offcut per thickness.
    candidates=[]
    for key in (lambda b:(-b.h,-b.w),lambda b:(-b.w,-b.h),lambda b:(-b.h*b.w,-b.h)):
        candidate=nest(sorted(bag,key=key))
        if candidate:candidates.append(candidate)
    require(candidates,bag[0].group())
    return [min(candidates,key=lambda x:x[0])[1:]]

def plan(mode,groups):
    lots,slots=[],[]
    marks=Counter()
    for family,bag in sorted(groups.items()):
        phase,mat,form,t=family
        rod=form in ('圆棒','短圆坯')
        if form=='短圆坯':parts=[(b.w,0,[(b,0,0,1)])for b in bag]
        else:parts=(bar if rod else plate)(bag)
        for w,h,row in parts:
            marks[phase]+=1
            name=MODES[mode][0]+phase+f'{marks[phase]:02d}'
            products=Counter(b.key for b,*_ in row)
            volume=math.pi*t*t*w*.25 if rod else w*h*t
            used=sum(b.vol for b,*_ in row)
            dim=f'Ø{fmt(t)} × {w}' if rod else f'{w} × {h} × {fmt(t)}'
            lots.append({'料号':name,'批':phase,'条件':LEGEND[phase],'材料':mat,'类型':form,
                         '厚或径':t,'长度':w,'宽度':h or '','拟询价_mm':dim,'对应件数':len(row),
                         '分配':' / '.join(f'{k}×{v}'for k,v in sorted(products.items())),
                         '原料体积_cm3':round(volume/1000,3),'成品体积_cm3':round(used/1000,3),
                         '成材率_pct':round(100*used/volume,2)})
            tops={idx:max(y+b.h for b,_,y,i in row if i==idx)for idx in {i for *_,i in row}}
            for j,(b,x,y,idx)in enumerate(row,1):
                slots.append({'料号':name,'序':j,'带':idx,'图号':b.key,'件号':b.uid,'图页':b.page,
                              '料轴':b.axis,'X0':x,'X1':x+b.w,'Y0':''if rod else y,
                              'Y1':''if rod else y+b.h,'带上缘':''if rod else tops[idx],
                              '长':b.w,'宽':b.h or '','厚或径':t,'分配_mm':b.size()})
    return lots,slots

def main():
    for mode in MODES:
        folder=OUT/mode
        folder.mkdir(parents=True,exist_ok=True)
        groups,routes=prepare(mode)
        lots,slots=plan(mode,groups)
        for file,r in [('Routes',routes),('Lots',lots),('Slots',slots)]:dump(folder/(file+'.csv'),r)
        print(mode,len(routes),len(lots),len(slots),len(groups),flush=True)

if __name__=='__main__':main()
