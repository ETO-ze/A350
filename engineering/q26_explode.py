"""Create the cartridge breakdown from the actual mating files.

Group offsets are for illustration only. All translations in RFQ coordinates.
No hoses, no flexible tails between the subassemblies. Separate OEM envelopes.
"""
import gzip,json,re
from collections import defaultdict
import numpy as np
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Compound
from .q26_exchange import PATH,fixture,export_step,write,read,read_step,sub,move,bbox,offset,silent,sha
from . import projection as lens

OUT=PATH/'Drawing'
CAP={
 'T1':['工具盘与模块','停靠桥 A','左靶滑板 B','接线组件','气爪与开关','钩指与垫片'],
 'T2':['工具盘与模块','停靠桥 A','右靶滑板 C','双柱与横梁','吸盘与接头']}
COL=['5B697A','B57E37','A82E34','206D6C','596171','916135']


def split(t,k):
    if k in {t+'-QC',t+'-M8',t+'-M8-tail','T1-5','T2-3','T2-4'}:return 1
    if k==t+'-D'or k.startswith(t+'-S'):return 2
    if k.startswith(('T11','T21',t+'-flag',t+'-bush',t+'-clamp')):return 3
    if k.startswith('AT')or k.startswith(('DSC','DSO','ET-1','ET-2','ET-3','ET-4','ET-5','ET-6','ET-7','ET-8'))or k=='ET':return 0
    if t=='T1':
        if k.startswith(('Q26','YT','YJ','YP','ET-L')):return 4
        if k in {'MH16','T1-C','T1-O','T1-A'}:return 5
        if k.startswith(('slide','hook','T13')):return 6
    else:
        if k.startswith(('T22','T23')):return 4
        if k.startswith(('pad','T2-B')):return 5
    raise ValueError(k)


def load(t):
    rows=[r for r in read(PATH/'Fit/Index.csv')[1:] if r[0]==t+'-seated']
    group=defaultdict(list)
    for (_,key,code,role,*d),sh in zip(rows,sub(read_step(PATH/'Fit'/(t+'-seated.step'),one=False)),strict=True):
        if role in {'rack','rest'}:continue
        i=split(t,key)
        if i:
            assert np.max(np.abs(bbox(sh).flatten()-np.array(d[:6],float)))<.00012
            group[i].append((key+'_'+code,move(sh,fixture(t))))
        else:group[0].append((key+'_'+code,None))
    assert set(group)==set(range(len(CAP[t])+1))
    assert len([k for k,v in group[1]if k.endswith(('_QC-T','_M8T'))])==2
    return group


def fused(parts):
    c=TopoDS_Compound();b=BRep_Builder();b.MakeCompound(c)
    for v in parts:b.Add(c,v)
    return c


def create(t):
    group=load(t)
    frame=[]
    idx=[]
    sheets=[]
    vp=np.array([.74,.41,.533]);vp/=np.linalg.norm(vp)
    ex=np.array([.0,1.,.0])-vp[1]*vp;ex/=np.linalg.norm(ex)
    previous=lens.DIRS['I']
    lens.DIRS['I']=(tuple(vp),tuple(ex))
    hi=-1.e5;right=-1.e5
    try:
        for i,c in enumerate(CAP[t],1):
            parts=group[i]
            solid=fused(u for key,u in parts)
            bounds=bbox(solid)
            view=lens.hlr(solid,'I')
            box=np.array(view['bounds'])
            shift=0. if i==1 else np.ceil(10*max(hi+12.-bounds[0,1],(right+14.-box[0,0])/ex[1]))/10.
            hi=bounds[1,1]+shift
            right=box[1,0]+shift*ex[1]
            view.pop('h')
            view.update(index=i,name=c,shift_y=shift,px=shift*ex[1],count=len(parts))
            sheets.append(view)
            for name,part in parts:
                label=f'{i:02d}-'+name
                frame.append((label,move(part,offset(y=shift)),COL[i-1]))
                idx.append([t,i,c,name,shift,label])
            print(t,i,len(parts),shift,flush=True)
    finally:
        lens.DIRS['I']=previous
    for name,_ in group[0]:idx.append([t,'-','挠性件省略',name,'',''])
    f=OUT/('Separated-'+t+'.step')
    exported=export_step(frame,f,adaptive=True)
    for (key,v,_),body in zip(frame,sub(read_step(f,one=False)),strict=True):
        assert np.max(np.abs(bbox(v)-bbox(body)))<.00012,key
    return idx,dict(file=f.name,hash=sha(f),count=len(frame),omitted=len(group[0]),views=sheets)


def diagrams():
    views=json.loads(gzip.decompress((OUT/'Separated.json.gz').read_bytes()))
    for t,d in views.items():
        assert d['hash']==sha(OUT/d['file'])
        assert [v['name']for v in d['views']]==CAP[t]
    return views


def run():
    silent()
    views={}
    entries=[]
    for key in CAP:
        ix,v=create(key)
        entries.extend(ix);views[key]=v
    write(OUT/'Separated.csv','tool item title installed RFQ_delta_Y displayed'.split(),entries)
    (OUT/'Separated.json.gz').write_bytes(gzip.compress(json.dumps(views,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
    assert set(diagrams())==set(CAP)

if __name__=='__main__':run()
