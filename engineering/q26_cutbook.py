"""Q26.1 stock book. Sizes and placements are reloaded from the deliverable tables."""
from collections import defaultdict
import math,json
from .q26_cutcheck import STOCK,SETS,load,run
from .paper import Sheet, U, width, audit, BK, T, L, GR, R, B, V, WT, G, LG, WR

SHEET=(297,210)
ORDER='LRPKMSFC TQ'.replace(' ','')
GATE={'L':'独立首件，先试一件','R':'先查现有量具','P':'量配对件再定','K':'随载具配套',
      'M':'用实件试配','F':'先核实机架','C':'另取型材表','T':'装夹后实测','S':'配助力肩',
      'Q':'只询价，等待接口'}
BLUE='DDEDF6';MINT='DCEFE8';GOLD='FBEBCE';PINK='F9E6E6'
TINT=[BLUE,MINT,GOLD,'E1E3F2','D5E9ED']
TONE=[B,V,'94610B','53588A','296069']
def clr(g):return R if g=='Q'else V if g=='L'else B
def pages(g):return 'p'+str(g)

def link(d,p,x,y,w,h):
    d.c.linkRect('',pages(p),(x*U,(d.H-y-h)*U,(x+w)*U,(d.H-y)*U),relative=0,thickness=0)

def header(d,name,key,note,hold=False):
    if d.num:d.c.showPage()
    d.num+=1
    d.pages.append(name)
    d.c.bookmarkPage(pages(d.num),fit='XYZ',left=0,top=d.H*U,zoom=0);d.c.addOutlineEntry(name,pages(d.num))
    d.rect(10,8,22,10,R)
    d.text(21,15.3,'A350',15,WT,'Mono','C')
    d.text(36,15.1,name,16,BK,'Bold',maxw=163)
    d.text(287,14.6,'Q26.1   /   '+d.key+'   /   '+key,11,R if hold else T,'Mono','R',79)
    d.text(10,24.4,note,9.2,R if hold else T,'Bold'if hold else'Cn',maxw=274)
    d.line(10,28,287,28,GR,.28)
    d.line(10,194,287,194,GR,.28)
    d.text(10,200,'试制备料    /    mm     ·     非等比    /    分配区不含相邻切缝，切勿按图量取或直接编程',9,T)
    d.text(224,200,'回到总览',9,B,'Bold','R')
    link(d,1,203,195,22,8)
    if d.num>1:
        d.text(249,200,'查料号',9,B,'Bold','R');link(d,2,227,195,24,8)
    d.text(287,200,f'{d.num:02d}   /   {d.n:02d}',10.6,BK,'Mono','R')

def overview(d,rep,first):
    header(d,'备料与首件顺序','STOCK','选一台整机方案。Drive 和 S48 各自完整，Tools 只在需要检修与量具时另备。所有尺寸按成品 STEP 反推。')
    stats=[(SETS[d.key][0],'图号'),(SETS[d.key][1],'总件数'),(rep['slots'],'毛坯分配数'),(rep['lots'],'参考母料数')]
    for i,(v,t)in enumerate(stats):
        x=10+70*i;d.rect(x,32,67,20,LG)
        d.text(x+4,45.8,str(v),23,R if i==3 else BK,'Mono')
        d.text(x+62,45,t,10,T,'Bold','R')
    d.text(10,61,'按前提分批',12,BK,'Bold')
    d.text(162,61,'有料号可点右栏翻页',9,B,'Cn','R')
    labels=[];gates=[]
    for g in ORDER:
        if g not in rep['stages']:continue
        v=rep['stages'][g]
        labels.append([g,GATE[g],*map(str,v),str(first[g])if g in first else'—'])
        gates.append(g)
    d.tbl(10,65,[13,53,16,16,18,18,18],['批','处理方法','图号','件数','毛坯','母料','页'],labels,9,9.3,align=[0,2,3,4,5,6])
    for i,g in enumerate(gates):
        d.rect(10,74+i*9,1.25,9,clr(g))
        if g in first:link(d,first[g],10,74+i*9,152,9)
    d.text(10,170,'有些件不取金属或塑料毛坯',10,BK,'Bold')
    d.para(10,177,'所有图号都在 Routes.csv。打印件查相应加工包的 Files.csv。导轨、管件、线槽按 Cut.csv，T13 按试配结果选厚。母料不能跨批合并。',150,9.3,5.8,T)
    for i,(title,s)in enumerate([
      ('01    第一次备料',('先点 B02 的料号，核 4 根支柱。试做 1 根，量两端有效牙和长度，合格后再配齐其余 3 根。配合面、螺纹与孔公差以加工图为准。'if d.key!='Tools'else'先查 JG4 现有量具。Q26P 托架、托柱与测量环随客户件试配。检测头调高桥是独立选装工具。')),
      ('02    读图方向','方料三条边按料轴顺序对应 STEP 的 X、Y、Z。左下为板料原点，X 向右，Y 向上。表中的带为横向锯条分区，先分带再截方料。'),
      ('03    留量与夹持','方料每边留 2，长边达 500 时每边留 5。原厚板保留成品厚度。夹持、锯口、平整度、纹向和热处理余量须由工厂按实际工艺确认。'),
      ('04    快换件隔开','Q 批只询价。取得原厂批准图、核实定位范围并完成配套试装规划前，不按这组尺寸下料。')]):
        y=61+33*i
        d.text(172,y,title,11,R if i==3 else B,'Bold')
        d.para(172,y+6.5,s,114,9.4,5.35,T)
    if 'B02'in d.find:
        d.text(162,189,'查看 B02 支柱分配图    ›',9.2,B,'Bold','R')
        link(d,d.find['B02'],106,184,57,7)

