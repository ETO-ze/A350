"""L01. One physical matte decal for the front-left location. No live connection."""
from .paper import Sheet,U,BK,G,R,T,WT,PB,L
from .io12_layout import STAND,CACHE
import fitz

def decal(c,x=0,y=0):
    bg='162129';accent='EDC278';warm='F4F0E6';light='BDC9D3';mark='DA4450'
    def t(u,v,s,f=8,col=warm,m='Bold',a='L',lim=0):
        c.text(x+u,y+v,s,f,col,m,a,lim)
    def rule(v,co='394753'):c.line(x+5,y+v,x+93,y+v,co,.23)
    c.rect(x,y,98,90,bg,r=3)
    c.rect(x+1.6,y+1.6,94.8,86.8,'','45525B',.22,2.)
    c.rect(x+5,y+5,.97,6,mark)
    t(8,10.8,'A350',19,warm,'Bold')
    t(29,10.7,'IO12',14,accent,'Mono')
    t(93,10.4,'台架回读    /    BENCH',9.4,warm,'Bold','R')
    rule(14,accent)
    t(5,19.8,'01     上排输入',8.8,accent)
    t(93,19.8,'FIO    01  02  04  08  10  20  40  80',8.4,light,'Mono','R')
    for i,fn in enumerate(['锁紧气压','解锁气压','T1 编码','T2 编码','夹爪闭合','真空达标','夹爪张开','独立锁定',
                            '解锁','张爪','真空','照明']):
        u=5+(i%4)*22.65;v=(26.3,32.75,50.0)[i//4]
        t(u,v,'S%02d'%(i+1),8.6,accent,'Mono')
        t(u+6.5,v,fn,8.2)
    rule(36.5)
    t(5,42.8,'02     下排先导',8.8,accent)
    t(93,42.8,'DI    01  02  04  08',8.4,light,'Mono','R')
    rule(54.3)
    for i,(a,b)in enumerate([('H01','S2  J9     /     FIO1  J9        六芯直序'),
                              ('K09','IO12  J9     /     S2  J25  +  J26'),
                              ('RX','J7     1  GND     2  TX2  至 RX     3  空')]):
        v=60.5+i*5.8
        t(5,v,a,9.6,accent,'Mono')
        t(17,v,b,8.15)
    c.rect(x+5,y+76.4,88,8.9,'8D1C30',r=1.1)
    t(49,82.2,'断电换线   /   仅接模拟负载   /   禁接气源和关节',8.6,WT,'Bold','C',83)
def build():
    CACHE.mkdir(parents=True,exist_ok=True)
    p=Sheet(CACHE/'L01.pdf','IO12 · L01','IO12',dim=(98,90))
    decal(p);p.save()
    with fitz.open(p.path)as pdf:pdf[0].get_pixmap(matrix=fitz.Matrix(9,9),alpha=False).save(str(CACHE/'L01.png'))
    a=Sheet(STAND/'L01-A4.pdf','IO12 · 面板贴纸','IO12',dim=(210,297))
    a.text(17,19,'A350     /     IO12       走线台标牌',17,BK,'Bold')
    a.text(17,29,'L01     ·     按实际尺寸 100% 打印。用尺复测后裁切，下角位置以操作侧为准。',10,T)
    a.line(17,35,193,35,G,.36)
    decal(a,56,49)
    for x,dx in [(56,-1),(154,1)]:
        for y,dy in [(49,-1),(139,1)]:
            a.line(x+1*dx,y,x+5*dx,y);a.line(x,y+dy,x,y+5*dy)
    a.text(105,152,'98 × 90 mm     /     R3     /     绝缘哑面 PET，含背胶总厚 0.25 mm',10,BK,'Bold','C')
    a.text(17,169,'贴在 B01 左前区域',12,R,'Bold')
    a.text(17,177,'从底板操作侧左下角量到贴纸左下角，向右 12 mm、向后 31 mm。',10,T)
    a.text(17,184,'先试放，核对文字朝向，避开螺钉、孔口、脚垫和走线。贴纸不作绝缘保护。',10,T)
    a.line(40,216,140,216,BK,.25);a.line(140,216,140,266,BK,.25)
    for i in range(11):a.line(40+10*i,216,40+10*i,212 if i%5 else 209)
    for i in range(6):a.line(140,216+10*i,144 if i%5 else 147,216+10*i)
    a.text(90,225,'X    100.0 mm',10,BK,'Mono','C')
    a.text(150,242,'Y    50.0 mm',10,BK,'Mono')
    a.text(17,282,'A350   /   工程原型       任一方向偏差超过 0.5 mm 时调整打印设置。',9,T)
    a.save()
if __name__=='__main__':build()
