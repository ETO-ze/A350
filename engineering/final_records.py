"""Map available evidence forms to the Q26.1 observed hold points.
Only write new empty templates. Do not consume, stamp or replace real logs.
"""
from .final_model import *
PREFIX='mechanical/Interface/Q26/'
EXISTING=[
 ('V01',PREFIX+'RFQ/Return.csv','答复或名义值',70),
 ('M01',PREFIX+'Gauge/Record.csv','实测或包络',153),
 ('M02',PREFIX+'Level/Record.csv','实测或包络',34),
 ('M03','assembly/Drive/Jig45/Blank.csv','meas_gap',37),
 ('M04','assembly/Drive/Screws/Record.csv','实际夹持_mm',519),
 ('M05','assembly/Drive/Stages/Record.csv','实测与单据',114),
 ('M06','support/PanelRecord.csv','受控紧固',16),
 ('E01','hardware/IO12/Wiring/Meter-blank.csv','Measured',126),
 ('E02',PREFIX+'Build/CutRecord.csv','实物料号',140),
 ('E03','wiring/Wrist/TrunkRecord.csv','实测最大外径_mm',27),
 ('P01','mechanical/C6/Record.csv','实测',18),
 ('P02','mechanical/Grip/Record.csv','实测或记录',13),
 ('C01','vision/Holdout.template.csv','x_mm',12),
 ('C02','wiring/Light/Record.csv','实测',10)]