def index(d,group,i,page):
    hold=group[0]['批']=='Q'
    header(d,'快换相关件仅询价'if hold else'母料索引   /   '+str(i),'LOTS',
           'Q 批按原厂来图定。这里仅估计尺寸与数量，不能投料。'if hold else'按首件条件分批。右侧页码可跳转到分配图。原料体积按完整毛坯计，成材率为成品体积除以毛坯体积。',hold)
    rows=[[r[k]for k in ('料号','条件','材料','类型','拟询价_mm','对应件数','分配','成材率_pct')]+[str(page[r['料号']])]for r in group]
    for row in rows:
        if row[2]=='S355J2+N 可焊圆钢':row[2]='S355J2+N 可焊'
        row[7]+='%'
        row[8]=''
    d.tbl(10,33,[19,28,35,20,45,13,80,21,16],
          ['料号','条件','材料','类别','询价尺寸','件','对应图号 × 件数','成材率','图页'],rows,h=8.15,size=9.15,align=[0,5,7,8])
    for j,r in enumerate(group):
        y=33+(j+1)*8.15
        d.rect(10,y,1.15,8.15,clr(r['批']))
        d.rect(271,y,16,8.15,PINK if hold else BLUE)
        d.text(279,y+5.4,page[r['料号']],10,R if hold else B,'Mono','C')
        link(d,page[r['料号']],10,y,277,8.15)

def diagram(d,r,slots,x,y,w,h):
    W=int(r['长度']);H=int(r['宽度']or 0)
    hold=r['批']=='Q'
    if H:
        m=min((w-9)/W,(h-7)/H)
        a=x+(w-W*m)*.5+2;b=y+(h+H*m)*.5-1.5
        d.rect(a,b-H*m,W*m,H*m,'F6F7F8',L)
        for i,s in enumerate(slots):
            u=int(s['X0']);v=int(s['Y1'])
            X=a+m*u;Y=b-m*v
            dx=int(s['长'])*m;dy=int(s['宽'])*m
            c=i%5
            d.rect(X,Y,dx,dy,PINK if hold else TINT[c],R if hold else TONE[c],.18)
            tag=s['序']+'  '+s['图号']
            if width(tag,9,'Bold')>dx-2:tag=s['序']
            if dy>=4 and dx>width(tag,8.5,'Bold')+.6:
                d.text(X+dx/2,Y+dy/2+1.2,tag,8.5,R if hold else TONE[c],'Bold','C')
        d.line(a-2,b+1,a+5,b+1,T,.35)
        d.line(a-1,b+2,a-1,b-5,T,.35)
        d.text(a+6,b+3,'X',8,T,'Mono')
        d.text(a-3,b-5.7,'Y',8,T,'Mono','C')
        d.circle(a-1,b+1,.72,BK)
    else:
        a=x+1;bw=w-2;m=bw/W
        ht=min(15,max(10,h*.35));b=y+(h-ht)*.5
        d.rect(a,b,bw,ht,GR,L)
        for i,s in enumerate(slots):
            X=a+int(s['X0'])*m;dx=int(s['长'])*m
            c=i%5
            d.rect(X,b,dx,ht,PINK if hold else TINT[c],R if hold else TONE[c],.18)
            if dx>width(s['序'],8.4,'Mono')+.5:
                d.text(X+dx*.5,b+ht/2+1.2,s['序'],8.4,R if hold else TONE[c],'Mono','C')
        d.text(a,b-1.8,'0',8.5,T,'Mono')
        d.text(a+bw,b-1.8,W,8.5,T,'Mono','R')
        d.text(a+bw/2,b+ht+5,'棒料送料方向    +X'if r['类型']=='圆棒'else'单个圆坯    /    轴向留量另核',8.6,T,'Cn','C')

