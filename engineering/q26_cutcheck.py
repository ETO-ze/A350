"""Independent read-back of the Q26 stock proposal (Python standard library)."""
from pathlib import Path
import hashlib,csv,json,math,itertools
from collections import Counter,defaultdict

ROOT=Path(__file__).resolve().parents[1]
INDEX=ROOT/'fabrication/Q26'
STOCK=INDEX/'Stock'
SETS={'Drive':(169,330),'S48':(177,350),'Tools':(6,8)}
RESTRICTED=set('A61 A62Q K24 K26 Q61 Q62 Q63 D01 D02 D03 W01E Q26A Q26B Q26C Q26D QDP Q26E Q26F Q26G Q26H Q26K Q26L Q26M'.split())
PHASES=dict(zip('LPMQFC KSTR'.replace(' ',''),'试制首件 配对首件 试配首件 待快换认可图 核台架后配作 按母料截取 工装配套 与S48成套试装 实测选厚 已有时复用'.split()))

def check(ok,*args):
    if not ok:raise ValueError(args)

def load(path):
    with path.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))

def keyed(rows,key):
    result={r[key]:r for r in rows}
    check(len(rows)==len(result),key)
    return result

def validate(mode,parts,route,lots,slots):
    inv=keyed(parts,'图号');routes=keyed(route,'图号')
    stems=keyed(lots,'料号');keyed(slots,'件号')
    check(inv.keys()==routes.keys()and(len(inv),sum(int(r['数量'])for r in parts))==SETS[mode],mode)
    prefix={'Drive':'D','S48':'S','Tools':'T'}[mode]
    expect={}
    totals=defaultdict(lambda:[0,0,0,0])
    q=set()
    for k,row in routes.items():
        p=inv[k]
        for col in ('名称','材料','工法','主文件','SHA256','数量'):check(row[col]==p[col],k,col)
        ph=row['批']
        check(row['图页']==p['起页']and row['原条件']==p['条件'],k)
        check(p['条件'].replace(' ','')==PHASES[ph] or (ph=='Q'and p['条件']=='核实原厂接口或试配'),k,ph)
        if ph=='Q':q.add(k)
        n=int(p['数量'])
        totals[ph][0]+=1;totals[ph][1]+=n
        if p['工法']in {'Turn','CNC','Flat'}:
            check(hashlib.sha256((ROOT/p['主文件']).read_bytes()).hexdigest()==p['SHA256'],k,'CAD')
            dim=row['料轴']
            check(sorted(dim)==list('XYZ'),k,'axes')
            totals[ph][2]+=n
            for i in range(n):expect[f'{prefix}-{k}-{i+1:02d}']=k
        else:
            check(not row['单件参考_mm']and not row['料轴'],k)
    check(q==(RESTRICTED if mode!='Tools'else set('Q26P Q26S Q26U Q26J Q26V'.split())),mode,'hold')
    check({s['件号']:s['图号']for s in slots}==expect,mode,'quantity')
    sets=defaultdict(list)
    for s in slots:sets[s['料号']].append(s)
    check(sets.keys()==stems.keys(),mode,'lots')
    dvol=0
    for name,stock in stems.items():
        rr=sets[name]
        ph,form=stock['批'],stock['类型']
        totals[ph][3]+=1
        check(name.startswith(prefix+ph)and len(rr)==int(stock['对应件数']),name)
        check([int(r['序'])for r in rr]==list(range(1,len(rr)+1)),name,'sequence')
        check(stock['分配']==' / '.join(f'{k}×{v}'for k,v in sorted(Counter(t['图号']for t in rr).items())),name,'allocation')
        w,h,t=int(stock['长度']),int(stock['宽度']or 0),float(stock['厚或径'])
        check(w>0 and h>=0 and t>0 and w<=2000 and h<=1250,name)
        unit=math.pi*t*t/4 if not h else t*h
        geom=0
        strips=defaultdict(list)
        prev=None
        for r in rr:
            k=r['图号']
            part=routes[k]
            check(part['批']==ph and part['来源']==form and part['材料']==stock['材料'],name,k,'mix')
            check(part['图页']==r['图页']and part['料轴']==r['料轴']and part['单件参考_mm']==r['分配_mm'],name,k)
            a,b,c=(float(part['STEP_'+ax])for ax in r['料轴'])
            geom+=float(part['成品体积_mm3'])
            x,x1,y,y1=[int(r[x]or 0)for x in ('X0','X1','Y0','Y1')]
            check(x1-x==int(r['长'])>0 and y1-y==int(r['宽']or 0) and t==float(r['厚或径']),name,k)
            if h:
                check(10<=x<x1<=w-10 and 10<=y<y1<=h-10,name,k,'edge')
                f=10 if max(a,b)>=500 else 4
                check(x1-x>=a+f-1e-6 and y1-y>=b+f-1e-6,name,k,'margin')
                if form=='原厚板':check(abs(c-t)<1e-6 and part['工法']=='Flat',k)
                else:check(form=='方料'and t-c>=(2 if f==4 else 4)-1e-6,name,k,'face')
                strips[int(r['带'])].append((x,x1,y,y1,int(r['带上缘'])))
            else:
                check(y1==y==0 and t>=max(a,b)+1.998 and r['料轴']=='XYZ',k,'diameter')
                if form=='短圆坯':
                    check(len(rr)==1 and w==x1 and x==0 and w>=max(14,c+6-1e-6),name,k)
                    dvol+=max(0,(74+math.ceil(c+2-1e-6)-w)*unit)
                else:
                    check(form=='圆棒'and x==(10 if prev is None else prev+4)and x1-x>=c+2-1e-6,name,k,'index')
                    check(x1+64<=w<=1000,name,k)
                    prev=x1
        top=6
        for j,pts in enumerate(strips.values(),1):
            upper=max(v[3]for v in pts)
            check(strips[j]==pts and len({v[2]for v in pts})==1 and pts[0][2]>=top+4,name,j,'strip')
            check(all(v[4]==upper for v in pts),name,j,'trim')
            check(all(v[1]+4<=e[0] for v,e in zip(pts,pts[1:])),name,j,'kerf')
            top=upper
        if prev is not None:check(prev+64==w,name,'tail')
        check(0<geom<=w*unit,name,'stock volume')
        check(abs(float(stock['原料体积_cm3'])-w*unit/1000)<=.00051,name,'volume')
        check(abs(float(stock['成品体积_cm3'])-geom/1000)<=.00051,name,'finished')
        check(abs(float(stock['成材率_pct'])-100*geom/(w*unit))<=.00501,name,'yield')
    return {'mode':mode,'schema':['references','count','offcut_items','lots'],'stages':dict(sorted(totals.items())),
            'hold':sorted(q),'slots':len(slots),'lots':len(lots),'short_vs_long_cm3':round(dvol/1000,2)}

