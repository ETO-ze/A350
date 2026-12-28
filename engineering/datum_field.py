"""P1-DQ supplement for A62Q left in place. Images are from the exported STEP."""
import json,sys,math
import numpy as np
from .screw_mesh import extract as mesh
from .screw_render import Cache,backend,camera
from .screw_model import document,silent,load,labels,ref,labelname,sha,TMP
from .screw_list import rows
from .datum_wrist import D
from .paper import *
from .b99_book import link
RPT=D/'F6-D61.pdf'
NAME='A350    /    D61    带支架测量'
def picture():
    file=D/'F6-D61.step';r=json.loads((D/'Check.json').read_bytes())
    assert sha(file)==r['local_step']['sha256']
    doc,st=document()
    silent();load(file,doc)
    label=labels(st);parts={}
    for l in label:
        key=labelname(l)
        parts[key]=st.GetShape_s(l)
    assert len(parts)==40 and set(parts)==set(r['local_step']['items']),list(parts)
    c=Cache.__new__(Cache);c.code=backend()
    c.geo={n:(i,*mesh(s))for i,(n,s)in enumerate(parts.items(),1)}
    g={n:('A91530'if n=='D61'else'CF962E'if n in ('A62Q','A61')else
            '3A5360'if n in ('A52','A54','A53')else'106389'if n in ('S1','S2','S3','S4')else
            '8B1834'if n in ('A62.01','A62.02')else '959EA0'if n.startswith(('J','M'))else
            'BAC5C7'if '.'in n else '465765')for n in parts}
    F=['A61','A62Q','A62.01','A62.02']
    G=['D61','S1','S2','S3','S4']
    specs=[
        ('Rear',F,[-.5,.65,-1.],{},[0,1,0],1420,1010),
        ('Between',[n for n in parts if n not in G],[.65,-.4,1.],{},[0,1,0],1420,1010),
        ('Open',list(g),[1,-.35,.55],{n:[0,0,36 if n=='D61'else 50]for n in G},[0,1,0],1776,1245),
        ('Metrology',list(g),[.54,-.26,1.],{},[0,1,0],1800,1392),
        ('Front',list(g),[0,0,1.],{},[0,1,0],1600,1600),
        ('Side',list(g),[1,0,.0],{},[0,1,0],1500,1180)]
    for name,l,norm,shift,up,w,h in specs:
        Q=camera(norm,up=up)
        plane=np.vstack([(c.geo[n][1]+shift.get(n,0))@Q[:2].T for n in l])
        a,b=plane.min(axis=0),plane.max(axis=0)
        size=max(b[0]-a[0],(b[1]-a[1])*w/h)
        im=c.render(w,h,{n:g[n]for n in l},Q=Q,move=shift,field=((a+b)/2,size*1.075))
        if name=='Open':assert min(c.coverage(G).values())>10
        if name=='Between':assert min(c.coverage(['A61.'+str(k).zfill(2)for k in range(1,7)]).values())>10
        if name=='Rear':assert min(c.coverage(F).values())>10
        if name=='Metrology':
            assert min(c.coverage([*G,'A62Q']).values())>10
            im.save(D/'F6-D61.png')
        im.save(TMP/('F6-'+name+'.png'))
        print(name,c.coverage([*F,*G]),flush=True)


def start(q,part,title,sub):
    q.begin(part,title,sub,'单位 mm    /    静态几何试配    /    隔离电、气并泄压，机械支承各重力轴    /    禁止带量板驱动','P1-DQ')
    link(q,13,11,45,26,1)
    link(q,365,281,407,289,q.num+1 if q.num<3 else 1)
