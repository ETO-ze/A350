"""Export bin contents, drawings and individual screw IDs for the Drive C6 snapshot."""
from collections import defaultdict,Counter
import json,re,math
from .screw_list import write,rows,ROOT,OUT,DR,sha,num,vec
from .screw_groups import Station,grouped
from .screw_packs import aux,qrtext,labelno,page,drive,from_to,PDF
from .screw_scenes import DIR
from .screw_labels import validate
import numpy as np

def caution(b):
    op=b.op
    if op=='OP-G3':return 'T13 单侧 0.35 仅为示例。按 R1 实配后重算夹持与旋入，再核左右行程。'
    if op=='F-CP01':return '只有 CP01-7 配小垫圈 FW6N，避开 C88。其他七处配 FW6。托板固定后再接线。'
    if op=='F-CP02':return '八处均配 FW6。先装 CA7，锁紧 CP02-5，再装 TE 和 AE1、AE3、AE4。'
    if op=='OP-F6':return '先做 S031。每颗实测伸出 3.0 至 3.2。快换主盘未装时锁紧六颗螺钉。若用 D61 量具，须清点并撤下临时件。'
    if op=='OP-F5':return '离机预装 A62Q 到 A61 的第 16、17 孔，核对出线窗口。此时 A61 尚未固定到 J6，留出扳手空间。'
    if op=='OP-F7':return 'M01 仅显示轴向范围。SIP 孔位、螺钉、装入路径和传感器均须按原厂认可图复核。'
    if op=='OP-E3':return '采用 R01-V 与 R04。四根 M3×20 替代四根底板短钉，不能在同一位置重复安装。'
    if op=='OP-E5':return '只在板孔处固定，核支柱平面及板边。保持两块板断电，确认板底焊点有余量。'
    if op in ('OP-E7','OP-E8'):return '金框、透明片与罩预装。内侧各一平垫和一只 M3 普通螺母，名义露端 0.6。'
    if op=='OP-E9':return '整理线束和护套，确认不被压住后再合盖。区分 M3×8 和窗口用的 M3×10。'
    if op=='OP-C2':return 'C61 盒体、C62 透明盖和垫片就位后量实厚。核对四处钉尾与托具下表面。'
    if op=='OP-C1':return ('在 S066 预装、S067 合盖后，用本袋四颗固定横梁到 PB1。先核对两端是否贴合。'if b.index==65 else 'C6 用 PB2L、PB3。离机预装横梁，查钩口与沉孔。螺钉头不能突出。')
    if op=='CP-D':return '定位视图已隐去槽盖。下槽开孔，清屑后从槽内锁到底板。槽盖须能独立取下。'
    if op=='CP-R':return '先将空导轨锁到底板，再卡装器件。核对导轨实厚和槽口，不要把器件当作承力点。'
    if op=='CP-T':return 'CP02-5 先锁。再将 TE 置于 CA7 上，使用正面 1、3 号孔。与背装 CA7 两钉分开。'
    if op=='CP-B'and b.first.part=='CA7':return '在挂板前从背面穿过 CP02，旋入 CA7 的 2、4 号孔。TE 在挂板后从正面安装。'
    if op=='CP-A'and b.first.start.startswith('FL'):return '安装图已取下滤芯。核实支架厚度和螺钉长度，先固定支架，再卡入滤芯。'
    if op=='CP-A'and b.first.start.startswith('EJ'):return '含 CA2 垫片。成品长 32。若用 35 毛坯改制，须按同一用量折算，复核端面和有效牙。'
    if op=='CP-F'and b.first.start=='DSR':return '四处通牙名义旋入等于板厚 6。逐处核实际夹厚、露端及板后退让。'
    if op=='F-T':return '由下向上穿入。杆头和螺母下各一片 FW8，FN8 在上。除下方套筒外另留上方反扳手空间。'
    if op=='H-L':return '夹层按 0.8 平垫加 10.25 硬限位合计。局部 Z = 0.25 为牙口。软衬不承担拉力。'
    if op in ('H-P','H-V'):return '从台下锁入 W30-F 底面，图孔深 8。软衬实配，装柜板及固定线端前留好工具位置。'
    if b.sku=='ATI-M5-16':return '仅限 M02 用 12.9 级。四颗逐一实测伸出 7.50 至 8.00。按厂商认可图确认材料与锁固。'
    if b.sku=='ISO-SH5-16':return '工具停放座用料。与 12.9 级工具盘专用料分袋，不能按长度合领。'
    if op=='OP-N1'and b.first.base=='WB1':return 'C6 共用两座 WB1。此图用正常位置，外圈试验位另查 W01E 第 67 至 70 孔。'
    if op=='OP-V8':return 'E 版立柱采用三组 V07、V08。先试夹光学线，核对弯曲过渡和插头尾部。'
    if b.first.note:return b.first.note.replace('。轴向无挡件','').rstrip('。')+'。'
    if b.first.part.startswith(('RS','RU')):
        return '按来料孔序及实际有效牙深复核。另备承托，确认座面与定位面清洁，按对应部件的紧固要求执行。'
    if b.first.part in ('A61','A62Q'):return '按快换认可图与本机出线方向核对。确认压合面、端部露出和邻近线槽空间。'
    if b.first.op=='OP-W1':return '先将 W01E 独立支撑，四处从背面沉孔进入。头部须沉入，校核四柱高度差。'
    return ''

