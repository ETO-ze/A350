"""Build and re-open a local, supplier-facing Q26 exchange. No transmission."""
import hashlib,zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
import numpy as np
from .q26_book import ROOT,PATH,Sheet,read,fetch,B,V,T,R,ICE,PINK,STRAW,MINT,OCHRE,LG,GR,BK,WT,photo,note,step_list,val,audit,go
from .q26_exchange import file,low,SETS,AUX,sha,read_step,sub,export_step,silent,bbox
from .export import adaptive_volume

OUT=ROOT/'build/release/Q26/RFQ'
BUNDLE=OUT/'A350-Q26-RFQ.zip'
BOOK=PATH/'RFQ/A350-Q26-RFQ.pdf'
INDEX=['交付范围','坐标与分组','配合面','气路和电路','回件格式']


def page(q,i,subtitle):
    q.begin('快换接口技术询价    /    '+str(i),INDEX[i-1],subtitle,
            'A350   /   Q26.1    ·    mm    ·    如有差异请列替代接口及影响。仅作技术及商务询价。请勿据此生产或发货。','Q26.1')
    assert q.num==i
    for j,label in enumerate(INDEX):
        x=13+79*j
        q.rect(x,268.5,78.,7.8,BK if i==j+1 else LG)
        q.text(x+39.,274.,f'{j+1:02d}    '+label,10.0,WT if i==j+1 else B,'Bold','C')
        go(q,x,268.5,78.,7.8,j+1)


def intro(q):
    page(q,1,'一台桌面六轴分拣站，腕端一套，夹具与吸具各一套。拟选 ATI QC-11 系列，优先确认可交付配置与装配界面。')
    photo(q,'Pair',13,38,223,125.44)
    q.text(13,171,'两工位的客户侧预排。快换件为外形示意。停靠后待工具盘一侧被提取。',10.05,T)
    q.tbl(13,177,[93,22,108],['询价组合','数量','说明'],[
      ('011M + 原厂接口、SIP、SQ','1','双路 PNP，配主侧适配器及线端'),
      ('011T 工具盘','2','共用一种机械基准，电气尾端不同'),
      ('M8M-011 / M8T-011','1 / 2','各含转接件、密封与紧固'),
      ('安装、堵头与维护包','1 批','请标明随附、选购和客户自备项')],h=12.4,size=10.1,pad=2.15,em=(0,))
    q.text(13,249,'请分列订货号、单价、交期、技术差异、认可状态和所需备品。允许先回关键可行性。',10.1,BK)
    q.text(13,258,'如现有产品不能配合，请直接标出不能满足的位置，并建议保留原厂结构的替代方案。',10.1,BK)
    q.band(243,38,164,'请优先确认','方案冻结前',R)
    step_list(q,243,49,164,[
      ('主盘与传感组件高度','A61 安装面至分离面需 39.90。接口组件 24.40，主盘有效 15.50。请核 SQ、密封、模块与出线位置。'),
      ('工具盘外缘能否用作定位','配 1.5 深的浅窝和一根 Ø3 销。另留中心检修通道。外缘尺寸为客户提案，请明确批量公差及定位许可。'),
      ('接合、拆装和安全','确认 16 退距、预接合偏差、锁球及信号状态、检修顺序和所需专用工具。执行器部分可整体卸下。'),
      ('气路及电气兼容','3、4 口分路真空，5 口正压。请核跨路差压、泄漏、停气和断电时的状态及保护。'),
      ('核对质量和工作条件','夹具侧约 0.601 kg，含工具盘和模块。工件及载具另加 0.402 kg。吸具约 0.473 kg，不含吸取物。请给出允许力矩、偏心、惯量和循环限制。')],42.5,sz=10.45)


