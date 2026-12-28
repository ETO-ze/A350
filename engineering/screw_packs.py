"""Make printable screw bag labels and read the symbols back from the actual PDF."""
import numpy as np,cv2 as cv,fitz,math,json
from collections import Counter
from .screw_groups import Station,grouped
from .screw_list import OUT,write,sha
from .paper import Sheet,U,WT,BK,GR,PB,G,R,B,V,T,L

PDF=OUT/'A350-Drive-Bags.pdf'
SKIP=8
def page(b):return b.index+SKIP
def labelno(b):return (b.index-1)//15+1
def location(i):return (9+i%3*64,19+i//3*51.5)
def qrtext(b):
    return 'A350/C6/DR1/'+b.code+'/'+b.sku+'/Q'+str(b.quantity)
def drive(t):return ('外六角 'if t.af==13 else'内六角 ')+f'{t.af:g}'
def aux(b):
    return '    '.join(k+' ×'+str(n)for k,n in b.stock.items()if k!=b.sku)
def item(r):return ' / '.join(dict.fromkeys(r))
def from_to(b):
    a=item(t.base for t in b.screws);z=item(t.part for t in b.screws)
    if a=='M01-AXIS-ONLY':a='M01'
    return a+'  >  '+z

def pattern(data):
    opt=cv.QRCodeEncoder_Params()
    opt.version=2
    opt.correction_level=cv.QRCodeEncoder_CORRECT_LEVEL_M
    opt.mode=cv.QRCodeEncoder_MODE_ALPHANUMERIC
    x=cv.QRCodeEncoder_create(opt).encode(data)
    assert x.shape==(29,29)and np.where(x==0)[0].min()==2
    return np.pad(x,2,constant_values=255)
def qr(q,x,y,data):
    mat=pattern(data)
    path=q.c.beginPath();s=.56
    # One contiguous path per symbol, with a four-module quiet zone.
    for j,r in enumerate(mat):
        a=np.flatnonzero(np.diff(np.r_[0,np.array(r==0,'i'),0])).reshape(-1,2)
        for i,k in a:
            path.rect((x+i*s)*U,(q.H-y-(j+1)*s)*U,(k-i)*s*U,s*U)
    q.c.setFillColorRGB(0.,0.,0.)
    q.c.drawPath(path,fill=1,stroke=0)
def mark(q,b,x,y):
    color=R if b.notice else BK
    t=b.first
    q.rect(x,y,64,51.5,WT,L,.14)
    q.rect(x+1.15,y+1.25,61.7,8.,color)
    q.text(x+3,y+6.85,b.code,12.7,WT,'Mono')
    q.text(x+21,y+6.65,'C6   /   DR1',8.8,WT,'Mono')
    q.text(x+61,y+6.6,f'P {page(b):03}',9.6,WT,'Mono','R',15)
    q.text(x+2.6,y+15.1,b.sku,11.6,BK,'Mono',maxw=38.)
    q.text(x+2.6,y+21.7,b.label,13.1,R,'Bold',maxw=24.)
    q.text(x+40.8,y+21.7,'× '+str(b.quantity),13.1,R,'Bold','R',14.)
    q.text(x+2.6,y+27.4,drive(t),9.5,BK,'Bold')
    q.text(x+40.6,y+27.4,b.op,9.,T,'Mono','R',20.)
    qr(q,x+43.1,y+10.15,qrtext(b))
    q.line(x+2.5,y+30.3,x+61.5,y+30.3,L,.16)
    q.text(x+2.6,y+35.1,b.title,9.55,BK,'Bold',maxw=58.6)
    q.text(x+2.6,y+40.9,aux(b)or from_to(b),8.45,T,'Mono',maxw=58.6)
    q.rect(x+2.6,y+44.35,3.25,3.25,'',T,.23)
    q.text(x+7.7,y+47.4,'实点 ____',8.5,T)
    if b.sku=='ATI-M5-16':text='12.9 级，待认可'
    elif b.code=='S100':text='7 号用小垫圈'
    elif b.notice:text='待快换认可图'
    elif b.sku in ('FIX-HS4','FIX-FS6','FIX-FS8'):text='机架专用 8.8 级'if b.sku!='FIX-HS4'else'穿台专用 8.8 级'
    else:text='首件试配'
    q.text(x+61,y+47.4,text,8.9,R if b.notice or b.code=='S100'else B,'Bold','R',34)
def draw(bags):
    q=Sheet(PDF,'C6 分袋标贴','BG',(210.,297.))
    for pg,i in enumerate(range(0,len(bags),15),1):
        if pg>1:q.c.showPage()
        group=bags[i:i+15]
        hdr=group[0].code+'   -   '+group[-1].code
        q.num+=1;q.pages.append(hdr);q.c.bookmarkPage('page'+str(pg));q.c.addOutlineEntry(hdr,'page'+str(pg))
        q.text(9,12.6,'A350   /   C6    紧固件分袋标签',14,BK,'Bold')
        q.text(201,12.6,hdr+'     /     '+str(pg)+' of 8',11,R,'Mono','R')
        for ix,b in enumerate(group):mark(q,b,*location(ix))
        q.text(9,284.2,'按线裁切。红头待回图。二维码为离线料号与数量，P 是紧固定位册页码。',9,T)
        x=151
        q.line(x,283,x+50,283,BK,.22)
        for t in (0,50):q.line(x+t,281.5,x+t,284.5,BK,.22)
        q.text(x+25,281,'50 mm',8,BK,'Mono','C')
    q.save()
def validate(bags):
    detector=cv.QRCodeDetector()
    scanned=[];fail=[]
    with fitz.open(PDF)as f:
        assert len(f)==8 and len(f.get_toc())==8
        for i,b in enumerate(bags):
            p=f[i//15];x,y=location(i%15)
            txt=p.get_textbox(fitz.Rect(x*U,y*U,(x+64)*U,(y+51.5)*U))
            assert b.code in txt and b.sku in txt and f'P {page(b):03}'in txt,(b.code,txt)
            clip=fitz.Rect((x+42.4)*U,(y+9.6)*U,(x+62.4)*U,(y+29.4)*U)
            for dpi in (203,300):
                px=p.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False)
                raw=np.frombuffer(px.samples,np.uint8).reshape(px.height,px.width)
                txt,points,_=detector.detectAndDecode(raw)
                if txt!=qrtext(b):fail.append((b.code,dpi,txt))
                scanned.append(txt)
    assert not fail,fail
    assert Counter(scanned)==Counter({qrtext(b):2 for b in bags})
    print(len(bags),'labels',len(scanned),'successful PDF reads')
    return dict(labels=len(bags),pages=8,rows=5,columns=3,paper='A4',cut_mm=[64.,51.5],module_mm=.56,
                scanned_dpi=[203,300],pdf_decodes=len(scanned),sha256=sha(PDF),test='Independent PDF crops, no physical printer or reader.')
def main():
    a=Station().run();bags=grouped(a)
    draw(bags)
    x=validate(bags)
    (OUT/'Labels.json').write_text(json.dumps(x,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':main()
