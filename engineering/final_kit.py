"""Prepare or verify a small set of blank, offline first-article records.
No control, simulated measurements, or signing logic. Only stdlib needed.
"""
from .final_verify import ROOT,V,hold,safe,digest,get,test
from zipfile import ZipFile,ZipInfo,ZIP_STORED
from pathlib import Path
import io,csv,hashlib

OUT=V/'Records/BenchKit.zip'
COMMON='试验编号 机号 设计版本 固件版本 日期时间与时区 仪器与校准编号 工况 测量不确定度'.split()
END='判据来源 原始记录相对路径 偏差及处置 复测编号 记录人 见证人 结果'.split()
FORMS=[
 ('09','01-Protection','独立保护与承托',['防坠','防意外重启','保护停止','失气保持'],
    '隔离与承托条件 保护回路版次 负载_g 事发前状态 保护触发记录 停止时间_ms 末端位移_mm 掉落或甩出 风险消除依据'),
 ('10–11','02-Power','供电与温升',['母线','消能组件','驱动器','线束与端子'],
    '测试点 电源与限值 环温_C 周期_s 占空比_pct 运行时间_min 电流有效值_A 峰值电流_A 最低电压_V 最高电压_V 最高温度_C 温升_K 保护响应'),
 ('12–13','03-Stop','六轴停机送达',['J'+str(k)for k in range(1,7)],
    '总线 节点地址 事件号 统一时基 使能状态 请求时刻_us TX确认或取消 仲裁记录 帧到达_us 应答时刻_us 驱动状态变化_us 机械停止_us 停止位移_deg 失能后支承状态'),
 ('14','04-Dock','快换与在座',['T1','T2'],
    '座号 配对号 空腕或带具 进退方向 循环号 横向偏差_mm 倾角_deg 扭转_deg 端面间隙_mm D04行程_mm 在座反馈 锁紧反馈 工具编码 退出净空_mm'),
 ('15','05-Hook','合爪与提起',['内圈','外圈'],
    '盒号 工具质量_g 载具质量_g 净载_g 偏心XYZ_mm 左侧隙_mm 右侧隙_mm 指间距_mm 夹持力_N 盒体滑移_mm A21变形_mm A31变形_mm 闭合反馈时刻_ms 载具离座时刻_ms 载具在位的独立证据 左指支承_N 右指支承_N 释放后姿态'),
 ('16','06-Vacuum','两路负压与在位',['杯1','杯2'],
    '同步事件号 工件质量_g 表面条件 上游表压_kPa 唇口表压_kPa 压力开关状态 IN6 工件在位的独立证据 故障或异常 发现时刻_ms 输出状态 失能后保留情况'),
 ('17–19','07-Placement','视觉和落座',['T1','T2'],
    '图像号 标定版次 工位号 实测基准XYZ_mm 实测偏航_deg 观测XYZ_mm 观测偏航_deg 整数命令XYZ_um 整数偏航_mdeg 最终位姿 工具端偏差_mm 四侧间隙_mm 底面接触 放置后独立在位证据'),
 ('20','08-Cycle','整机负载与重复性',['标准循环','外圈工位'],
    '载具与工具号 工具质量_g 净载_g 总悬挂质量_g 质心位置_mm 水平半径_mm 腕高_mm 循环号 周期_s 起始位姿 实测落点XYZ_mm 偏航_deg 最大关节温度_C 线束最小余量_mm 接触或失误'),
 ('21','09-Assist','可选 S48',['助力'],
    '支架版次 支点实测坐标_mm 气弹簧标识 温度_C 行程_mm 输出力_N 最小机械余量_mm 失效承托证据 重新标定记录')]
GUIDE="""A350 · C6 / Q26.1    首件记录包    HOLD

此包只含空白记录及索引。尚无实物合格结论。请解压到新的机号目录，保留源文件。
先阅读工程 verification/Final/README.md 与整机报告。由具备条件的人员确定现场风险控制、
独立保护、试验范围和适用判据。此包不包含调试许可、上电步骤、运动命令或任何实测值。

01-FirstArticle.csv 是 21 项总表，使用参考资料列查找工程原文件及 V01 至 C02 的原表。
02-Index.csv 逐一对应原表的来源、文件指纹和包内位置。原表按原始编码、原始列顺序保留。
03-Measurements 为补充记录。每个对象只预置一行，按试验或事件增加副本，预置行数不代表样本量。
04-Sources 是原表。05-Raw 可按试验编号另建原始文件目录。用相对路径指向波形、照片和仪器原始记录。

时间基准、正负方向、参考面与量纲请在原始记录中标明。缺测留空，未检出与零值要区分。
双总线按同一时基关联主机请求、发送状态、驱动反馈与机械停止。压力按表压带符号记录。
闭合信号、盒子离座和真正承载分别记录。工具、载具与净载分开称量。分开记录 Drive 与 S48。
没有采用的选装项记录适用性及依据。试验异常、偏差处置和复测均保留独立记录，不覆盖原记录。
不能将模型限值、估算结果或软件返回码填入实测栏。填写完整不会自动解除 HOLD。
"""
def csvfile(rows):
    f=io.StringIO(newline='')
    csv.writer(f,lineterminator='\r\n').writerows(rows)
    return f.getvalue().encode('utf-8-sig')
def contents():
    h=hold()
    test(not h['physical_acceptance'],'master changed')
    files={'00-Start.txt':GUIDE.encode('utf-8-sig'),'01-FirstArticle.csv':(V/'Records/FirstArticle.csv').read_bytes()}
    index=[['编号','用途','包内路径','工程相对路径','原始文件_SHA256']]
    for row in get('Records/Existing'):
        orig=safe(ROOT,row['file']);key=row['id']
        dest='04-Sources/'+key+'-'+orig.name
        files[dest]=orig.read_bytes()
        index.append([key,'原表',dest,row['file'],digest(orig)])
    for tag,key,title,things,fields in FORMS:
        name='03-Measurements/'+key+'.csv'
        head=['验收项','对象']+COMMON+fields.split()+END
        test(len(head)==len(set(head)),'duplicate columns',key)
        files[name]=csvfile([head]+[[tag,x]+['']*(len(head)-2)for x in things])
        index.append([tag,title,name,'',hashlib.sha256(files[name]).hexdigest()])
    files['02-Index.csv']=csvfile(index)
    return files
def check_package():
    expected=contents()
    with ZipFile(OUT)as z:
        test(z.namelist()==sorted(expected) and z.testzip()is None,'empty record kit')
        for name,b in expected.items():test(z.read(name)==b,'kit source changed',name)
    return len(expected)
def main():
    files=contents()
    with ZipFile(OUT,'w',compression=ZIP_STORED)as z:
        for name,b in sorted(files.items()):
            info=ZipInfo(name,(2027,1,1,0,0,0));info.create_system=0
            z.writestr(info,b)
    print(check_package(),'files, including',len(FORMS),'supplemental templates, no results')
if __name__=='__main__':main()