def datum(q):
    page(q,2,'全部 STEP 采用相同右手坐标系。以 A61 正面中心为原点，X 向右，Y 沿腕轴指向工具，Z 指向工具靶片所在侧。')
    names=['腕端、安装件与预排螺钉','主盘侧预排气接头','主盘侧线管和模块出线','M4、M5 通道量规','接口组件禁入体','夹爪侧客户件','吸具侧客户件','夹爪位底座与线托','吸具位底座','夹爪位线托内的 22 路']
    use=['两工位共用','两工位共用','两工位共用','检查用，按侧选取','仅用于查 SIP','只配 Tool1','只配 Tool2','与 T1 同组','与 T2 同组','与 T1、Rack1 同组']
    g=fetch('RFQ/Stroke')['groups']
    assert list(g)==[*SETS,AUX]
    q.tbl(13,38,[55,20,79,70],['文件','个体','说明','用途'],[[k+'.step',g[k],n,u]for k,n,u in zip(g,names,use,strict=True)],h=11.42,size=10.2,em=(0,),pad=2.)
    note(q,13,169,224,41,'直接按原点载入，不再平移',
        '此询价压缩包的 Low1 已经转换到夹爪位局部系。Umbilical 为本版随腕线束。Index.csv 逐体列名称和空间范围。BOM 与内部构造均不以个体数为准。',V,MINT)
    note(q,13,215,224,47,'工具位二选一，分离方向为 +Y',
        '腕端固定，保持 Tool1 或 Tool2 连同相应客户工具及停靠座整体沿 +Y 相对退开。请查从接合到退开 16 的全程，含实际突出件、配线、接头和公差。',B,ICE)
    q.band(245,38,162,'轴向关键面','装配状态',B)
    q.tbl(245,50,[43,119],['Y 坐标','对应面'],[
      ('0.00','A61 前面，主接口安装基准'),
      ('24.40','SIP 组件与主盘安装基准'),
      ('39.90','主盘与工具盘分离面'),
      ('60.50','工具盘与 Q26A 贴面'),
      ('75.30','Q26A 对接滑板'),
      ('83.30','B / C 滑板出口面')],h=11.,size=10.25,em=(0,))
    note(q,245,133,162,59,'模型取舍',
        '供方请保留所有真实外廓、安装孔、定位销孔、模块、插接座和可能干涉的突出部。内部承压和锁紧构造可简化。T1 与 T2 均不含供方工具盘及模块。',OCHRE,STRAW)
    note(q,245,197,162,65,'安装件与量规',
        '螺钉与接头的示意形状可能按底孔缩径。量规按安装通道检查，不能当作最终配合尺寸。简化螺纹、合理插合和真实碰撞请逐项区分。以供方认可图为准。',R,PINK)


def surfaces(q):
    page(q,3,'下列均为试配要求。外缘定位和售后检修方式需原厂书面确认。所有尺寸以表面处理完成后的成品为准。')
    tab={r['feature']:r for r in read('RFQ/Stations')}
    q.tbl(13,38,[39,36,36,36,61],['代号','X','Y','Z','客户侧预排'],[
        [k,*[val(tab[k][key],5)for key in ('X_u','Y','Z_v')],name]for k,name in zip(
        ('AR','AD','AM1','AM2','AM3','AM4','TM1','TM2','TM3','TM4','TD','OP','TH'),
        ['Ø3 圆销孔','Ø3 削边销孔']+['M4×0.7']*4+['M5×16 穿板']*4+['Ø3 配合销','Ø50.10 浅窝','Ø26.60 通孔'],strict=True)],
        h=10.65,size=10.1,pad=1.65,align={1,2,3},em=(0,))
    note(q,13,193,208,69,'螺钉有效啮合与余深',
       'M4×25 预排夹持 18.6。M5×16 预排夹持 8.25，外伸 7.75。请说明两端倒角、有效牙长量法、允许锁入、最小保证余深、等级、垫片、扭矩和锁固。客户按有效牙长至少 7.50 且不触底的目标选配 M5，若无法满足请标出差异。',B,ICE)
    q.band(228,38,179,'外缘、销和检修','Q26A',V)
    step_list(q,228,49,179,[
       ('定位外缘','客户窝径 Ø50.10 ±0.015，唇高 1.50。建议工具盘外缘 Ø49.96 至 50.03。远离 M8 模块的一侧和两侧承担定心。'),
       ('请给出实际曲面','距贴面 0.25 至 1.35 需要连续可用外缘。在 Z = −20.5 处切掉靠模块的一段。请提供直段、倒角、跳动及与销孔的位置公差。'),
       ('单根定位销','客户销端 Ø3 g6，伸入目标 3.00 ±0.05。请确认工具盘孔径和深度。中心 Ø25 H8 位置不作定位特征。'),
       ('中央通道','滑板与末端执行器移开后，客户桥上沿轴线至工具盘贴面可留 Ø25.40 圆柱空间。请核原厂保护件、检修工具及无能量条件下的拆装顺序。'),
       ('拒配与替代','请对照 Q.REV 至 Q.DUTY 回复。如需独立适配件，请保持工具位与基准不变，注明新叠厚、允许载荷、交货状态及成本变化。')],42.4,sz=10.65)


