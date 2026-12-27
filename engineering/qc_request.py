"""The supplier form is an exchange contract, never proof of acceptance."""
from dataclasses import dataclass
from pathlib import Path
import csv,hashlib
from a350.spec import ROOT

DEST=ROOT/'mechanical'/'Interface'
RF=DEST/'RFQ'
WR=ROOT/'wiring'/'Wrist'
NAMES=('SIP','Master','Tool1','Tool2')
GROUPS=('Robot','Fitting','Umbilical','T1','Tail1','Rack1','T2','Rack2','NoGo','Gauges')
HEAD=['ID','分组','回复项目','单位','本机设计输入','填法','答复或名义值','保证下限','保证上限','依据PDF文件名','页码','备注或差异']
@dataclass(frozen=True)
class Field:
    key:str
    area:str
    title:str
    unit:str
    target:str
    kind:str
    def fixed(self):return [self.key,self.area,self.title,self.unit,self.target,self.kind]
    def blank(self):return self.fixed()+['']*6

def fields():
    result=[]
    def add(k,t,goal,unit='',mode='确认'):
        result.append(Field(k,area,t,unit,str(goal),mode))
    def dims(k,t,v):add(k,t,v,'mm','三值')
    def plus(k,t,v,u):add(k,t,v,u,'数值')
    def text(k,t,v):add(k,t,v,'','文字')
    area='订单'
    text('DOC','公司、图号、版次、日期','同一批次文件，PDF 注明批准人')
    text('CODE','含 SIP 和 SQ 的完整主盘订货号','9120-011M-000-000-SQ-yyyy')
    text('ORDER','工具盘与电气模块完整订货号','011T×2，M8M-011×1，M8T-011×2，含转接座')
    text('KIT','原厂随附件、接口件、密封及备品清单','注明螺钉、销、封口和接头由谁采购')
    add('POSE','四个回件的坐标与状态','同原点，mm，接合状态。详见说明')
    area='轴向'
    dims('SIP','A61 端面到主盘安装基准',24.4)
    dims('MAIN','主盘安装基准到分离面',15.5)
    dims('SEAM','A61 到分离面闭合尺寸',39.9)
    dims('T1','分离面到 T1 的 M02 贴面',20.6)
    dims('T2','分离面到 T2 的 M02 贴面',20.6)
    dims('STEM','主盘向前最大突出量，含解锁行程',12.5)
    add('WITHDRAW','直进直出并与已入座工具脱开','16 mm，列出保护边界和防碰说明')
    area='安装'
    add('A61','A61 对接可行性','4×M4，PCD57，45° 起。圆销和削边销中心 X 为 −26 和 +26')
    dims('PIN','两根 Ø3 销有效伸出',3.)
    dims('M4','M4×25 螺钉的有效夹持长度',18.6)
    text('M4T','4×M4 的等级、扭矩和锁固工法','名义伸入 6.4，极限 7.0，先装 A61')
    add('SIPCLR','接口壳体和操作空间','避开 NoGo 和四个 M4 通道，先装 Q61，再装主盘')
    add('TBASE','两个工具盘对接面','PCD40，45° 起。定位止口 Ø25，销 Ø3，详见站位')
    dims('M5','工具盘四个 M5 的可用牙深',8.)
    text('M5T','工具安装螺钉等级、扭矩和锁固工法','M5×16，12.9 级，实配伸出 7.50–8.00')
    add('DUST','防尘盖、导向和检修','M03 前伸 2.2，退出后 Ø26 通道。确认盖板容许外形')
    area='气路'
    for k,label,v in [('LK','LOCK',34.9),('UK','UNLOCK',34.9),('C3','MC3',29.4),
                      ('C4','MC4',29.4),('C5','MC5',29.4),('D3','T2-3',49.9),
                      ('D4','T2-4',49.9),('D5','T1-5',49.9)]:
        dims(k,label+' 口中心 Y',v)
    add('RADIAL','径向口位置、角度和接管工具空间','M5×0.8，见 Stations.csv。注明密封与允许旋入深度')
    add('CROSS','气道相互隔离及兼容性','3/4 分路真空，5 正压开爪，说明压差、泄漏与污染限制')
    text('BLANK','12 处闲口处理方式和订货号','主 1/2/6，T1 1/2/3/4/6，T2 1/2/5/6。排气口另标')
    text('AIR','工作压力、过滤精度、阀时序和故障响应','主盘入口 0.55 MPa 表压，说明失气保持条件和复位办法')
    area='SQ 开关'
    add('SQ','两路 PNP 常开，非安全输出','LS7 解锁，LS8 锁紧。M8 公头 1 棕正、3 蓝回、4 黑信号')
    for tag,y in [('7',14.55),('8',20.35)]:
        for u,z in [('X',34.1),('Y',y),('Z',0.)]:
            dims('S'+tag+u,'LS'+tag+' 出线 '+u,z)
        dims('S'+tag+'L','LS'+tag+' 出线至护套起点的原装自由线长',78.1)
    dims('SQD','插合整对最大外径',12.)
    dims('SQL','插合两尾套之间的总长，含尾套',48.)
    text('PIG','原线和对插件型号、外径、直段、最小弯曲和防拔要求','原线 Ø4.5、弯 R17、末端直段 6 试排。只夹接头直身')
    text('TRUTH','两路信号真值表和响应时间','含无工具空锁、脱开、正常接合、未锁到底和失压')
    area='电气'
    for prefix,desc,y in [('EM','主盘 M8M',31.3),('ET','两个 M8T',48.5)]:
        for k,v in [('X',0.),('Y',y),('Z',-69.9)]:
            dims(prefix+k,desc+' 对插基准 '+k,v)
    add('ELEC','8 针模块极性及对插接头','设备侧主公、工具母，A 面朝 −Z，逐针直通。外接 Ø14×34')
    add('MAP','工具编码回路与传感器','24 V 低电流。T1 桥接 1–2，T2 桥接 3–4，T1 余针按端接表')
    text('POWER','触点额定值、带电条件和切换时序','设计要求断电插拔，给出允许电压、电流和顺序')
    area='负载'
    for k,t,v in [('GM','SIP 含销、主盘和 M8M，含原厂紧固件',420.88),
                  ('G1','T1 工具盘与 M8T，含原厂紧固件',143.),
                  ('G2','T2 工具盘与 M8T，含原厂紧固件',143.)]:
        plus(k,t+' 的质量预算上限',v,'g')
    text('CG','三组实际重心 XYZ、惯量张量、质量边界','mm、kg·mm²，注明是否已含接头、原线及适配器')
    text('LIFE','允许弯矩、扭矩、气压条件、保养与重复精度','请注明循环、偏载、检修及更换工况')
    assert len({f.key for f in result})==len(result)
    return result

def read(p):
    with Path(p).open(encoding='utf-8-sig',newline='')as f:return list(csv.reader(f,strict=True))

def write(p,h,data):
    with Path(p).open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(h)
        for row in data:
            if len(row)!=len(h):raise ValueError(p)
            out.writerow(row)
def sha(path):
    with Path(path).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()

def forms():
    target=RF/'Return.csv'
    if target.exists() and any(len(r)!=len(HEAD)or any(r[6:])for r in read(target)[1:]):
        raise FileExistsError('请先保留已填的回复。不会覆盖。')
    write(target,HEAD,[f.blank() for f in fields()])
    head,*rows=read(RF/'Index.csv')
    lines=[r for r in rows if r[0]!='Umbilical']+read(WR/'FanIndex.csv')[1:]
    lines.sort(key=lambda r:GROUPS.index(r[0]))
    assert len(lines)==len({tuple(r[:2])for r in lines})==156
    write(RF/'Index-C.csv',head,lines)
    print(len(fields()),'fields',len(lines),'solids')
if __name__=='__main__':forms()