# Requirements come from project inputs and the specific limitations of
# these tests. The list is a hand-off record, not a safety certification.
ITEMS=[
 ('01','图纸','采购与版本','固定 Drive 或 S48 及工位，核对 A350-Q26.1、BOM、来料批号、固件与记录版本。','两种肩部物料分开，所有替代件都要有复核依据。','procurement/Q26/README.md'),
 ('02','图纸','ATI 定制件与驱动端子','核对快换主盘、工具盘、外缘定位面、气口、接头和开关时序，另取 RS05 端子图和线序。','确认图与来料测绘一致，接口未签回前保留配作余量。','V01'),
 ('03','机械','加工和配对','记录孔系、有效牙深、销孔、配作余量、量具精度和零件配对。','按相应版次加工图与量检表。垫片厚度按实配，T13 参考厚度不可直接锁定。','M01'),
 ('04','机械','机架、台面与支承','核对锚固、找平、四角支承、检修空间和可独立承托的防坠机构。','载荷边界、抗倾覆和固定方式均有机械复核依据。','M06'),
 ('05','机械','装配与紧固','逐件核对轴号、线夹、螺纹旋入、紧固与防松，记录可复现的空载基准。','按装配版次的螺钉与工位表核验，无顶死、卡滞或装反。','M03 M04 M05'),
 ('06','机械','两工具座与低位 P0','记录托盘高度、定位销、P0 管线、两座重复就位、冷态退出和检修行程。','每座验 SIDE ≤0.20 mm、TILT ≤0.20°、YAW ≤0.25°，同时检查预接合端面和 D04 信号。定制接口另取供应商确认。','M01 M02 verification/Final/Structure/DockSummary.csv'),
 ('07','电气','S2、FIO、YT1','在隔离夹具上核对孔型、插头方向、板间间隙、网络、分路电压、极性和假负载。','按三板装配清单和实板 DFM 结果。未核定的 24 V 负载不接逻辑输入。','E01'),
 ('08','电气','保护与线束','记录保护连接、防错、线长、维修余量、动态弯曲、拖曳力和屏蔽。','逐线端通断符合 Build。实测 PE 阻抗与绝缘须由适用的保护设计判定。','E02 E03'),
 ('09','安全','独立保护与防坠','由具备条件的人员在独立试验台核实危险隔离、垂直支承、失气保持、硬件急停及复位防自启。','先有风险评估和保护验收。必须验证无软件反馈时仍能控制危险能量。','firmware/Site.blank.json'),
 ('10','电气','48 V 母线与再生','记录电源上限、驱动过压限、预充、吸收器、保护动作、断能残压和实测波形。','最坏输入、负载和温度下均满足实物额定及保护协调。53 V 只是试算阈值。','wiring/Station/README.md'),
 ('11','电气','间歇及连续温升','记录实际冷却安装、环境温度、保持电流、循环占空比与每轴及接头热稳态。','依据对应关节、驱动、线束和连接器规格，静止带载也单列验证。','assembly/Drive/Loads/README.md'),
 ('12','控制','关节台架','核对六关节序列号、固件、真实正向、零点、范围、限流、热保护、重启行为与超时。','逐台有支撑台架记录。量产参数不可取自虚拟站点。','firmware/Site.blank.json'),
 ('13','控制','双 CAN 停机送达','记录启动、运行、停机各状态的双路波形。逐轴对齐发送请求、仲裁取消、驱动反馈、实测停止和独立保护。','两路总线每一轴分别核实。必须覆盖快速回包、掉线、延迟和重复停机，不能只数发送请求。','verification/Final/Control/CAN.json verification/Final/Control/Cold.json'),
 ('14','工具','快换联锁','在工具独立承托下对照钢球、锁紧与解锁、工具编码、压力、工具电源与触点先后。','两个工位均需实测时序，任一状态矛盾不能继续。不得仅凭压力判断锁紧。','mechanical/Interface/Q26/Control/README.md verification/Final/Control/Inputs.json'),
 ('15','工具','T1 与六槽盒','先测空爪闭合时 T12 对 PB3 的双侧净空和 A21、A31 变形。同步记录合爪时盒子滑移、指间距和夹持力。再测垫片、偏载、保持及回座，分别称载具和净载。','干涉、滑脱或缺少一侧支承均不合格。空盒和配重缺失应能独立发现。','P01 P02 verification/Final/Grip/SolidSummary.csv verification/Final/Grip/Slide.csv'),
 ('16','工具','T2 双吸盘','独立承托试片，量两唇口高度、标签边距、翘曲和两端负压。覆盖单路泄漏、堵塞、粘连、误吸和卸压。','各失效模式必须可检测或由独立措施控制后果。沿用原串联信号无法证明这一点。','verification/Final/Control/Vacuum.json verification/Final/Grip/Lips.csv'),
 ('17','视觉','实际镜头和照明','保留原始图像、序列号、标定和独立留出点。覆盖反光、遮挡、偏焦、错盒、空盒及光照变化。','按视觉留出表复算误差，验证拒绝条件。视觉不得证明重量、预紧或物理锁紧。','C01 C02'),
 ('18','控制','实际工具端和落座','分别测左右座、两个取放区和外圈的空载与带载 XYZ 和姿态，保存重复测量与不确定度。','叠加实测误差和工件公差后，所有侧隙仍须为正且垂向接触合格。禁止把模型挠度直接当补偿量。','verification/Final/Structure/Calibration.json'),
 ('19','控制','视觉修正边界','用隔离副本核对量化前后、工位变更及主机和固件的相同拒绝边界，冻结版本。','零余量、负余量和不确定度超预算时拒绝。W12 候选补丁尚未部署。','verification/Final/Candidate/Guard.json'),
 ('20','整机','受保护的整机试验','完成前置项目后，由合格人员在受防护试验条件下记录由空载到实际载荷的重复定位、碰撞余量、停止时间与距离。','按风险评估、实测负载和批准的工艺节拍验收。350 mm 外圈要单独验证，不能用内圈配方替代。','verification/Final/README.md'),
 ('21','选装','S48 助力','如选装，记录实际温度下的力程曲线、支点公差、极限行程、支架强度、失效支承及再标定。','S48 需独立验证。标准版的承力板和软件闭环结果不能直接沿用。','mechanical/Assist/README.md')]
def main():
    forms=[]
    for key,path,keyfield,n in EXISTING:
        a=read(ROOT/path)
        check(len(a)==n and keyfield in a[0],'form definition',key,path,a[0].keys())
        rows=sum(bool(x[keyfield].strip())for x in a)
        forms.append(dict(id=key,file=path,rows=n,field=keyfield,filled_in_template=rows,sha256=filehash(ROOT/path)))
    table('Records/Existing.csv',forms)
    needed=sorted({s for t in ITEMS for s in t[5].split()if '/'not in s})
    check(needed==sorted(k[0]for k in EXISTING),'forms',needed)
    blank=[dict(zip(['编号','阶段','检查对象','需留证据','验收依据','参考资料'],t),机号与版本='',日期='',见证人='',结果='',原始记录路径='',偏差及处置='')for t in ITEMS]
    dest=OUT/'Records/FirstArticle.csv'
    if dest.is_file():check(blank==read(dest),'preserve evidence in existing form',dest)
    else:table('Records/FirstArticle.csv',blank)
    print(len(forms),'source records',sum(z['rows']for z in forms),'rows',sum(z['filled_in_template']for z in forms),'filled. Topics',len(blank))

if __name__=='__main__':main()
