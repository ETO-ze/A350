"""An assembly tree, not a single list of visible screws.

Pre-assemblies remain on separate benches until a line explicitly joins
them. Each original object is consumed once. Every base and threaded
receiver must be present during tightening. Check straight-line access
against the union actually on the bench at each operation.
"""
from pathlib import Path
from fnmatch import fnmatchcase
from dataclasses import dataclass
from collections import defaultdict,Counter
import csv,math,sys,json
from a350.spec import ROOT
from .export import writecsv
from .geometry import SOCKET

OUT=ROOT/'assembly'
# ID | joined modules and new objects | fasteners | operation | method | check
ARM="""
W1|W01 W22-*|W01:63-66|导槽支柱|台板垫在平行支承上，找准 J1 原点及 +Y。由底面沉孔固定四根 W22，先留出线开口。|背面螺钉沉入，四柱高度差不超过 0.05。
W2|@W1 W21-*|W01:33-44|十二根台下支柱|从上方按孔 33 到 44 穿装 W21。成套配磨件按标号装回，再把台面固定到独立承重框架。|台面调平，台下有 70 净空。按 W30 核对四处过线孔。
B1|B01 B02-*|B01:5-8|固定四角立柱|底板翻面，四根 B02 配套上紧。先按实物尺寸检查四根等高及电机线出口。|70 高度成组差不超过 0.02。底面无螺钉凸出。
B2|B03 J1S J1R|B03:14-19|基座电机|把 RS00 从 B03 下方找正，输出端向上。六颗螺钉从 Ø94 台阶内装入。|插头朝出线口，记录电机序号与零位。孔 13 处无擦碰。
B3|@B2 B04 M1|B04:*|回转输入榫|安装 B04，试穿 M1。轴端径向跳动由指示表记录，侧面标明零角基准。|检查头部埋入和榫端，试放 B05 后暂取下。
B4|@B3 RU85-O RU85-I|RU85-O:*|回转支承|按整套轴承供货状态装 RU85。以芯轴对正输入与支承中心，再将外圈固定在 B03。|检查润滑口可达。复核转动阻力，禁止分拆滚子环。
B5|@B1 @B4|B03:1-4|基座合装|支住电机，先理出 M1 尾线，从上向下把 B03 落到四根立柱。|四角面贴实，电机和端子不借底板支承。
D1|T1-stand T1-pin0 T1-pin1 T1-eye|T1-stand:5-6 T1-stand:9-10|左工具座预装|D01 翻面，先紧固两根 D02 和对应的 D03。T1 取孔 09、10，另两孔保留。|复测两支承肩等高差不超过 0.02，导入销同向。
D2|T2-stand T2-pin0 T2-pin1 T2-eye|T2-stand:5-8|右工具座预装|右侧 D01 的支架方向与左边相反。改用 07、08，两根支承柱仍用 05、06。|支架、传感头和尾线朝外，工具托板进出侧留空。
D3|@W2 @D1 @D2 T1-SEN T1-nut* T2-SEN T2-nut*|T1-stand:1-4 T2-stand:1-4|安装工具座|两路传感器先穿锁母、支架及线孔再接线。两座按坐标放平，在 W01 上固定并粗调高。|工具轴线 X = ±267、Y = −60。台肩距台面 121.7，开关待配靶精调。
B5C|@B5 K01 K02 K03|K01:* K02:*|基座分体罩|M1 先接好，K03 从槽口包住线束后卡进 K01。基座上台前从两侧水平推入半罩并固定。|出线方向朝固定线口，接线不承力。维修需支承后将基座离台。
B6|@D3 @B5C|B01:1-4|基座上台|从上方固定到底板四角的 148 方形孔群。先装基座，保留周边导槽的安装空间。|对角复核原点与台面，检查紧固后水平度。
B7|B06 A11|B06:9-12|肩座预装|在独立夹具上支稳 A11。从 B06 下侧分别用两种入口高度装四颗螺钉。|孔 09、10 的基面与 11、12 相差 2。肩轴中心距 B06 上面 72。
B8|@B6 @B7 B05|B06:1-8|合入旋转台|将 B05 底槽套 B04，转 90° 方向的顶槽对住 B06 的榫。缓慢落座，再固定内圈。|全程不靠螺钉强拉。测回转面跳动和无载换向空程。
B9|@B8 A13|A13:*|跟随线座|装 A13，保留 K19 到线束成形后再装。检查支架与中心回转面高度。|支承件不触固定柱，孔口无锐边。
H1|@B9 J2S J2R M2V M2D|A11:2-9|肩关节 J2|上臂未装时把 RS03 输出对准 A11 Ø72 孔。先核定插头方向，再装八颗螺钉。|动力与通信分插。输出盘转动不触座面，测轴高 194。
H2|A21 J3S J3R M3|A21:9-16|肘关节预装|独立夹住 A21，大端装 RS06。按沉孔面和线夹孔识别正反面，接好 M3 尾线。|检查孔群中心距 210，输出面与侧板不摩擦。
H3|@H1 @H2 A12|A21:1-6|上臂接肩|托住上臂和肘关节，A12 在肩输出盘与 A21 间。按零位对正六孔。|隔套两面贴紧，支撑工装全程承重，安装面不夹电缆。
H4|@H3 A22 A31|A31:1-6|肘接前臂|先装 A22，再把 A31 贴向肘输出。确认臂梁与线束两侧关系。|六钉旋入一致，A31 的 08 至 11 孔留给滚转子装配。
R1|J4S J4R M4 A32|A32:1-6|滚转电机 J4|离机支住 RS00。先用 A32 六孔装定子，插头朝线槽。|量输出中心，校准 RU42 的对中芯轴。
R2|@R1 A34|A34:*|输入键盘|在支承安装前将 A34 固定到输出端。两侧留隙，榫不触相邻件。|确认键宽 4 h6，检查平面和轴向跳动。
R3|@R2 A33 RU42-O RU42-I|RU42-O:*|安装 RU42|把 A33 放在 A32 的外圈座面上。支承整套沿轴向穿过输入榫，再固定外圈。|不得夹住密封件。检查芯轴、内圈阻力和 A33 接触印迹。
R4|@R3 A35 A41|A41:1-6|内圈输出|A35 穿过内圈套住 A34。A41 的榫转过 90° 对入另一面，从输出端固定内圈。|两槽都能自由滑动，实测换向间隙，记录温度。
R5|@H4 @R4|A31:8-11|前臂接滚转座|把整个 J4 子装配托至 A31 内侧，螺钉从侧板外侧装入 A32 横孔。|保持轴线平行，检查 M4 尾线出口。
R6|@R5 A42|A42:1-3|腕背梁|将 A42 定位在 A41 侧面，先固定靠滚转端的三孔。|查支承后的阻力变化，确认腕端螺孔方向。
R7|@R6 J5S J5R M5|A42:4-7|腕俯仰 J5|装 RS00 与插头 M5，记录编码器零角、转向及腕部走线起点。|J3 到腕心的设计距离 200。核对固定体与旋转体。
F1|A53 J6S J6R M6|A53:1-4|末轴 J6 预装|独立夹具上将 RS05 与 A53 连接。先穿四颗长螺钉，再把尾座靠向腕部。|插头朝规定方向，输出盘外露，线束尾部无顶压。
F2|@F1 A54|A54:*|末轴定侧支架|A54 底脚贴紧 A53。先校核 M6 插头出口与 K24 连接面。|Ø19.8 合孔待装管束，消除夹口毛刺。
F3|@F2 A52|A52:7-9|尾座接腕侧板|在离机夹具上用三颗 M4 从侧板外侧装入 A53。|六个腕输出孔空出。检查两块板的垂直度。
F4|@R7 @F3 A51|A52:1-6|腕部合装|用 A51 隔开腕输出与 A52。承托整个 J6 子装配再对准六孔。|量腕背梁与尾座间隙，不许以转子为撬点。
F5|A61 A62|A62:*|动侧支架预装|离机定位 A62，两个底孔与 A61 对正，先从斜臂根部拧入。|检查孔 16、17 旋入量及 J6 法兰定位面。
F6|@F4 @F5|A61:1-6|安装末轴法兰|按 J6 三个避让孔相位装入 A61。M01 未装时锁紧法兰沉孔内六颗螺钉。|三孔只作避让。端面跳动和止口接触面积实测备案。
F7|@F6 M01 SIP-P1 SIP-P2|M01:*|原厂接口配作|此步交 ATI 或授权集成方。依认可图核对定位圆销、削边销和 SQ 接口安装次序。|名义夹持 18.6，旋入 6.4。原厂须确认实际螺钉、露长和拆装路径。
F8|@F7 QC-M M8M MC-LOCK MC-UNLOCK MC-3 MC-4 MC-5||快换主盘与气口|按原厂工序装主盘和电气模块。逐一识别锁紧、解锁和三条工作气路，暂不插主线。|确认主盘与接口座至接缝总高 39.90，核对 SQ 两路反馈的插头身份。
L1|@F8 K24 K26|K24:* K26:*|腕端软管回环|先穿好两半夹之间的活动管线，按标识理顺后再压盖。K26 紧固前不装 M8 插头。|实测自然弯曲。夹具只夹保护层，确认管径无压缩。
L2|@L1 M8-cable-main K15 K16|K16:*|前臂固定|扣上 M8 主线并固定尾部余量。滚转段在 A42 处用 K15 与 K16 配衬。|模拟两端角度，再复查气路、反馈线和护套互不牵扯。
L3|@L2 K11 K12 K13-* K14-*|K12:* K14-1:* K14-2:*|金边与上臂夹|K11 在下、K12 在外。上臂对侧安装两组分体线夹。按接头位置先布束，后合拢半夹。|检查背面螺钉不突出，线束未顶住护甲或关节外圆。
L5|@L3 K21-1 K21-2|K21-1:* K21-2:*|回转导槽|两段 K21 相差 90°，分别落到四根 W22。螺钉头必须低于槽底，再贴可换衬带。|导槽两段齐平，接缝无勾挂。手动检验线束活动边界。
L6|@L5 K17-* K18-* K19|K18-1:* K18-2:* K19:*|收束主干|K17 下座配 K18 压盖。先把 P1 段放入衬槽，再把随动端固定到 A13 与 K19。|转到两端检查自由量，贴应变标记。穿工作台处单独作拉力固定。
N1|@L6 Nest-*|Nest-T1-1:* Nest-T1-2:* Nest-T2-1:* Nest-T2-2:*|料槽与入口|两只 W11 配 T1，两只 W12 配 T2。清除底面夹屑，四角交替压紧。|测支承面高度 13 与 24.4，压紧后试放空托和吸片。
N2|@N1 Mark*||台面与空槽标记|按视觉印刷图核对尺寸、方向与编号。先贴四个 W02，再贴四个槽底 W03。|来料 31、32，出料 21、22。槽底贴合后低于支承面 0.05。
V1|V01 V02|V01:5-8|相机立柱预装|独立夹具托住立柱。四颗螺钉从 V01 底面进入 V02，悬梁孔朝后。|立柱顶部四横孔与尾线夹孔区分，基座底面平齐。
V2|@N2 @V1|V01:1-4|立柱上台|确认承重台稳定后，把立柱底座固定在台面后侧。全程用支具防倾倒。|中心在 (0,410)，复测与台面垂直度。
V3|@V2 V03|V02:5-8|悬梁|支住梁端，从立柱背面穿入四颗长螺钉连接 V03。|梁底的环光螺纹朝下，前端为 V04。
V4|V04 CAM|V04:5-7|相机预装|镜头先留防尘盖。三颗小螺钉由相机安装板背面装入，不得顶底。|测量装配螺钉实际伸出量，最多 2.7。
V5|V05 LDR|V05:1-4|光源预装|灯具在支架下方，单独支住。按灯体出线朝后对孔，从上面固定。|检查灯安装伸出 4，光孔同心。只接 PD4 配套控制器。
V6|@V3 @V4 OPT|V04:1-4|相机与镜头|将 V04 接到悬梁前端，清洁 C 口后装 12 mm 镜头。保持调焦件可操作。|复测镜头法兰 (0,230,755)，暂不锁死焦环。
V7|@V6 @V5 V06-*|V05:5-8|环光支架|灯体从下方靠近，四只 14 高隔柱夹在支架与梁之间，分次交替锁紧。|校准光轴，灯体及镜头不接触，调焦行程内留余量。
V8|@V7 V07-* V08-*|V08-1:* V08-2:*|相机尾线|分开放 USB 与灯线，留弯曲与拆装余量。两个位置依次合上 V07、V08。|灯线独立回路。线缆下穿 G-V，端头不承受自重。
G1|T1-QC T1-S T1-pilot T1-D T1-M8|T1-S:*|气爪工具盘|M02 压入定位销并配 M03。对 T1 工具盘按 ATI 图确认销位与止口，四孔分次上紧。|四颗 M5×16 的实际伸出 7.50 至 8.00。核对配套紧固规范。
G2|T11 MH16 slide-L slide-R|T11:6-7|常闭气爪|在独立工作台上，用 T11 的两处反面沉孔安装 MHZ2-16C。按厂家夹持工装保护手指。|确认开口与工具轴线居中。气爪不得在人员可触区域意外闭合。
G3|@G2 hook-L hook-R|hook-L:* hook-R:*|捕获指|两只 T12 对称安装到滑指。保留台肩，检查螺钉不突出滑指工作区。|按 Grip 实测配 T13，量规试合。禁止手入夹口。
G4|@G1 @G3|T11:1-4|连接 T1 两个子装配|保持 T1-A 弯头未装，气爪和工具盘用四颗 M3 从工具侧合为一体。|四个沉头位置齐平，销与托板不干涉。
G5|@G4 T1-M8-tail T1-5 T1-A AT1 T1-C T1-O T1-flag||T1 气路和信号|装 5 口至气爪的软管、开闭磁性开关和电气尾线。呼吸口按厂家要求保留，靶片按底面位置贴牢。|核对开闭信号互斥与工具编码，扎带和胶带不能侵入停放和接合面。
U1|T2-QC T2-S T2-pilot T2-D T2-M8|T2-S:*|吸具工具盘|与 T1 同样制备 M02 和 M03。标记工具号，核查插头性别与防尘面。|记录四颗 M5×16 的实测伸出，接受范围 7.50 至 8.00。
U2|T21 T22-1 T22-2|T21:6-7|吸具双立柱|单独从 T21 反面把两只 T22 固定。此时不接 T2 快换盘，也不装 T23。|两柱等高且方向一致。背面螺钉头低于贴合面。
U3|@U1 @U2|T21:1-4|合并 T2|从双柱一侧安装四颗 M3，把 T21 和 M02 固定。保持定位桥和吸盘未装。|两个中部孔和四角孔都已紧固，检查 T2 编号。
U4|T23 pad-1 pad-2 pad-1-n1 pad-1-n2 pad-2-n1 pad-2-n2||吸盘预装|独立把两只吸盘调节杆穿过 T23。上下各一薄螺母支承，暂留高度微调余量。|轴距 30，接头螺纹和吸盘唇缘无污染、无折痕。
U5|@U3 @U4|T23:*|固定定位桥|从吸盘侧紧固 T23 到双立柱，配平台量规分别调杆高，再锁薄螺母。|复测唇缘共面差不大于 0.10，不依赖真空强行贴合。
U6|@U5 T2-3 T2-4 T2-B3 T2-B4 AT3 AT4 T2-M8-tail T2-flag||T2 气路和信号|按通道号分开接 3 与 4 两路真空。贴钢靶并接工具编码，保持吸盘口洁净。|两路均独立作保压与漏气试验。堵住一路时另一路不得误报双吸建立。
P1|P01 P02|P01:1-2|通用托片|翻转 P01，用底面两沉孔紧固 P02。用平板确认接触，定位提手朝向。|工具钩指与台肩留隙，提手两侧均可进入。
P2|@P1 P11 P12|P12:*|日常小件盒|P11 放在右侧 16 × 46 孔群，盖 P12。使用空盒对应的 M3×18，轻锁。|P11 上机需按 Options 装 P16 复核重心。P01 底部不许露牙。
P3|@P2 P03||工件与标记|在两件样品的左侧分别贴 11 和 12。T2 不遮吸附面。确认实际试片、胶层和托片总重。|T1 净载与载具分别称重。T2 试片加附件总重以 60 g 为目标上限。
Z1|@V8 @G5 @U6 @P3||落位与断能检查|先装独立承接与防坠。按圆孔、长孔方向安放工具，核对传感靶与工具座。放入两种空载试件。|停放开关先按 0.7 间隙配调。未完成独立保护与联锁前保持断能。
"""
PANEL="""
E1|E01 Stand-*-10-* Stand-S2-45-1 Stand-S2-45-3 Stand-FIO-45-0 Stand-FIO-45-2|E01:*|双仓底板与短柱|底板翻面安装八根短柱和四根普通长柱。留出 05、07、14、16 孔。先穿好 12 根扎带，暂不收紧。|接线底板版省去这四颗短钉，换用 R01 上穿螺钉与 R04。
E2|R01 R02 R03 R02-nut* R03-nut*|R02:* R03:*|并行预装双导轨|两条导轨分别按 R02、R03 定位。螺母在背面，先锁六颗导轨螺钉再装端子。|检查轨道背面平齐，核螺钉外露和脚垫支承面。
E3|@E1 @E2 Stand-S2-45-0 Stand-S2-45-2 Stand-FIO-45-1 Stand-FIO-45-3 *-riser Foot-*|R01:1-4|底板叠合|从 R01 背面穿 M3×20，经 8 高 R04、E01 固定四根长柱。脚垫移到 R01 最外侧。|实际旋入约 4。检查 E01 下方扎带和螺钉头净空。
E4|@E3 X*||端子排与端挡|按 X11 到 X41 的位置图卡紧 44 只端子与各组挡板、端挡。核实短接件按接线图安装。|X41 是 24 位。确认实际方向和线号，不得按左右猜正负。
E5|@E4 S2 FIO|S2:* FIO:*|主控板和现场板|两板单独完成装配与断电检查。按开口和插座方向上柱。保护 S2 背面器件，避免压住焊点。|无多余支柱、导电碎屑和器件顶压。板底与穿板扎带隔开。
E6|@E5 Saddle-* Boot-*||预制线与护套|取 23 束预制线，根据出线位号配 12 个鞍座、12 个开口护套。先理线并留服务环，再收扎带。|双端按表导通、查错位和短接。外皮无压溃，开盖不拉动插接件。
E7|E11 Lens-S2 Trim-S2 M3washer-S2-* Nut-S2-*|Trim-S2:*|S2 窗口预装|上罩离机，按金框、透明片、上罩、垫片、薄螺母叠装。去掉全部保护膜，再交叉轻紧。|检查四角压合面，窗口不得开裂或翘曲。
E8|E12 Lens-FIO Trim-FIO M3washer-FIO-* Nut-FIO-*|Trim-FIO:*|FIO 窗口预装|安装同上，按前后开口核对护套顺序。确认灯位、标识和观察窗可见。|记录窗框齐平度，观察片清洁，罩内无遗留螺母。
E9|@E6 @E7 @E8|E11:* E12:*|双罩合盖|先完成接线与盖内照片记录。两侧垂直落下，护套唇边完全卡入，再锁长柱。|上盖分开可拆。开槽无挤线，通气孔无堵塞，四脚平稳。
"""