def img(q,kind,x,y,w,h):q.img(TMP/('F6-'+kind+'.png'),x,y,w,h)
def opening(q):
    start(q,'带支架试装    /    用途','把量板装在已经就位的 A61 上','Drive 工位 F5、F6 之间的准备和 F6 之后的测量。沿用 D61 量板与临时件。按原机号、同一 A61 装夹基准追溯。')
    img(q,'Metrology',13,39,231,183)
    q.notice(13,229,231,39,'保持装夹一致','让 A62Q 留在 A61 背面。测完取下 D61 和四颗临时件，再装 Q61。若法兰移动、松动、更换或翻转，标记该批读数失效，重建独立基准并重新测量。量板只供断能、固定姿态下使用。',size=11)
    x=251;w=156
    q.band(x,39,w,'装到哪一步暂停','C6    /    F6')
    y=55
    for i,(what,s)in enumerate([
        ('先标出方向，再装两颗根部螺钉','按 A61 背面 16、17 两孔中点引出方向，标在正面可见处。先做离机预装，再固定到末轴。'),
        ('法兰六颗紧固件全部保留','装好 A61、A62Q。此时没有快换主盘、双尾线座、夹盖和随臂线束。先查螺钉沉入量及贴合面。'),
        ('试合 D61，建立测量基准','长臂 D3 在左，短臂 D2 朝 A62Q。两根定位销仍可能装反 180°，应按方向标记复核。'),
        ('测量后清点和复位','按主册记录各孔。撤掉蓝色四颗 M4×14 及量板，清除临时记号，复查 A61 状态后先装 Q61。')]):
        q.text(x,y,f'0{i+1}',13.3,R,'Mono')
        q.text(x+12,y,what,12.3,BK,'Bold')
        q.para(x+12,y+8,s,w-12,10.8,6.4,T,end=y+25)
        y+=37
    q.line(x,202,x+w,202,L)
    q.para(x,211,'图中红色为 D61，金色为 A61 和 A62Q。蓝色螺钉只在测量时用。局部 STEP 取自整机和量板，按 D61 坐标放置，保留 40 个实体。',w,10.4,6.2,T,end=233)
    for i,title in enumerate(('02    看安装次序','03    查净空与记录')):
        x1=x+80*i
        q.rect(x1,247,76,20,R if not i else BK)
        q.text(x1+38,259.2,title,12.6,WT,'Bold','C')
        link(q,x1,247,x1+76,267,i+2)
def sequence(q):
    start(q,'带支架试装    /    工序','从离机预装到测量位置','按颜色和装夹方向核对。蓝色临时件虽与主盘共用四孔，长度和用途不同。图中分离仅为识别零件。')
    for i,(kind,label,tag,s)in enumerate([
     ('Rear','01    支架根部先锁','背面','离机装 A62Q 到 A61。背面两根 M3×16，夹持 11，名义入牙 5。确认 16、17 孔方向已转到正面，再核对出线窗口。'),
     ('Between','02    法兰到末轴','正面','支承接管负载。对孔后从正面装六颗 M4×10。逐颗量实际伸出，目标 3.0 至 3.2。检查帽顶低于法兰端面。'),
     ('Open','03    量板与临时件','试装','D2 朝支架。先校两销再贴合。持稳后由 S1、S3、S2、S4 分次对角压紧。真实扭矩、材料和锁固工艺另行核定。')]):
        x=13+133*i
        img(q,kind,x,36,128,94)
        q.band(x,135,128,label,tag)
        q.para(x,151,s,128,10.7,6.3,T,end=176)
    q.band(13,184,190,'三个位置，三种螺钉','旋入长度按名义尺寸')
    q.tbl(13,195,[46,40,26,24,25,29],['位置','螺纹与长度','数量','对边','旋入','去留'],[
        ['A62Q 根部','M3×16','2','2.5','5.00','保留'],
        ['A61 与 J6','M4×10','6','3','3.10','保留'],
        ['D61 临时','M4×14','4','3','6.00','撤下']],10,10.45,em=(0,),align=(2,3,4,5))
    q.para(13,244,'临时四孔按 S1 到 S4 依次对 A61 的 13、12、11、10 号孔。临时螺钉单列，不能同正式螺钉混袋。机号、来料、工具设定及拆除复核需保留。',190,10.5,6.3,T,end=270)
    q.notice(212,184,195,38,'检查帽顶与端面之间的余量','六颗法兰螺钉的帽顶距法兰端面名义仅 0.10。实测须连同局部沉孔、头高和端面误差一起核查。D61 中窗避开这六颗，仍须为后续快换件留净空。',size=10.8)
    q.notice(212,229,195,39,'销、接收孔及测量窗口','销直径 2.992，配孔直径 3，名义单侧余量 0.004。检查销距、孔距、毛刺、温度和重复贴合。两销只供试装定位，禁止靠螺钉拉到位。',size=10.8,co=B,bg=PB)