def utilities(q):
    page(q,4,'气口处于封闭件上的实际位置、密封、允许插入深度和出线净空均需核实。插拔以断电为设计前提。')
    a=read('RFQ/Stations')[13:]
    q.tbl(13,38,[49,33,34,34,34],['位置','侧','X','Y','Z'],[
        [r['feature'],r['side'],*[val(r[k],3)for k in ('X_u','Y','Z_v')]]for r in a],h=10.29,size=10.05,em=(0,),pad=1.8,align={2,3,4})
    note(q,13,197,184,65,'气动接口初排',
       '主侧 3、4 分别供两路真空，5 供夹爪，锁定和解锁独立。请给出接口额定条件、有效供压范围、气质、流量、阀组切换、保持响应与 12 处闲口处理。线管服役半径、接头插深和扳手可达性需单独核实。',V,MINT)
    q.tbl(205,38,[27,47,72,56],['针','线芯','T1','T2'],[
        ('1','白','跨 2','绝缘'),('2','棕','跨 1','绝缘'),
        ('3','绿','独立隔离','跨 4'),('4','黄','独立隔离','跨 3'),
        ('5','灰','两开关电源正','绝缘'),('6','粉','闭合信号','绝缘'),
        ('7','蓝','打开信号','绝缘'),('8','红','两开关回线','绝缘')],h=10.65,size=10.15,em=(0,))
    note(q,205,140,202,55,'8 针模块与尾线',
       '颜色指拟选 T1 线束 Phoenix Contact 1404178。请按实际针号核对主侧与工具侧电气模块、转接座、插头朝向、额定电压电流、防护、联锁顺序及寿命。T2 仅跨 3 和 4 作工具识别。',B,ICE)
    note(q,205,201,202,61,'SQ 输出与状态表',
       '请按本次具体配置分别列出有工具锁定、未锁到底、无工具空锁、完全分离、失压和断线时的两路信号、检测滞后及允许控制时序。请注明主侧两根引线、原配插头与配对延长线的最大外形。',OCHRE,STRAW)


