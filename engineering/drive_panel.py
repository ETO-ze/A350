"""Drive version of the two cabinet panels. Keep legacy CP unchanged.
Shares the panel, gland and connector drawings. All conduit lengths, labels,
stock, wire colours, droop and blank records come from the installed revision.
"""
from collections import Counter
import csv,json,math,re
import fitz
from .paper import Sheet,read,audit,U,B,PB,ROOT
from . import cabinet_book as cp
from .contact_book import append
from .pin_book import cut_form,sha
from .b99_book import link
from a350.plug import Kit,DR

OUT=DR/'Panel'
BOOK=OUT/'A350-Drive-Panel.pdf'
class Cabinet(Sheet):
    def begin(self,section,title,sub='',foot=cp.FOOT,revision='DRIVE'):
        super().begin(section,title,sub,foot,'DRIVE' if revision=='CP' else revision)
        if self.num<=32:
            link(self,13,11,45,26,1)
            link(self,328,10,407,27,self.num+1)
        return self

def save(name,labels,values):
    with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='')as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(labels)
        for r in values:
            assert len(r)==len(labels)
            w.writerow(r)

def wires(a):
    result=[]
    for k,g,u,v,cut,mark,length,duct,desc in cp.rows('WireList'):
        t=a.lines[k]
        assert t[2:5]==[u,v,cut]and t[9]==duct
        if t[8]:
            assert mark==t[8]
            mark=t[7]+' / '+t[8]
        else:assert t[7]==mark
        assert t[5]==('现场'if g=='EQ'else a.cuts[cut][6])
        result.append([k,g,u,v,cut,mark,t[5],duct,desc])
    assert {r[0]for r in result}=={r[0]for r in a.lines.values()if r[1]in ('PE','CP')}and len(result)==177
    save('WireList','线号 组 A端 B端 下料号 芯线及原端标 毛坯或成品_mm 通道 说明'.split(),result)
    return result
def pneumatic(a):
    result=[]
    for k,u,v,od,_,_,_,_,form,note in cp.rows('TubeList'):
        t=a.lines[k];assert t[1:4]==['AIR',u,v]
        if k in a.cuts:assert t[5]==a.cuts[k][6]
        else:assert t[5]=='—'and t[6]==form
        result.append([k,u,v,od,t[5],t[6],note,a.tags.get(k,''),'','',''])
    assert {r[0]for r in result}=={r[0]for r in a.lines.values()if r[1]=='AIR'}and len(result)==37
    save('TubeList','管号 口A 口B OD_mm 毛坯_mm 形式 功能 柜版线标 实测插深 实际长度 见证日期'.split(),result)
    return result
def blanks(q,a):
    data=list(a.cuts.values())
    assert len(data)==140
    for i in range(6):
        block=data[i*23+min(i,2):(i+1)*23+min(i+1,2)]
        q.begin('07   /   备料','下料与实长    /    '+str(i+1)+'  /  6',
            '每个编号只领一次。长度按每根、每对或每束，维修预留已计入。成品留整。实际下料和端部修整分开登记。')
        desc=[]
        for k,x,y,n,s,reserve,l,method,basis,note,rem in block:
            desc.append([k,x,y,cut_form(a.cuts[k]),s,reserve,l,method,' '.join(a.members[k]),'','',''])
        cols=[26,34,37,26,75,19,20,22,79,22,22,12]
        assert sum(cols)==394
        q.tbl(13,37,cols,['编号','端点 A','端点 B','领用','规格','预留','长','形式','引用线号','下料','成品','验'],
            desc,8.4,10.15,em=(0,6),box=True,pad=1.3,font='Mono')
        q.notice(13,252,394,22,'机号                               作业人                               日期                               复核',
           '48 线号取红黑各一根。CAN 按对计，参考线单独领。P 册第 34 至 40 页给出 LINE 和同一套长度。保护联结独立核实。',co=B,bg=PB,size=10)
def compare(a):
    legacy={r[0]:r for r in cp.rows('Cut')}
    q1={r[0]:r for r in read(ROOT/'wiring'/'Wrist'/'Cut.csv')}
    changes=[]
    assert legacy.keys()==q1.keys()==a.cuts.keys()
    for k,row in a.cuts.items():
        before=legacy[k][8];after=row[6]
        if before==after:
            assert q1[k][8]==after
            continue
        diff=int(after)-int(before)
        assert diff>0
        changes.append([k,row[1],row[2],after,cut_form(row),diff,int(after)-int(q1[k][8]),a.cut_pages[k]])
    assert len(changes)==22 and sum(r[6]>0 for r in changes)==5
    save('Change','下料号 起点 终点 现行每根或每对_mm 领用 相对初代CP增加_mm 相对Q1C增加_mm P册页'.split(),changes)
    return changes

