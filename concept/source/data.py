from arm import *
import shutil,urllib.parse as url
def save(file,rows):
 with (OUT/file).open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f).writerows(rows)
budget=[
('J1、J4、J5','RS00 双编码器 · CAN 2.0',3,598,598,'标价，底座 / 前臂旋转 / 腕俯仰'),
('J2','RS03 双编码器 · CAN 2.0',1,999,999,'标价，肩俯仰'),
('J3','RS06 双编码器 · CAN 2.0',1,849,849,'标价，肘俯仰'),
('J6','RS05 双编码器 · CAN 2.0',1,499,499,'标价，工具滚转'),
('结构','铝合金承力件、关节支承、框架、底板和打印护盖',1,1000,1800,'预估，按样件加工报价更新'),
('换具','自锁主盘、两只工具盘、双座解锁机构与检测',1,550,1100,'预估，自研样机，未含成品工业快换器采购'),
('末端','小型平行夹爪、吸盘、泵、阀、压差检测和 ESD 托片',1,650,1350,'预估，含首套气路'),
('视觉','500 万像素相机、定焦镜头、漫射灯、支架和标定板',1,500,1050,'预估，先用现有电脑'),
('供电和防护','动力及逻辑电源、分路保护、再生处理、防坠、独立停机和围挡',1,1200,2600,'初步预留，具体由风险评估和选型决定，非认证报价'),
('接口','外接工具 I/O、短线束、接口保护及线缆固定',1,360,760,'预估，不含已有 S2'),
('调试','备件、样件返工和夹具',1,400,900,'预估，不含人工、运费、开发设备及认证')]
tot=[sum(t[2]*t[j]for t in budget)for j in [3,4]]
print("Updated budget:",tot)
save('Budget.csv',[['项目','候选规格','数量','低单价_元','高单价_元','低小计_元','高小计_元','口径']]+[[i,n,c,l,h,c*l,c*h,m] for i,n,c,l,h,m in budget]+[['合计','已有 S2 和视觉电脑','','','',*tot,'按 2026-12-08 规格册标价及工程预估，非实时成交价']])
mass=[('上臂及支架',300,105),('J3 RS06',621,210),('前臂件',230,305),('J4 RS00',310,320),('J5 RS00',310,400),('J6 RS05',243,466),('腕架',130,430),('工具总成',280,534),('有效载荷',300,580),('线束等效',100,300)]
save('Loads.csv',[['部件','质量_g','从肩心起算的水平坐标_mm','J2_Nm','J3_Nm','J5_Nm']]+[[n,m,x,*[round(9.81e-6*m*max(x-a,0),6)for a in [0,210,400]]]for n,m,x in mass])
links={
'原作者视频':'https://www.bilibili.com/video/BV12341117rG/',
'Dummy-Robot':'https://github.com/peng-zhihui/Dummy-Robot',
'MoveL 与 MoveJ 实现':'https://github.com/peng-zhihui/Dummy-Robot/blob/84453f1391c4442b5387a799571b7f67418afa2d/2.Firmware/Core-STM32F4-fw/Robot/instances/dummy_robot.cpp#L61-L159',
'Ctrl-Step 协议':'https://github.com/peng-zhihui/Dummy-Robot/blob/84453f1391c4442b5387a799571b7f67418afa2d/2.Firmware/Ctrl-Step-Driver-STM32F1-fw/UserApp/protocols/interface_can.cpp#L86-L106',
'S2 接口定义（私有）':'https://github.com/ETO-ze/RoboBridge-G4/blob/s2/docs/Functions.md',
'OpenCV 相机标定':'https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html',
'平面单应变换':'https://docs.opencv.org/4.x/d1/de0/tutorial_py_feature_homography.html',
'ATI 快换原理参考':'https://www.ati-ia.com/Library/documents/QC-001_Flyer.pdf',
'机器人系统风险资料':'https://www.osha.gov/otm/section-4-safety-hazards/chapter-4',
'GitHub 许可说明':'https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository'}
for k,r in json.loads(Path('manuals.json').read_text(encoding='utf8')).items():
 if k=='RS02':continue
 links['灵足 RS 规格册 2026-12-08' if k=='catalog' else k+' 中文手册 261023']='https://github.com/RobStride/Product_Information/blob/500f0ff470bcde4050efdabd37adabc5b977c3c9/'+url.quote(r['path'])
Path('links.txt').write_text('　·　'.join('<a href="'+u+'" target="_blank" rel="noopener">'+n+'</a>' for n,u in links.items()),encoding='utf8')
(OUT/'References.md').write_text('# 设计依据\n\n'+'\n\n'.join('- ['+n+']('+u+')'for n,u in links.items()),encoding='utf8')
Path('cost.txt').write_text(''.join(f'<tr><td>{i}</td><td>{n}</td><td>{c}</td><td>{c*l:,}'+(''if l==h else f'–{c*h:,}')+'</td></tr>'for i,n,c,l,h,m in budget),encoding='utf8')
