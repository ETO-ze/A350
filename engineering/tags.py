"""Endpoint markers. Deduplicate the six CAN conductors described on both sides of the box."""
from .paper import *
from .export import writecsv
from .installation import OUT,CAB
def labels():
    endpoints=[]
    can={r[2]:r[0] for r in read(CAB/'Conductors.csv')if r[0].startswith('C0')}
    for r in read(CAB/'Conductors.csv'):
        if r[2] not in can:endpoints.append((r[0],r[2],r[8],'E',''))
    for name,group,a,b,cable,*z in read(OUT/'Wires.csv'):
        endpoints.append((name,a,b,'E',can.get(a,'')))
    for name,a,b,*_ in read(OUT/'Air.csv'):
        if not name.startswith('EX'):endpoints.append((name,a,b,'P',''))
    assert len(can)==6 and sum(bool(i[-1])for i in endpoints)==6
    assert len(endpoints)==len(set(t[0] for t in endpoints))==243
    print_tags(OUT,'A350-Tags.pdf',endpoints)
def print_tags(folder,filename,endpoints,rev='P1',title='双端线标'):
    q=Sheet(folder/filename,'A350  /  '+title,'TAG',(210.,297.))
    pages=(len(endpoints)+80)//81
    for i in range(pages):
        # 81 pairs per page. Port numbers, not wire colours, identify the ends.
        if i:q.c.showPage()
        q.pages.append(i)
        q.text(10,13.8,'A350',16,R,'Mono')
        q.text(34,13.6,title+'     /     上排本端，下排去向',11,BK,'Bold',maxw=119)
        q.text(200,13.5,f'{rev}    /    {i+1:02}   OF   {pages:02}',10,R,'Mono','R')
        q.text(10,21,'每对左右两张。E 为电线，P 为气管。浅色边为裁切线。实际标签须用耐磨材料，避开弯曲区。',9,T,maxw=190)
        for j,(name,a,b,k,also)in enumerate(endpoints[81*i:81*i+81]):
            Y=26+9.15*(j//3);X=10+64*(j%3)
            for side,near,far in [(0,a,b),(1,b,a)]:
                x=X+31*side
                co=V if k=='P'else R if k=='E'else BK
                q.rect(x,Y,31,8.65,WT,L,.13)
                q.rect(x+.17,Y+.17,1.1,8.31,co)
                q.text(x+2,Y+3.48,name,8.5,co,'Mono',maxw=11.7)
                q.text(x+30,Y+3.46,near,7.75,BK,'Mono','R',15.6)
                q.text(x+2,Y+7.15,(k+' '+also).rstrip(),7,T,'Mono',maxw=10.7)
                q.text(x+30,Y+7.15,'> '+far,7.35,T,'Mono','R',17.35)
        q.text(10,281.4,'100% 原寸印刷    /    单签 31 × 8.65 mm    /    双端贴标后逐芯复核',8.8,T)
        q.line(150,282,200,282,BK,.2)
        for x in [150,200]:q.line(x,280.6,x,283.4,BK,.25)
        q.text(175,280.3,'50 mm',8.3,T,'Mono','C')
    q.save();audit(q.path,(210,297))
    writecsv(folder/'TagData.csv',['介质','线号','机内别名','本端','去向'],
        [[k,name,also,a,b] for name,l,r,k,also in endpoints for a,b in [(l,r),(r,l)]])
    print('tag pairs',len(endpoints))
if __name__=='__main__':labels()
