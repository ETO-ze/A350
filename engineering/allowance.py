"""One cell KIT planning envelopes, not bids, expected prices or a commissioning budget.
Change explicit assumptions here; never prefill prices in the quotation files.
"""
from decimal import Decimal as D
from .procurement import OUT,rows,save,fmt

def main():
    lines=rows('procurement/Variants.csv')
    all_items={x['SKU']:x for x in lines}
    costs=rows('procurement/Catalogue.csv')
    board=sum(D(x['预算小计_元'])for x in rows('procurement/Boards.csv'))
    assigned={};result=[]
    def group(section,label,keys,basis,number,low,high,reason):
        keys=list(keys)
        assert keys and len(set(keys))==len(keys),label
        for k in keys:
            assert k in all_items and k not in assigned,(label,k)
            assigned[k]=label
        q=D(str(number));lo=D(str(low));hi=D(str(high))
        assert 0<lo<=hi and q>0
        result.append([section,label,len(keys),basis,*map(fmt,(q,lo,hi,q*lo,q*hi)),reason])
    def pick(*sections):
        return [k for k,r in all_items.items()if k not in assigned and r['分类']in sections]
    for currency,name,lo,hi in [('USD','六轴关节','6.8','7.5'),('EUR','相机镜头与静态线','7.5','8.5')]:
        members=[x for x in costs if x['币种']==currency]
        amount=sum(D(x['参考单价'])*D(all_items[x['SKU']]['KIT'])for x in members)
        group('目录折算',name,[x['SKU']for x in members],currency,amount,lo,hi,'原币见 Catalogue.csv。两档均为预算假设汇率，不含跨境费用。')
    group('板件','双板装机元件',pick('板上元件'),'装机预算元',board,1,1,'Boards.csv 原工程分板相加。未加采购倍数和损耗。')
    group('板件','制板与装联',[*pick('裸板'),'LAB-S2','LAB-FIO'],'种板',2,250,1100,'含两种板的打样、工装、焊接和初检，假设按种平摊。')
    for label,cats,lo,hi,desc in [
        ('快换总成和线缆','快换',18000,60000,'一主二从、SQ、M01、三件电气模块、线端与封堵。无原厂价，最需先询。'),
        ('交叉滚子轴承','轴承',2000,6000,'RU42 和 RU85 各一。'),
        ('夹爪吸盘和检测','末端',1800,5000,'T1 和 T2 成品件及检测，独立计算定制加工。'),
        ('光源与触发','视觉',3000,10000,'环形灯、控制器和延长线。'),
        ('配电板外购件','配电',6000,17500,'两只电源、再生模块、熔断器件、五只继电器、两组独立并载、端子和小型附件。'),
        ('气动板外购件','配气',4000,11500,'真空发生、阀、压力检测、气接件和过滤器，气源单列。'),
        ('连接、标贴和小五金','盒内线 现场线 气管 标识 线端 通信 装配辅料 紧固件 控制盒 调试',2000,6500,'不重复计入快换成品线。含手边可能已有的探针及诊断工具。'),
        ('方管、导轨和线槽','型材',800,2200,'按一台 F 台架、CP 和双盒排料。')
    ]:
        group('成套预留',label,pick(*cats.split()),'套',1,lo,hi,desc)
    def make(label,keys,lo,hi,reason):
        group('加工预留',label,keys,'件',sum(D(all_items[k]['KIT'])for k in keys),lo,hi,reason)
    make('大板精铣',['MAKE-W01E','MAKE-W30-F'],1600,4500,'含板料、基准精铣及孔。双工位台面按两块平均。')
    make('柜板制孔',['MAKE-CP01','MAKE-CP02','MAKE-R01-V'],500,1500,'两块柜板和柜装接线板，含材料及表处。')
    for method,lo,hi in [('CNC',130,440),('车铣',55,190),('机加工',50,150),('切割',22,90),('FDM',12,55),('SLS',40,160),('MJF',180,550),('按实测厚度选配',20,80)]:
        keys=[k for k in pick('加工件')if all_items[k]['名称或规格'].endswith(' · '+method)]
        make(method if method!='按实测厚度选配'else'T13 调整片',keys,lo,hi,'承盒按一件含 MJF、清粉和精修。'if method=='MJF'else'按本工艺件数分摊材料、编程、加工和表处，含首件。复杂度差异以逐图询价替换。')
    group('工时预留','台架装焊',['LAB-F'],'批',1,1800,5500,'含下料钻孔、装焊、找平、涂装和检验。')
    group('工时预留','线束和接线',['LAB-PATCH'],'小时',48,75,200,'按 6 个工日，含下料、成端、线标与逐芯验收。')
    group('工时预留','机构和柜板总装',['LAB-ASSEMBLY'],'小时',80,90,240,'按 10 个工日，含分组装配、配磨和记录。')
    for k in pick('现场范围'):assigned[k]='现场另计'
    assert set(assigned)==set(all_items),set(all_items)-set(assigned)
    assert sum(v=='现场另计'for v in assigned.values())==14
    save('Allowance.csv','口径 预算项目 料号行数 基数单位 基数 下档假定费率 上档假定费率 下档_元 上档_元 依据或假设'.split(),result)
    save('Allocation.csv','SKU 预算项目'.split(),assigned.items())
    for key in (*dict.fromkeys(x[0] for x in result),'合计'):
        data=[row for row in result if key=='合计'or row[0]==key]
        print(key,sum(r[2]for r in data),*[sum(D(r[i])for r in data)for i in (7,8)])
if __name__=='__main__':main()