def answer(q):
    page(q,5,'所有答复文件放在同一目录。可附独立的报价单及交货清单。请标明申请人可以引用的正式发布版次。')
    q.tbl(13,38,[68,151,175],['文件名','交付内容','重点'],[
      ('SIP.step','装配在 A61 前面的原厂接口件、定位销与盖板','定位销朝 −Y。0 至 24.40 之间的装配空间。'),
      ('Master.step','主盘本体、M8 主侧组件、传感和有关安装件','保持接合坐标。密封、锁紧件保留最大干涉外形。'),
      ('Tool1.step','夹爪端工具盘及对应 M8 工具侧模块','由 39.90 面至 60.50 面。勿叠入 T1.step 中的客户件。'),
      ('Tool2.step','吸具端工具盘及对应 M8 工具侧模块','独立回传，坐标同 Tool1。两件相同时请注明。'),
      ('Return.csv','70 项技术回复，沿用本包所附文件','UTF-8，保留 12 列原列序，前六列不改。'),
      ('*.pdf','逐项依据，注明适用型号、日期、版次与批准状态','逐行写实际文件名和页码，使用可直接阅读的 PDF。')],h=13.35,size=10.15,em=(0,))
    note(q,13,137,193,59,'三值与确认',
        '三值填写名义数、保证下限、保证上限。只写十进制数字，小数点用英文句点，单位按原表。确认项填 Y 或 N，不能满足时在备注写差异。文字与确认项上下限均留空。',B,ICE)
    note(q,214,137,193,59,'文字与依据',
        '文字项请给出实际型号、方案或说明。依据列填写 PDF 文件名，不写路径。页码按 PDF 阅读器中从 1 起算的实际单页编号，不填印刷页签或页区间。',V,MINT)
    note(q,13,202,193,60,'装配状态',
        '四个模型均以毫米提供封闭实体，共用 02 页原点与轴向，不用最佳拟合。拆开文件后各自保持接合位置。请另报解锁或分离时最大突出量及必要的避让轨迹。',OCHRE,STRAW)
    note(q,214,202,193,60,'如有条件无法保证',
        '请直接列出待验证项、可提供的区间或推荐方案。首次可行性沟通可以只答关键问题。正式复核前请勿将客户试排的输入值直接抄作制造保证值。',R,PINK)


def book():
    OUT.mkdir(exist_ok=True,parents=True)
    q=Sheet(BOOK,'A350   /   Q26 快换接口询价','Q26')
    for op in (intro,datum,surfaces,utilities,answer):op(q)
    q.save()
    assert audit(BOOK)==5
    with fitz.open(BOOK)as f:
        assert len(f.get_toc())==5 and all(len(p.get_links())==5 for p in f)


def build():
    book();silent()
    transfer=fetch('RFQ/Stroke')
    with TemporaryDirectory(dir=OUT)as folder:
        p=Path(folder)
        items={k+'.step':file(k)for k in SETS}
        for k,src in items.items():
            assert transfer['files'][src.relative_to(PATH.parent).as_posix()]==sha(src)
        assert transfer['files'][file(AUX).relative_to(PATH.parent).as_posix()]==sha(file(AUX))
        normalized=p/'Low1.step'
        export_step([(key,unit,co)for _,key,unit,co in low()],normalized,adaptive=True)
        items[normalized.name]=normalized
        ix=read('RFQ/Index')
        count=0
        for key,src in items.items():
            rows=[r for r in ix if r['assembly']==Path(key).stem]
            for r,shape in zip(rows,sub(read_step(src,one=False)),strict=True):
                want=np.array([r[a+p0]for p0 in ('min','max')for a in 'XYZ'],float)
                assert np.max(abs(want-bbox(shape).flatten()))<.00012,(r,src)
                assert abs(float(r['mm3'])-adaptive_volume(shape))<max(.001,float(r['mm3'])*.0001)
                count+=1
        assert len(ix)==count==238
        items.update({k:PATH/'RFQ'/k for k in ('Stations.csv','Index.csv','Return.csv',BOOK.name)})
        assert len(read('RFQ/Return'))==70
        assert all(not any(list(r.values())[6:])for r in read('RFQ/Return'))
        hashes=''.join(sha(item)+'  '+k+'\n'for k,item in sorted(items.items()))
        with zipfile.ZipFile(BUNDLE,'w',8,compresslevel=7)as z:
            for k,it in sorted(items.items()):z.write(it,k)
            z.writestr('SHA256.txt',hashes)
        with zipfile.ZipFile(BUNDLE)as z:
            assert z.testzip()is None and len(z.namelist())==len(items)+1
            for k in items:
                d=z.read(k)
                assert hashlib.sha256(d).hexdigest()==sha(items[k])
                assert b'Users\\Administrator'not in d and b'E:/obs/'not in d
        print(BUNDLE.name,len(items)+1,count,BUNDLE.stat().st_size,sha(BUNDLE)[:14])

if __name__=='__main__':build()
