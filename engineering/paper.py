"""Common vector sheet primitives. Layout is in millimetres from the upper left.
Font sizes are printer's points. For other platforms point A350_FONT_* to equivalent TTFs.
"""
from pathlib import Path
import csv,math,os,statistics,textwrap
from collections import Counter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm as U
from reportlab.lib.utils import ImageReader
from a350.spec import ROOT
W,H=420.,297.
R='891A32';OR='BC3933';G='A47526';BK='17252F';T='44535D';L='A6B1B5';GR='DBE1E1'
PB='EDF1F2';WR='FCF4E6';LG='F6F8F8';WT='FFFFFF';B='20658C';V='087469';P='70467D'
IM=ROOT/'docs'/'images'
def reg():
    fontdir=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    for face,file in [('Cn','msyh.ttc'),('Bold','msyhbd.ttc'),('Mono','consolab.ttf')]:
        if face not in fm.getRegisteredFontNames():
            fm.registerFont(TTFont(face,os.getenv('A350_FONT_'+face.upper(),str(fontdir/file))))
reg()
def read(path):
    with Path(path).open(encoding='utf-8-sig')as f:return list(csv.reader(f))[1:]
def width(text,size,font='Cn'):
    return fm.stringWidth(str(text),font,size)/U
def col(c):return HexColor('#'+c)
def fmt(n,precision=3):
    n=round(n,precision)
    return str(int(n))if n==int(n)else str(n)