def verify(a,w,t,changes):
    assert audit(BOOK)==35
    with fitz.open(BOOK)as d:
        pages=[p.get_text()for p in d]
        assert len(d.get_toc())==len(d)==35
        assert all('DRIVE'in t for t in pages[:32])
        assert all('CP02-5' in pages[k-1]for k in (6,7,10))
        assert all(s in pages[9]for s in ('CP02-7','AE1、AE3、AE4','HA-V3','挂板后接入'))
        assert not any(s in ''.join(pages)for s in ('Wrist/Cut.csv','仅旧腕','4370。','Q1-C 取本册','原腕 P1'))
        words={p.number+1:p.get_text('words')for p in d}
        def line(p,k,x,left,right):
            rs=[r for r in words[p]if r[4]==k and abs(r[0]/U-x)<2.]
            assert len(rs)==1,(p,k,x,len(rs))
            y=(rs[0][1]+rs[0][3])/2
            out=d[p-1].get_text(clip=fitz.Rect(left*U,y-3.4*U,right*U,y+3.4*U))
            return re.sub(r'\s+','',out)
        tested=0
        for k,g,u,v,ref,c,length,duct,desc in w:
            pp=[p for p in range(18,26)if any(r[4]==k and 13<=r[0]/U<=17 for r in words[p])]
            assert len(pp)==1,(k,pp)
            # Read each printed length and both endpoints from their own column.
            vals=[line(pp[0],k,15,x1,x2)for x1,x2 in ((40,80),(80,121),(121,157),(157,212),(212,241))]
            assert vals==[u,v,ref,re.sub(r'\s+','',c),length],(k,vals,u,v,ref,c,length)
            tested+=1
        for j,(k,row)in enumerate(a.cuts.items()):
            p=next(26+i for i in range(6)if i*23+min(i,2)<=j<(i+1)*23+min(i+1,2))
            assert line(p,k,14.3,230,250)==row[6],(p,k,row[6])
            assert line(p,k,14.3,272,351)==''.join(a.members[k]),(p,k)
        for k,_,_,_,length,*_ in t:
            if k.startswith(('AT','EX'))or length=='—':continue
            p=14 if k.startswith('AH')else 12 if k.startswith(('AA','AP'))else 13
            assert line(p,k,213.45,385,407)==length,(p,k,length)
        for k,cut in a.cuts.items():
            if k.startswith('HA-'):assert line(15,k,213.45,385,407)==cut[6]
        for row in read(DR/'BranchPower.csv'):
            assert line(16,row[0],222.4,260,288)==row[2]
            assert line(16,row[0],222.4,345,379)==row[5]
        for row in read(ROOT/'wiring'/'Wrist'/'Duct-Fill.csv'):
            assert line(16,row[0],15.4,184,211)==row[7]+'%'
        links=sum(len(p.get_links())for p in d)
        info=dict(pages=len(pages),lines=tested,blanks=len(a.cuts),fluid_routes=len(t),panel_route_lengths=30,
                  overrides_from_CP=len(changes),extra_over_Q1C=sum(r[6]!=0 for r in changes),ducts=10,axis_estimates=6,links=links,
                  scope='Rev. Drive paper and CSV references only. Pressures, source, harness tolerances and equipment selections not verified on hardware.',
                  sha256={p.name:sha(p)for p in [BOOK,*sorted(OUT.glob('*.csv'))]})
        print(info)
        (OUT/'Checks.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    a=Kit();w=wires(a);t=pneumatic(a);delta=compare(a)
    q=Cabinet(BOOK,'A350    /    Drive 柜装与配气','CP')
    cp.title(q,True);cp.edition(q,True);cp.drilling(q,'CP01');cp.hole_table(q,'CP01')
    cp.air_drilling(q);cp.hole_table(q,'CP02');cp.details(q);cp.linear(q)
    cp.operations(q,'CP01');cp.operations(q,'CP02');cp.din(q,True)
    cp.fluid(q,a.cuts);cp.channels(q,True);cp.x51(q);cp.wirepages(q,w)
    blanks(q,a);cp.signoff(q);append(q);q.save()
    save('Pages',['页码','名称'],[[i,v]for i,v in enumerate(q.pages,1)])
    cache=ROOT/'build'/'Drive-CP.pdf';cache.parent.mkdir(exist_ok=True,parents=True)
    with fitz.open(BOOK)as raw:
        raw.rewrite_images(dpi_threshold=5000,dpi_target=4600,quality=96)
        raw.save(cache,garbage=4,deflate=True,no_new_id=True)
    with fitz.open(BOOK)as source,fitz.open(cache)as result:
        assert len(source)==len(result)==35
        for lhs,rhs in zip(source,result):
            assert lhs.get_text()==rhs.get_text()
            assert [r[2:4]for r in lhs.get_images()]==[r[2:4]for r in rhs.get_images()]
    cache.replace(BOOK)
    verify(a,w,t,delta)
if __name__=='__main__':main()