def evidence(q):
    r=json.loads((D/'Check.json').read_bytes());stats=rows(D/'Passages.csv')
    assert len(stats)==8*19==r['stations']*r['envelopes']
    assert r['f6_instances']==253 and r['local_step']['readback'][2]==40
    assert r['bit_envelopes_min']>=3.999 and r['minimum_stem_to_plate_mm']>=.749
    start(q,'带支架试装    /    净空','支架朝 D2，D4 的测量台最高','局部坐标与 D61 主册一致。正面向右为 X6，向上为 −Z6，法向朝测头。图示不规定机械臂运动路径。')
    img(q,'Front',13,37,133,132);img(q,'Side',151,37,147,132)
    for px,py,label in [(126,103,'D1'),(108,81,'D2'),(35,103,'D3'),(108,157,'D4')]:
        q.text(px,py,label,11.5,B,'Mono','C')
    for x,y,u,v in [(126,105,126,111),(103,80,98.5,80),(35,105,35,111),(103,156,98.5,156)]:q.line(x,y,u,v,B,.28)
    q.text(79,174,'正视    /    D1 在右，D3 在左',10.3,T,'Bold','C')
    q.text(222,174,'从 X6 正向看    /    测头从左侧接近',10.3,T,'Bold','C')
    x=301;w=106
    q.band(x,38,w,'名义几何的最近距离')
    data=[['板至支架 A62Q',f"{r['clearance_D61_to_A62Q_mm']:.3f}"],
        ['板至支架两钉','4.500'],['批杆至板',f"{r['bit_envelopes_min']:.3f}"],
        ['测杆至孔壁',f"{r['minimum_stem_to_plate_mm']:.3f}"]]
    q.tbl(x,50,[75,31],['部位','mm'],data,9.5,10.8,em=(1,),align=(1,))
    q.para(x,107,'同一测孔取 6 个端面点、两圈各 8 个壁点。检算用直径 4 的球头和直径 2.5 的直杆，球心以上按 65。量仪本体、引长件和支架上的实际线缆另外核实。',w,10.5,6.4,T,end=150)
    q.para(x,151,'孔壁点给的是补偿后的表面坐标。请勿把 Spheres.csv 的球心填到 Touch.csv。',w,10.55,6.25,R,end=177)
    q.line(13,182,407,182,GR,.27)
    q.band(13,188,190,'检查范围','F6 和 7 组模拟读数')
    q.para(13,204,'整机按 F6 留 253 个实体。对量板轴向进出 40 的范围、两定位销、四颗临时螺钉、四根批杆和四个测区共 19 个包络，先用外包框筛查，再比对近邻。螺纹简化为光杆和底孔。',190,10.45,6.2,T,end=230)
    q.para(13,234,'另查 88 个球头接触与测杆位置。间距为名义值，未计制造公差和测量误差。相邻姿态间没有做运动验证。相机架、现场支具、线缆、手柄和人体不在此工序模型内。',190,10.45,6.2,T,end=266)
    q.band(211,188,196,'独立复核记录','测量批次随主册存档')
    for i,label in enumerate(['机号和本次装夹号','方向墨记与孔号','六颗帽顶退让最小值','实测贴合与支架最近处','四颗临时件、量板清点及复核人']):
        y=205+i*14
        q.text(211,y,label,10.3,T)
        q.line(281,y+1,407,y+1,L)
def main():
    import fitz
    if '--reuse'not in sys.argv:picture()
    q=Sheet(RPT,NAME,'DQ')
    for fn in (opening,sequence,evidence):fn(q)
    q.save()
    assert audit(RPT)==3
    with fitz.open(RPT)as f:
        assert len(f.get_toc())==3
        assert '8.343'in f[-1].get_text()and '4.500'in f[-1].get_text()
        assert len(f[0].get_links())==4
if __name__=='__main__':main()