def positions(a,bags):
    bins=[];items=[];record=[];pick=[];supply=defaultdict(list)
    labels=json.loads((DIR/'leaders.json').read_bytes())
    views=json.loads((DIR/'main.json').read_bytes())
    assert len(bags)==len(labels)==len(views)==111
    clear=[];areas=[];context=[]
    for b,v in zip(bags,views,strict=True):
        assert b.ids==list(v['coverage'])==list(v['exploded'])
        for key in v['instances']:
            if key not in b.ids:
                raw=key[3:].removeprefix('Patch-')
                instance,_,code=raw.partition('_')
                if not code:
                    code=instance if instance in a.make else ''
                    if not code and key.startswith(('04/','05/'))and instance.split('-')[0]in a.make:code=instance.split('-')[0]
                context.append([b.code,page(b),key,instance,code])
        sub=labels[b.code];lower=validate(np.array(sub['labels']),np.array(sub['centres']),sub['radius'])
        clear.append(lower);areas.extend([*v['coverage'].values(),*v['exploded'].values()])
        many='待快换认可图'if b.notice else'首件试配'
        extra=aux(b)
        bins.append([b.code,page(b),labelno(b),b.sector,b.name,b.op,b.title,b.sku,b.label,b.quantity,drive(b.first),
                    extra,many,' '.join(b.codes),' '.join(t.ref for t in b.screws),qrtext(b),caution(b)])
        for k,n in b.stock.items():supply[k].append((b.code,n))
        for t in b.screws:
            record.append([b.code,page(b),t.item,t.ref,t.sku,t.grip,t.thread,t.tail,*['']*11])
            items.append([b.code,page(b),t.item,t.ref,t.sku,b.label,drive(t),t.start,t.base,t.target,t.part,t.bore,
                         t.grip,t.thread,t.tail,t.depth if t.depth is not None else'',
                         ' '.join(t.extras),t.test,round(t.dpos,8),t.step,
                         *vec(t.seat),*vec(t.axis),*vec(t.entry),*vec(t.tip),
                         '待快换认可图'if t.held else'首件试配',t.src,t.note.replace('。轴向无挡件','')])
    assert min(areas)>0 and len(areas)==1038
    p=sorted(a.counts,key=lambda k:(not k.startswith('ISO'),k))
    for k in p:
        n=sum(j for b,j in supply[k]);assert n==a.counts[k]
        name=a.buy[k]['名称或规格']
        pick.append([k,name,n,len(supply[k]),'  '.join(f'{b}×{qty}'for b,qty in supply[k]),'', ''])
    write(OUT/'Context.csv','袋号 图页 STEP 实例 对应件',context)
    write(OUT/'Bags.csv','袋号 图页 标签页 区号 区域 工位 作业 SKU 规格 数量 工具 配件 条件 图号 螺钉位号 二维码 装配提示',bins)
    write(OUT/'Picking.csv','SKU 采购规格 C6数量 袋数 袋号与数量 实发 复核',pick)
    write(OUT/'Places.csv','袋号 图页 项 位号 SKU 规格 工具 入口实例 入口件 接收实例 接收件 孔号 夹持_mm 名义旋入或螺母高_mm 名义露端_mm 图孔深_mm 配件 位置依据 差值_mm STEP 帽下X 帽下Y 帽下Z 工具向X 工具向Y 工具向Z 牙口X 牙口Y 牙口Z 螺尾X 螺尾Y 螺尾Z 条件 原表 注记',items)
    write(OUT/'Record.csv','袋号 图页 项 位号 SKU 名义夹持_mm 名义旋入或螺母高_mm 名义露端_mm 机号 批次与等级 实际夹持_mm 实际旋入或螺母高_mm 实际露端_mm 有效牙深_mm 依据与设定 防松与工具 结果 复核 日期',record)
    return dict(bags=len(bins),locations=len(items),screw_skus=len(set(t.sku for t in a.install.values())),
         inventory_lines=len(pick),pieces=sum(a.counts.values()),conditional_attachments=sum(t.held for t in a.install.values()),
         locations_by_method=dict(Counter(t.test for t in a.install.values())),
         largest_datum_comparison_mm=max(round(t.dpos,8)for t in a.install.values()),
         views=len(bins)*2,visible_screw_instances=len(areas),minimum_screw_pixels=min(areas),
         minimum_leader_clearance_on_paper_mm=round(min(clear),5),cover_pages=bags[0].index+7,
         input_step=json.loads((DR/'Readback.json').read_bytes())['step_sha256'],
         label_sha256=sha(PDF),scope='C6 only. Table quantities include paired hardware. Position and closure checks do not validate torque or purchased threads.')
def main():
    a=Station().run()
    r=positions(a,grouped(a))
    (OUT/'Inventory.json').write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    print(r)
if __name__=='__main__':main()
