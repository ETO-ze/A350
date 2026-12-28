"""Reconcile individual fastener stacks and actual Drive STEP instances, C6 pose only."""
from pathlib import Path
from dataclasses import dataclass
from collections import Counter,defaultdict
import numpy as np
import csv,json,math,re
from a350.quote import master
from .screw_model import ROOT,OUT,DR,write,sha

Q='assembly/Q1C/'
R='wiring/Rack/'
C='wiring/Cabinet/'
A='assembly/'
W='wiring/Transfer/'
S='support/'
F='fabrication/Drive/'
def rows(rel):
    path=ROOT/rel
    with path.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def indexed(rel,key):
    data=rows(rel);d={r[key]:r for r in data};assert len(data)==len(d),rel
    return d
def num(x):return f'{round(float(x),6):g}'
def mat(r):return np.array([[float(r[f'T{i}{j}'])for j in range(4)]for i in range(3)])
def xyz(r,keys):return np.array([float(r[k])for k in keys.split()])
def center(r):return xyz(r,'X_mm Y_mm Z_mm')
def normal(s):return np.eye(3)['XYZ'.index(s[1])]*(1 if s[0]=='+'else-1)
def vec(v):return [round(float(x),7)for x in v]

def panel(p,x,y,z):
    """Panel local X,Y,Z. Printed U and V use U=X, V=-Y."""
    return np.array([x-540,25-z,y-150]if p=='CP01'else[-310-z,580-x,y-150],float)
def panelrot(p):return np.stack([panel(p,*e)-panel(p,0,0,0)for e in np.eye(3)],axis=1)
def locate(P,h):
    return P[:,3]+P[:,:3]@center(h),P[:,:3]@normal(h['外法向'])

@dataclass
class Place:
    ref:str
    step:str
    group:str
    op:str
    title:str
    sku:str
    start:str
    base:str
    target:str
    part:str
    bore:str
    grip:float
    thread:float
    tail:float
    note:str
    src:str
    extras:tuple=()
    def tags(self):return [self.sku,*self.extras]
    def bind(self,db):
        ax=db.ax[self.step]
        self.m,self.L,self.af=[float(ax[t])for t in ['m','length','af']]
        self.seat=xyz(ax,'seat_x seat_y seat_z')
        self.axis=xyz(ax,'out_x out_y out_z')
        self.entry=self.seat-self.axis*self.grip
        self.tip=self.seat-self.axis*self.L
        self.test='';self.dpos=None;self.daxis=None;self.depth=None
        self.linked={k:db.make[k]for k in (self.base,self.part)if k in db.make}
        self.held=any(r['条件']=='待快换认可图'for r in self.linked.values())or 'QC-T'in(self.part,self.base)or self.start=='M01'
        self.note=self.note.replace('；','。').replace(';','。')
        assert min(self.grip,self.thread)>0 and self.tail>=0
        assert abs(self.grip+self.thread+self.tail-self.L)<1e-5,(self.ref,self.grip,self.thread,self.tail,self.L)
        assert abs(np.linalg.norm(self.axis)-1)<1.e-7
        actual=f'M{self.m:g}×{self.L:g}'
        assert actual in db.buy[self.sku]['名称或规格'],(self.sku,actual)
        return self
    def match(self,where,orient,kind,h=None,tol=.0001):
        self.test=kind
        self.dpos=float(np.linalg.norm(where-self.entry))
        self.daxis=float(np.linalg.norm(self.axis-orient))
        assert self.dpos<tol and self.daxis<1.e-6,(self.ref,self.entry,where,orient,self.axis)
        if h is not None:
            assert h['末道']=='M'+num(self.m),(self.ref,self.part,self.bore,h)
            self.depth=float(h['全径深_mm'])
            assert self.thread<=self.depth+1.e-5,(self.ref,self.thread,self.depth)

