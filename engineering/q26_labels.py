"""Fresh two-ended Q26 marker set. Tiny terminations are tray references."""
import math,json
from collections import Counter
from a350 import loom26 as ref
from .qc_request import write
from .paper import Sheet,audit,R,BK,B,T,L,G,V,WT,LG,PB,WR

BASE=ref.B
FILE=BASE/'A350-Q26-Tags.pdf'
TOOL=('ET','ET2','DSC','DSO')


def groups(lines):
    ids=set()
    for name,choose,pages in [
         ('01    控制盒内',lambda r:r[1]=='IN',2),
         ('02    柜端与外线',lambda r:r[1]=='CP'and r[4]not in TOOL,4),
         ('03    保护连接及管路',lambda r:r[1]in ('PE','AIR')and not r[0].startswith('EX'),1),
         ('04    工具端分格卡',lambda r:r[4]in TOOL,1)]:
        source=[r for r in lines if choose(r)]
        n=math.ceil(len(source)/pages)
        assert n<=44 and len({v[0]for v in source}&ids)==0
        ids.update(r[0]for r in source)
        for i in range(pages):
            yield name,source[i*n:(i+1)*n]
    assert len(ids)==268


def print_sheet(lines):
    q=Sheet(FILE,'A350    /    Q26    /    双端标记','TAG',(210,297))
    tags=[];directory=[]
    for i,(title,section)in enumerate(groups(lines),1):
        if i!=1:q.c.showPage()
        q.pages.append(i)
        tray=i==8
        q.text(10,13.5,'A350',17,R,'Mono')
        q.text(34,13.5,'Q26    /    '+title,11.6,BK,'Bold')
        q.text(200,13.5,f'TAG    {i:02} / 08',11.3,B,'Mono','R')
        q.line(10,16,200,16,BK,.3)
        msg=('只贴在分格盒或测试卡。勿粘在裸针、端子、传感器细线、密封件或 M8 内部。'if tray else
            '同号左右两张。上排为本端，下排为去向。E 为电线，PE 为保护连接，P 为气管。')
        q.text(10,22.7,msg,9.75,R if tray else T,'Bold'if tray else'Cn',maxw=190.)
        for j,r in enumerate(section):
            k,f,a,b,item,length,style,color,mark,duct,note,alias,caution=r
            media='P'if f=='AIR'else'PE'if f=='PE'else'E'
            place='托盘'if tray else'两端'
            u=j%2
            v=j//2
            co=V if f=='AIR'else G if f=='PE'else R if tray else B if f=='IN'else BK
            X=10.+96.*u
            Y=27.+11.17*v
            q.text(X+2.,Y+6.3,f'{j+1:02d}',8.9,T,'Mono')
            for side,p,t in ((0,a,b),(1,b,a)):
                x=X+11.+40.*side
                q.rect(x,Y,40.,10.6,WT,L,.13)
                q.rect(x+.14,Y+.14,1.3,10.32,co)
                q.text(x+2.3,Y+4.15,k,9.8,co,'Mono',maxw=14.2)
                q.text(x+38.7,Y+4.15,p,9.2,BK,'Mono','R',21.9)
                q.text(x+2.3,Y+8.62,(media+' '+alias).strip(),8.6,co,'Mono',maxw=12.5)
                q.text(x+38.7,Y+8.62,'> '+t,8.45,T,'Mono','R',23.5)
                tags.append((media,k,alias,p,t))
            directory.append([k,i,j+1,place,a,b])
        if tray:
            y=130.
            for h,(name,desc)in enumerate([
              ('ET   /   MT1 到 P1','1 至 8 号全部进 P1 对应腔位。3 和 4 各自到板上孤立焊盘。3 可能带电，禁止并线。'),
              ('DSC   /   P2','闭爪开关。P2.1 蓝 0 V，P2.2 黑输出，P2.3 棕正端。'),
              ('DSO   /   P3','开爪开关。P3.1 蓝 0 V，P3.2 黑输出，P3.3 棕正端。第 4 腔空置。'),
              ('ET2   /   TC-02','只在 T2 插头内接 3 和 4。其余六针分别绝缘。1 和 5 均可能带电。')]):
                q.rect(10,y,190.,29.,LG if h%2==0 else PB)
                q.text(14,y+8.,name,11.,R,'Bold')
                q.para(14,y+15.,desc,180.,9.9,5.45,T,end=y+26.)
                y+=31.
        q.line(10,276.,200.,276.,BK,.23)
        q.text(10,282.,'A4   100%    /    单张 40 × 10.6    /    带有 CAN 别名的同一根只备料一次',9.,T,maxw=130.)
        q.text(10,288.,'纸样。按可用空间改为耐磨套管或托盘号，避开活动弯曲区。',9.,T,maxw=128.)
        q.line(150,285,200,285,BK,.26)
        for x in (150.,200.):q.line(x,283.,x,287.,BK,.26)
        q.text(175.,282.,'50 mm',8.9,T,'Mono','C')
    q.save()
    audit(q.path,(210,297))
    write(BASE/'TagData.csv',['介质','线号','机内别名','本端','去向'],tags)
    write(BASE/'TagIndex.csv',['线号','页码','对号','用途','A端','B端'],directory)
    return directory