class Sheet:
    def __init__(self,path,title,code,dim=(W,H)):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        self.path=path;self.W,self.H=dim;self.num=0;self.title=title;self.code=code
        self.c=canvas.Canvas(str(path),pagesize=(self.W*U,self.H*U),pageCompression=1,invariant=1)
        self.c.setAuthor('A350 / ETO-ze');self.c.setTitle('A350   |   '+title)
        self.c.setSubject('P1     '+title+'     Engineering prototype')
        self.c.setCreator('A350     ·     P1')
        self.unsupported=set();self.sizes=[];self.pages=[]
    def fill(self,co):self.c.setFillColor(col(co))
    def stroke(self,co,w=.2):
        self.c.setStrokeColor(col(co));self.c.setLineWidth(w*U)
    def line(self,x,y,X,Y,co=BK,w=.22,dash=()):
        self.stroke(co,w)
        if dash:self.c.setDash([d*U for d in dash])
        self.c.line(x*U,(self.H-y)*U,X*U,(self.H-Y)*U)
        if dash:self.c.setDash()
    def lines(self,points,co=BK,w=.24,close=False,fill='',dash=()):
        if co:self.stroke(co,w)
        if fill:self.fill(fill)
        if dash:self.c.setDash([d*U for d in dash])
        p=self.c.beginPath()
        for j,(x,y) in enumerate(points):
            (p.lineTo if j else p.moveTo)(x*U,(self.H-y)*U)
        if close:p.close()
        self.c.drawPath(p,stroke=bool(co),fill=bool(fill))
        if dash:self.c.setDash()
    def rect(self,x,y,w,h,bg='',border='',sw=.22,r=0):
        if bg:self.fill(bg)
        if border:self.stroke(border,sw)
        self.c.roundRect(x*U,(self.H-y-h)*U,w*U,h*U,r*U,stroke=bool(border),fill=bool(bg))
    def circle(self,x,y,r,bg='',border='',sw=.2):
        if bg:self.fill(bg)
        if border:self.stroke(border,sw)
        self.c.circle(x*U,(self.H-y)*U,r*U,stroke=bool(border),fill=bool(bg))
    def text(self,x,y,s,size=10,co=BK,font='Cn',align='L',maxw=0,rot=0):
        # y is the baseline in the unrotated frame.
        s=str(s)
        if not s:return 0.
        if font=='Mono'and not s.isascii():font='Bold'
        if maxw and width(s,size,font)>maxw:size*=maxw/width(s,size,font)
        if size<5.9:raise ValueError((self.path.name,self.num,round(size,2),x,y,s))
        self.sizes.append(size)
        self.unsupported.update(i for i in s if ord(i)not in fm.getFont(font).face.charToGlyph)
        self.fill(co);self.c.setFont(font,size)
        shift={'C':.5,'R':1.,'L':0.}[align]*width(s,size,font)
        if not rot and (x-shift<0 or x-shift+width(s,size,font)>self.W+.01 or y<0 or y>self.H):raise ValueError(('outside',self.num,x,y,s))
        if rot:self.c.saveState();self.c.translate(x*U,(self.H-y)*U);self.c.rotate(rot);x=0.;y=self.H
        self.c.drawString((x-shift)*U,(self.H-y)*U,s)
        if rot:self.c.restoreState()
        return width(s,size,font)
    def para(self,x,y,s,w,size=10,leading=5.65,co=T,font='Cn',end=None):
        # Keep short latin identifiers together. Simple Chinese punctuation control.
        import re
        for p in s.split('\n'):
            line=''
            for t in re.findall(r'[A-Za-z0-9_+./−×:-]+|.',p):
                if line and width(line+t,size,font)>w-1.5 and t not in '，。！？、）]》”':
                    self.text(x,y,line.rstrip(),size,co,font,maxw=w);y+=leading;line=''
                line=(line+t).lstrip()
            self.text(x,y,line,size,co,font,maxw=w);y+=leading
        if end and y-leading>end:raise ValueError(('overfull',self.num,s[:16],y,end))
        return y
    def img(self,name,x,y,w,h):
        path=Path(name)
        if not path.is_absolute():path=IM/name
        im=ImageReader(str(path));X,Y=im.getSize()
        k=min(w/X,h/Y)
        self.c.drawImage(im,(x+(w-X*k)/2)*U,(self.H-y-(h+Y*k)/2)*U,X*k*U,Y*k*U,mask='auto')
        return x+(w-X*k)/2,y+(h-Y*k)/2,X*k,Y*k
    def begin(self,section,title,sub='',foot='图面单位 mm    /    首件试制    /    加工前核对实物接口',revision='P1'):
        if self.num:self.c.showPage()
        self.num+=1
        self.pages.append(title)
        tag='page'+str(self.num);self.c.bookmarkPage(tag);self.c.addOutlineEntry(title,tag)
        self.rect(13,11,32,15,R);self.text(29,21.5,'A350',22,WT,'Mono','C')
        self.text(51,20.7,title,19.5,BK,'Bold',maxw=206)
        if sub:self.text(51,26.1,sub,9.6,T,maxw=281)
        self.text(407,15.9,self.code+'   /   '+revision,12,R,'Mono','R',88)
        self.text(407,24.8,section,12,BK,'Bold','R',80)
        self.line(13,31,407,31,BK,.4)
        self.line(13,280,407,280,BK,.33)
        self.text(13,286.2,self.title,9.8,BK,'Bold',maxw=93)
        self.text(115,286.1,foot,9,T,maxw=254)
        self.text(407,286.5,f'{self.code}   {self.num:02d}',11,R,'Mono','R',33)
        return self
    def band(self,x,y,w,title,desc='',color=R):
        self.line(x,y,x+w,y,color,.42)
        self.text(x,y+6.8,title,12.2,color,'Bold',maxw=w*.63 if desc else w)
        if desc:self.text(x+w,y+6.6,desc,9,T,'Cn','R',w*.35)
    def tbl(self,x,y,cols,header,rows,h=8,size=9.4,font='Cn',em=(),box=False,align=None,pad=2.4,head_h=None):
        w=sum(cols);first=head_h or h
        if y+first+h*len(rows)>279.95 or x+w>409:raise ValueError(('table overflow',self.num,y,h,len(rows),w))
        self.rect(x,y,w,first,BK)
        for i,row in enumerate([header,*rows]):
            ls=first if not i else h
            if i and i%2==1:self.rect(x,y,w,ls,LG)
            if len(row)!=len(cols):raise ValueError(row)
            u=x
            for j,(d,val)in enumerate(zip(cols,row)):
                p='C' if align and j in align else 'L'
                if box and j==len(row)-1 and i:
                    side=min(3.2,h*.55)
                    self.rect(u+(d-side)/2,y+(ls-side)/2,side,side,WT,L,.24)
                elif val!='':
                    self.text(u+(d/2 if p=='C'else pad),y+ls*.5+size*.125,val,
                        size if i else min(10.2,size+.25),WT if not i else R if j in em else BK,
                        'Bold' if not i or j in em else font,p,d-2*pad)
                u+=d
            y+=ls
        self.line(x,y,x+w,y,L,.24)
        return y
    def notice(self,x,y,w,h,title,message,*,co=R,bg=WR,size=10):
        self.rect(x,y,w,h,bg);self.rect(x,y,.95,h,co)
        self.text(x+4,y+6.7,title,size+1,co,'Bold',maxw=w-8)
        self.para(x+4,y+13.1,message,w-8,size,5.6,T,end=y+h-1.)
    def save(self):
        self.c.save()
        if self.unsupported:raise ValueError(('font missing',self.unsupported))
        print(self.path.name,len(self.pages),'sheets','min %.1f pt, median %.1f pt'%(min(self.sizes),statistics.median(self.sizes)))
def audit(path,dim=(W,H)):
    import fitz
    pdf=fitz.open(path)
    n=0;low=100;blocks=0
    for i,p in enumerate(pdf):
        assert npair((p.rect.width/U,p.rect.height/U),dim)
        for b in p.get_text('dict',flags=0)['blocks']:
            for line in b.get('lines',[]):
                for span in line['spans']:
                    blocks+=1
                    assert '\ufffd'not in span['text']
                    x,y,X,Y=span['bbox']
                    if min(x,y)<-.1 or X>p.rect.width+.1 or Y>p.rect.height+.1:
                        raise ValueError(('out',i,span))
                    low=min(low,span['size']);n+=len(span['text'])
    print(Path(path).name,len(pdf),'pages, found',n,'characters,',blocks,'text runs')
    return len(pdf)
def npair(a,b):return max(abs(x-y)for x,y in zip(a,b))<.01