class Station:
    def __init__(self):
        self.buy=master(drive=True)
        self.ax=indexed(OUT/'Axes.csv','step')
        self.make=indexed(F+'Parts.csv','图号')
        self.holes={(v['图号'],v['孔号']):v for v in rows(F+'Holes.csv')}
        self.install={}
        self.parts=indexed(Q+'Placement.csv','id')
        self.transforms=indexed(S+'Transforms.csv','id')
        self.by_op={}
        for k in ['arm','panel']:
            self.by_op.update(indexed(A+k+'-steps.csv','工序'))
    def add(self,*args):
        t=Place(*args).bind(self)
        assert t.ref not in self.install,t.ref
        self.install[t.ref]=t
        return t

    def upper(self,rack=False):
        # Retain instance tags as printed on the common assembly. Use revised manufacturing codes.
        root=R if rack else Q
        file=root+'Fasteners.csv'
        op=indexed(A+('panel'if rack else'arm')+'-tools.csv','id')
        patch={'V08-3':('OP-V8','第三组立柱夹'),'V09':('OP-V8','相机端线夹'),'V10':('OP-V8','环光端线夹'),
               'Q61':('OP-Q1','线端下座'),'Q62':('OP-Q2','线端上盖'),
               'PB2L':('OP-C1','六槽盒提手'),'PN3':('OP-C2','六槽盒压盖')}
        table=indexed(R+'Transforms.csv','id')if rack else self.parts
        code={k:r['part']for k,r in table.items()}
        if rack:code['R01']='R01-V'
        else:code.update({'K16':'K16Y','K19':'K19Y','K17-2':'K17Y'})
        extra={'N03':('BOX-N03','BOX-W03'),'N04':('BOX-N04',),'QN3':('BOX-N03',)}
        for r in rows(file):
            k=r['id'];start=r['base'];target=r['target'];part=code[target];base=code[start]
            unit=('04/Patch-'if rack else'01/')+k+'_'+r['part']
            sku='ATI-M5-16' if start in ('T1-S','T2-S')else'ISO-'+r['part']
            if k in op:
                stage=op[k]['op'];title=self.by_op[stage]['内容']
                assert op[k]['screw']==r['part']
            else:stage,title=patch['PN3'if start.startswith('PN3-')else start]
            if stage=='OP-F5'and base=='A62Q':title='末轴定侧支架 A62Q'
            extras=extra.get(part,())
            if base=='PN3':extras=('PN3',)
            note=r['note']
            if stage=='OP-B6':note='按 B5C 先合分体罩。上台后交叉紧固底板四角。'
            if start=='K19':note='更换 K19Y，保留原两颗 M4×25。'
            if start=='K16':note='穿 K16Y、K15 后旋入 A42，随动束实配。'
            if start=='K18-2':note='下座改为 K17Y。夹紧不得压扁线管。'
            if start=='M01':note='SIP 安装接口待原厂认可。示意位置只用于询图。'
            if base=='QN3'or part=='QN3':note='Q62 两侧实配。M3 普通螺母高 2.4，确认压紧与防松。'
            t=self.add(k,unit,'BOX'if rack else'ARM',stage,title,sku,start,base,target,part,
                       r['receiving_hole'],float(r['grip']),float(r['engagement']),float(r['projection_mm']),note,file,extras)
            assert abs(float(r['axis_delta_mm']))<1.e-5
            M=mat(table[k]);a=M[:,:3];p=M[:,3]
            if rack:
                rot=panelrot('CP01')
                p=rot@p+[0,2,-450]
                a=rot@a
            assert np.linalg.norm(p-t.seat)<.00001 and np.linalg.norm(a[:,2]-t.axis)<.00001,k
            h=self.holes.get((part,t.bore))
            if h:
                assert not rack
                t.match(*locate(mat(table[target]),h),'图孔',h)
            else:
                # A separate assembly transform checks the fastener, not an as-bought tapped hole.
                assert part not in self.make
                t.match(p-a[:,2]*t.grip,a[:,2],'装配矩阵')
    def panels(self):
        raw=C+'Panel-Screws.csv'
        items=indexed(C+'Panel-Items.csv','位号')
        access=indexed(C+'Access.csv','螺钉')
        groups={'rail':('CP-R','导轨装前固定'),'duct':('CP-D','底槽先装，后扣盖'),
                'ctrl':('CP-E','控制器托盘'),'rear':('CP-B','配气板背装'),
                'air':('CP-A','配气板正装'),'dc':('CP-F','电气板正装'),
                'te':('CP-T','末端挡座 TE')}
        for r in rows(raw):
            k=r['编号'];cp=r['板号'];base=r['入口'];air=cp=='CP02'
            step=('05/'if air else'04/')+'SH-'+k
            rear=access[k]['插入面']=='背面'
            m,L=r['规格'][1:].split('×')
            x=float(r['U_mm']);y=-float(r['V_mm']);rot=panelrot(cp)
            target=part=cp
            if base=='TE':g='te'
            elif rear:g='rear'
            elif air:g='air'
            elif re.fullmatch('C8[1-9]|C90',base):g='duct'
            elif base.startswith('CR'):g='rail'
            elif base=='R01-V':g='ctrl'
            else:g='dc'
            if base!='TE':
                h,=[h for h in self.holes.values()if h['图号']==cp and h['说明']==k]
                assert abs(float(h['X_mm'])-x)+abs(float(h['Y_mm'])-y)<.0001
            if rear or base=='TE':
                target='CA4-'+base if base.startswith('PS')else'CA7-TE'
                part=target.split('-')[0]
                u=items[target]
                mid=np.array([.5*(float(u[t+'_min'])+float(u[t+'_max']))for t in ['U','V']])*[1,-1]
                loc=lambda h:mid+center(h)[:2]
                h,=[h for h in self.holes.values()if h['图号']==part and h['外法向']==('-Z'if rear else'+Z')
                     and np.linalg.norm(loc(h)-[x,y])<.0001]
                z=float(u['N_min'])+float(h['Z_mm'])
            else:z=0.
            t=self.add(k,step,cp,*groups[g],'ISO-SH'+m+'-'+L,cp if rear else base,cp if rear else base,
                       target,part,h['孔号'],float(r['夹持_mm']),float(r['名义旋入_mm']),0.,
                       r['装法']+'。'+access[k]['紧固顺序'],raw)
            t.match(panel(cp,x,y,z),rot@normal(h['外法向']),'图孔',h)
            assert abs(t.depth-t.thread-float(r['至背面_mm']))<.0001,k
            assert abs(t.af-float(r['对边_mm']))<.00001

    def stand(self):
        for r in rows(S+'Fasteners.csv'):
            k=r['孔位'];u=k+'-nut';unit='03/'+k+'-bolt'
            t=self.add(k,unit,'BASE','F-T','钢架与台面','FIX-FS8',k+'-lower','F16',u,'FN8','1',
                 float(r['夹持_mm']),float(r['螺母高度_mm']),float(r['名义露出_mm']),
                 '由下向上穿入，两面大平垫，上方配螺母。对边 13。核露端与防松。',S+'Fasteners.csv',
                 ('FIX-FW8','FIX-FW8','FIX-FN8'))
            x,y=xyz(r,'X_mm Y_mm')
            z=mat(self.transforms[k+'-upper'])[:,3][2]
            assert abs(z+86)<.0001 and np.linalg.norm(center(self.holes['W30-F',str(int(k[1:])+16)])-[x,y,z])<.00001
            t.match([x,y,z+2],np.array([0.,0.,-1.]),'螺母座面')
        for r in rows(S+'Seats.csv'):
            k=r['编号'];u=k+'-post';small=k=='CP01-7'
            assert r['垫圈']==('FW6N'if small else'FW6')
            note='仅此处用外径 12 小垫，避开 C88。'if small else'外径 18 大垫。'
            if k=='CP02-5':note+='先装 CA7。此处锁妥后再装 TE 及其气路件。'
            t=self.add(k,'03/'+k+'-bolt','BASE','F-'+r['背板'],'安装 '+r['背板'],'FIX-FS6',
                       r['背板'],r['背板'],u,'F15','1',7.6,float(r['旋入_mm']),0.,note,S+'Seats.csv',('FIX-'+r['垫圈'],))
            h=self.holes['F15','1']
            t.match(*locate(mat(self.transforms[u]),h),'图孔',h)
            assert abs(t.depth-t.thread-float(r['底余_mm']))<.00001
            assert np.linalg.norm(t.entry-xyz(r,'座面X 座面Y 座面Z'))<.0001
        for r in rows(S+'W30-F.csv'):
            target=r['孔代号']
            if not target.startswith('W21'):continue
            k=target.replace('W21','S8')
            t=self.add(k,'03/'+k,'BASE','F-S','架上锁支柱','ISO-SH8-25','W30-F','W30-F',target,'W21','2',
                       12.,13.,0.,'从下方进入 W21 下孔。上方另用 M8×30。装柜板前完成。',S+'W30-F.csv')
            h=self.holes['W21','2']
            t.match(*locate(mat(self.parts[target]),h),'图孔',h)
            assert np.linalg.norm(t.seat[:2]-xyz(r,'X_mm Y_mm'))<.00001

    def guides(self):
        file=W+'Taps.csv'
        d=indexed(file,'孔位')
        j=indexed(W+'Hangers.csv','口号')
        for r in rows('wiring/Wrist/Tools.csv'):
            k=r['钉位'];xy=xyz(r,'X Y');port=k.split('-')[1];body=bool(k.startswith('H-'))
            base={'P0':'H01','D1':'H02','D2':'H02','V':'H03'}.get(port)
            if not body:base=j[port]['件号']
            if k in d:
                h,=[v for (p,i),v in self.holes.items()if p=='W30-F'and v['说明'].split()[0]==k]
                assert np.linalg.norm(center(h)[:2]-xy)<.0001
                assert abs(float(d[k]['名义旋入'])-5.2)<.00001
                t=self.add(k,'08/'+k,'PASS','H-P'if body else'H-V',
                          '分体导向'if body else'视觉吊夹', 'FIX-HS4',k.rsplit('-',1)[0],base,'W30-F','W30-F',
                          h['孔号'],14.8,5.2,0.,'从台下装，软衬实配。用大直径工具复核导线退让。',file,('FIX-HW4',))
                t.match(center(h),normal(h['外法向']),'图孔',h)
            else:
                cap='H06';n=str(2+int(k[-1]));h=self.holes[base,n]
                o=xyz(j[port],'中心X 中心Y 中心Z')
                angle=math.radians(float(j[port]['局部X方位角']))
                x=math.cos(angle);y=math.sin(angle)
                rot=np.array([[x,-y,0],[y,x,0],[0,0,1]])
                # Washer 0.80 + H06 hard stops 10.25. Thread starts 0.25 above the split plane.
                t=self.add(k,'08/'+k,'PASS','H-L','吊夹下盖','FIX-HS4',port+'-keeper-2',
                          cap,port+'-keeper-1',base,n,11.05,8.95,0.,
                          '以止挡面计夹层，分缝中心高出 0.25 才是牙口。软衬不承担拉力。',W+'Hangers.csv',('FIX-HW4',))
                t.match(o+rot@center(h),rot@normal(h['外法向']),'图孔',h)
                assert np.linalg.norm(t.entry[:2]-xy)<.0001
    def covers(self):
        from . import tap_base as b,tap_y12 as s,tap_y22 as w,tap_body as f
        for tag,n,seat,T in [('Y11','11','K17Y',b.O),('Y12','14','K19Y',s.F@s.T@np.linalg.inv(f.BASE)),
                              ('Y22','17','K16Y',w.F@w.T@np.linalg.inv(f.BASE))]:
            for i in range(1,3):
                k=tag+'-M3-'+str(i); h=self.holes['K17Z',str(i)]
                top,axis=locate(T[:3,:],h)
                target=tag+'-N3-'+str(i)
                t=self.add(k,n+'/'+k,tag,tag+'-C',tag+' 分接上盖','ISO-SH3-16',
                       tag+'-K17Z'if tag!='Y11'else'K17Z','K17Z',target,'N3','1',10.4,4.,1.6,
                       '先把自锁螺母放入 '+seat+' 六角窝。分极后对准防反柱，平垫在头下，两边交替紧固。',
                       'wiring/Taps/'+tag+'/Cradle.json',('Y11-W3','Y11-N3'))
                assert np.linalg.norm(t.seat-top-axis*b.WASH)<.0001
                t.match(top-(b.LID-b.FLOOR)*axis,axis,'螺母座面')

    def reconcile(self):
        assert len(self.install)==len(self.ax)==519
        assert {t.step for t in self.install.values()}==set(self.ax)
        counts=Counter(k for t in self.install.values()for k in t.tags())
        need={k:int(v['C6'])for k,v in self.buy.items()
              if (v['分类']=='紧固件'or k in ('BOX-W03','BOX-N03','BOX-N04','ATI-M5-16'))and v['C6']}
        assert counts==need,(counts-Counter(need),Counter(need)-counts)
        assert Counter(t.test for t in self.install.values())=={'图孔':342,'装配矩阵':155,'螺母座面':22}
        assert sum(1 for t in self.install.values()if t.sku=='ATI-M5-16')==8
        return counts
    def run(self):
        self.upper();self.upper(True);self.panels();self.stand();self.guides();self.covers()
        self.counts=self.reconcile()
        return self