def test(src):
    lines,stock,members,links,unused,pins=src
    assert len(links)==108 and not any(a.startswith(('FU','FM'))for a,b in links)
    for key in ('YT+.1','YTC.1','YTO.1','YT-.1','MT1.9','P2.4','J3.4'):
        try:ref.query(key,source=src)
        except ValueError:continue
        raise AssertionError(key)
    checks=0
    for line in lines:
        for key in [line[0],line[2],line[3],line[4],line[11]]:
            if not key or key=='实配':continue
            hit=ref.query(key,family=line[1],direct=True,source=src)
            assert line[0]in hit['found'],(key,line[0])
            if line[4]in stock:
                assert line[4]in {r['id']for r in hit['cut_references']}
            checks+=1
    def paths(key):
        result=ref.query(key,source=src)
        return {r['id'] for r in result['routes']}
    assert paths('P1.1')==paths('MT1.2')=={'ET-1','ET-2'}
    assert paths('YT1.J1.5')=={'ET-5','DSC-3','DSO-3'}
    assert paths('YT1.J2.1')=={'ET-8','DSC-1','DSO-1'}
    assert paths('YT1.J3.2')=={'ET-7','DSO-2'}
    assert paths('YT1.J2.2')=={'ET-6','DSC-2'}
    assert not paths('P3.4')and not paths('YT1.J3.4')
    assert paths('MT1.3')=={'ET-3'}and paths('MT1.4')=={'ET-4'}
    assert paths('MT2.4')=={'TC-02'}and not paths('MT2.5')
    assert paths('MT.6')=={'TX-28','I05-2'}
    assert all(len(ref.query(k,source=src)['cross_face'])==8 for k in ('MT','MT1','MT2'))
    assert 'VL-13'in paths('MT.1')and 'ET-1'not in paths('MT.1')
    assert paths('CN-01')==paths('C01-1')
    assert ref.query('MT1.3',source=src)['unused']['MT1.3'].startswith('保留 ET-3')
    assert len(ref.query('P3.2',direct=True,source=src)['routes'])==1
    return checks


def main():
    links,cautions=ref.sources()
    write(BASE/'Links.csv',['设备端1','设备端2'],links)
    write(BASE/'Unused.csv',['端点','处理'],cautions.items())
    directory=print_sheet(ref.book.read(BASE/'Lines.csv'))
    source=ref.records(verify=False)
    count=test(source)
    stats=dict(rev='Q26.1',links_live=False,lookups=count,files={p.relative_to(ref.ROOT).as_posix():ref.digest(p)for p in ref.reference()},
               status='Offline design, no electrical test',groups=Counter(v[3]for v in directory),
               pairs=len(directory),labels=2*len(directory),jumps=len(links),open_ports=len(cautions))
    (BASE/'Lookup.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    assert test(ref.records())==count
    print('tags',2*len(directory),'lookups',count,'user circuits connected',0)


if __name__=='__main__':main()