def run(mode):
    path=STOCK/mode
    data=[load(INDEX/mode/'Parts.csv')]+[load(path/(x+'.csv'))for x in ('Routes','Lots','Slots')]
    rep=validate(mode,*data)
    tests=0
    def bad(i,j,field,val):
        nonlocal tests
        d=data[i][j]
        old=d[field]
        check(old!=val,i,j,field)
        d[field]=val
        try:
            validate(mode,*data)
        except ValueError:tests+=1
        else:raise ValueError(('undetected',mode,i,j,field))
        finally:d[field]=old
    bad(1,0,'批','R');bad(1,0,'数量','0');bad(1,0,'图页','999');bad(1,0,'材料','XX')
    bad(2,0,'对应件数','0');bad(2,0,'类型','虚料');bad(2,0,'长度','5')
    bad(3,1,'件号',data[3][0]['件号']);bad(3,0,'X1','0');bad(3,0,'厚或径','4.5')
    ix=next(i for i,s in enumerate(data[3])if s['Y1'])
    bad(3,ix,'带上缘','1')
    if mode!='Tools':
        idx=next(i for i,s in enumerate(data[1])if s['图号']=='Q26A')
        bad(1,idx,'批','L')
        bar=next(i for i,s in enumerate(data[3])if s['图号']=='B02')
        bad(3,bar,'X0','15')
        off=next(i for i,s in enumerate(data[3])if s['图号']=='A41')
        bad(3,off,'X0','1')
    rep['negative_tests']=tests
    (path/'Check.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print(mode,rep['slots'],rep['lots'],rep['negative_tests'],rep['short_vs_long_cm3'])

if __name__=='__main__':
    for name in SETS:run(name)