def rows(file):
    with open(file,encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def label(k):return 'OP-'+k
@dataclass
class Node:
    key:str
    prev:list
    new:list
    bolts:list
    content:list
    title:str
    note:str
    check:str
    @property
    def code(self):return label(self.key)
    @property
    def ids(self):return self.new+self.bolts
class Plan:
    def __init__(self,name,source=None):
        self.name=name
        loc=ROOT/('mechanical'if name=='arm'else'wiring/Rack')
        self.tf={r['id']:r for r in rows(loc/'Transforms.csv')}
        self.b={r['id']:r for r in rows(loc/'Fasteners.csv')}
        self.parts={r['零件号']:r for r in rows(loc/'Parts.csv')}
        if source is None:source=OUT/'Access'
        self.access={r['id']:r for r in rows(Path(source)/(name+'.csv'))}
        assert self.b.keys()==self.access.keys()
        for k in self.b:
            for t in ['target','base','part','m','length','hole']:
                assert self.b[k][t]==self.access[k][t],(k,t)
        self.nodes={};self.installed={};live={};self.audit=[]
        attached=defaultdict(list)
        if name=='panel' and (Path(source)/'Mounted.csv').exists():
            for r in rows(Path(source)/'Mounted.csv'):attached[r['group']].append(r['id'])
            assert sum(map(len,attached.values()))==610
        instructions=ARM if name=='arm'else PANEL
        for line in instructions.strip().splitlines():
            k,tokens,screws,t,a,c=line.split('|')
            direct=[];prev=[];bolts=[];present=[]
            for v in tokens.split():
                if v.startswith('@'):
                    prev.append(v[1:]);present+=live.pop(v[1:])
                else:
                    an=[j for j in self.tf if j not in self.b and fnmatchcase(j,v)]
                    assert an,(k,v)
                    direct.extend(an)
            for term in screws.split():
                base,feat=term.split(':')
                lo,hi=(0,999)if feat=='*'else map(int,feat.split('-'))
                an=[j for j,r in self.b.items()if r['base']==base and lo<=int(r['hole'])<=hi]
                assert an,(k,base,feat)
                bolts.extend(an)
            for n in direct+bolts:
                if n in self.installed:raise ValueError(('duplicate',k,n,self.installed[n]))
                self.installed[n]=k
            present+=direct+bolts
            fitted=present[:]
            for board,lst in attached.items():
                if board in present or (board=="Loom"and k in ("E6","E9")):fitted.extend(lst)
            for n in bolts:
                r=self.b[n];v=self.access[n]
                assert r['base']in present and r['target']in present,(n,r)
                assert not v['grip_hits'],(n,'grip')
                for e in ('head_hits','bit30_hits','bit75_hits'):
                    conflict=set(v[e].split())&set(fitted)
                    if conflict:raise ValueError((k,n,e,sorted(conflict)))
                self.audit.append([label(k),n,self.tf[r['base']]['part'],r['target'],r['part'],SOCKET[float(r['m'])],
                   r['grip'],r['engagement'],r['max_depth'],r.get('projection_mm',0),r['receiving_hole'],
                   r['axis_delta_mm'],len(fitted),v['head_hits'],v['bit75_hits'],'CLEAR'])
            self.nodes[k]=Node(k,prev,direct,bolts,present,t,a,c)
            live[k]=present
        if len(live)!=1:raise ValueError(live.keys())
        missing=set(self.tf)-set(present)
        if missing:raise ValueError(('unallocated',missing))
        assert len(self.audit)==len(self.b)
    def schedule(self,out=OUT):
        writecsv(out/(self.name+'-steps.csv'),
            ['工序','内容','合并子装配','新增件位号','本步螺钉','操作','确认项','当前实体数'],
            [[v.code,v.title,' '.join(map(label,v.prev)),' '.join(v.new),' '.join(v.bolts),v.note,v.check,len(v.content)]for v in self.nodes.values()])
        writecsv(out/(self.name+'-tools.csv'),
         'op id from_part into_instance screw hex_AF_mm grip_mm engagement_mm max_mm projection_mm receiving_hole nominal_axis_delta_mm present_count blocked_after_assembly_head blocked_after_assembly_tool75 at_op'.split(),self.audit)
        writecsv(out/(self.name+'-instances.csv'),
          'op instance part name frame T00 T01 T02 T03 T10 T11 T12 T13 T20 T21 T22 T23'.split(),
          [[label(k),n,self.tf[n]['part'],self.parts[self.tf[n]['part']]['名称'],self.tf[n]['frame'],*[self.tf[n]['T'+str(i)+str(j)]for i in range(3)for j in range(4)]]for n,k in self.installed.items()])
        print(self.name,len(self.nodes),'operations',len(self.tf),'items',len(self.b),'fasteners')
def main():
    for k in ('arm','panel'):
        root=ROOT/'build'/'spanner'if '--build'in sys.argv else None
        p=Plan(k,root);p.schedule(ROOT/'build'/'plan'if root else OUT)
if __name__=='__main__':main()