def chart(d,r,slots,y,h):
    g=r['批']
    ink=clr(g)
    d.rect(10,y,277,h,'',GR,.23)
    d.rect(10,y,22,10.7,ink)
    d.text(21,y+7.2,r['料号'],12,WT,'Mono','C')
    d.rect(32,y,255,10.7,PINK if g=='Q'else LG)
    d.text(35,y+7,r['材料']+'    /    '+r['类型'],10.3,BK,'Bold',maxw=61)
    d.text(99,y+7,r['拟询价_mm'],11.3,BK,'Bold',maxw=54)
    d.text(158,y+7,'共 '+r['对应件数']+' 件',9.5,T)
    d.text(221,y+7,GATE[g],9.3,ink,'Bold','R',43)
    d.text(284,y+7,'批号  _____________',9.4,T,'Cn','R')
    diagram(d,r,slots,13,y+12,105,h-16)
    rod=not r['宽度']
    head=['序','图号','带','X0 至 X1','Y0 至 Y1','分配尺寸','轴','工图']
    if rod:head[2]='件';head[4]=''
    rows=[]
    for s in slots:
        rows.append([s['序'],s['图号'],s['件号'][-2:]if rod else s['带'],
               s['X0']+' – '+s['X1'],''if rod else s['Y0']+' – '+s['Y1'],
               s['分配_mm'],s['料轴'],s['图页']])
    gap=min(8.7,(h-14.8)/(len(rows)+1))
    d.tbl(121,y+13,[10,20,10,25,25,39,17,17],head,rows,h=gap,size=8.95,pad=1.2,align=[0,2,3,4,6,7])
    if len(rows)<3 and h>49:
        if rod:
            info='头部 10，段后各留 4，尾部 60。成组送料，切勿锯成散薄片。'if r['类型']=='圆棒'else'整段圆坯。轴向每端至少预留 3。先向工厂确认可夹持厚度。'
        else:info='先分带再横截。相邻区间留 4，外围留 10。每件的定位按单件图。'
        d.text(122,y+h-3.3,info,8.85,T,maxw=158)

def arrange(lots,slots):
    indexes=[];groups=[]
    for hold in (False,True):
        active=[l for l in lots if (l['批']=='Q')==hold]
        for first in range(0,len(active),18):indexes.append(active[first:first+18])
        pageset=[]
        for r in sorted(active,key=lambda l:(-len(slots[l['料号']]),ORDER.index(l['批']),l['料号'])):
            h=max(51,16.2+(len(slots[r['料号']])+1)*6.9)
            for page in pageset:
                if sum(he+3.2 for _,he in page)+h<=159.5:
                    page.append((r,h))
                    break
            else:pageset.append([(r,h)])
        groups.extend(pageset)
    return indexes,groups

def build(mode):
    path=STOCK/mode
    run(mode)
    report=json.loads((path/'Check.json').read_bytes())
    lots=sorted(load(path/'Lots.csv'),key=lambda l:(ORDER.index(l['批']),l['料号']))
    slots=defaultdict(list)
    for r in load(path/'Slots.csv'):slots[r['料号']].append(r)
    idx,groups=arrange(lots,slots)
    page={r['料号']:i for i,pg in enumerate(groups,len(idx)+2)for r,_ in pg}
    first={r['批']:i for i,g in reversed(list(enumerate(idx,2)))for r in g}
    doc=path/f'A350-Q26-{mode}-Stock.pdf'
    d=Sheet(doc,'Q26.1   /   '+mode+'   备料与首件顺序',mode,SHEET)
    d.c.setSubject('Q26.1   /   询价参考与试制备料')
    d.c.setCreator('A350   /   Q26.1')
    d.key=mode;d.n=1+len(idx)+len(groups)
    d.find={s['图号']:page[k]for k,v in slots.items()for s in v}
    overview(d,report,first)
    for i,group in enumerate(idx,1):index(d,group,i,page)
    for group in groups:
        hold=group[0][0]['批']=='Q'
        name='   /   '.join(r['料号']for r,_ in group)
        note='仅估算，暂不下料。等待原厂确认。'if hold else'板料四边留 10，间隔 4。棒料头 10，段后各留 4，尾 60。短圆坯整件估算。'
        header(d,'分配图     '+name,'HOLD'if hold else'LAYOUT',note+'    工图页号指同配置加工图册。圆料 X 表示轴向，件号末两位标序。',hold)
        y=31
        extra=(159.5-sum(h for _,h in group)-(len(group)-1)*3.2)/len(group)
        for r,h in group:
            chart(d,r,slots[r['料号']],y,h+extra)
            y+=h+extra+3.2
    d.save()
    audit(doc,SHEET)
    import fitz
    with fitz.open(doc)as f:
        assert len(f)==d.n and min(d.sizes)>7.95
        for k,n in page.items():
            assert k in f[n-1].get_text()
            assert any(k in f[j].get_text() and any(t['page']==n-1 for t in f[j].get_links())for j in range(1,len(idx)+1))
        assert all(0<=ln['page']<d.n for pg in f for ln in pg.get_links())

if __name__=='__main__':
    for mode in SETS:build(mode)
