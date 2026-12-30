"""Local cost scenarios for one Q26 build. No current quotes."""
from collections import Counter
from decimal import Decimal as D
import json
from .q26_supply import ROOT,OUT,PATH,SELECTIONS,read,out,sha,n

def report():
    original=read(ROOT/'procurement/Allowance.csv')
    assert len(original)==25
    rates=[]
    for i,r in enumerate(original):
        rates.append((r['预算项目'],r['基数单位'],D(r['下档假定费率']),D(r['上档假定费率']),r['依据或假设']))
    rates.extend([
      ('YT1 三只插座','估算元',D(1),D(1),'YT1 手工焊接，线端 14 只压接端子等计入连接与辅料。'),
      ('QDP 选配与精磨','件',D(55),D(190),'套用项目车铣平均费率，少量精磨需另询最低收费。')])
    rates[3]=('三块裸板与装联','块',*rates[3][2:4],'按原项目每板费率预留。YT1 只需手焊，实际按报价替换。')
    rates[4]=('快换组件和线缆','套',*rates[4][2:4],'沿用原项目预留。SQ 定制、双侧适配与快换系统均待正式报价。')
    rates[6]=('夹爪、吸具和检测','套',*rates[6][2:4],'更换两只磁性开关并加入调节件。按原组件范围预留。')
    rates[10]=('连接、标记及小五金','套',*rates[10][2:4],'沿用旧范围，含新增紧固、压接、P0 增量和散项。工具接插件不得重复计。')
    rates[12]=('大板精铣','件',*rates[12][2:4],'W01E 与 W30-F 两块，含板料、基准与孔。')
    rates[13]=('柜板制孔','件',*rates[13][2:4],'CP01、CP02、R01-V 三板。')
    for i in range(14,22):
        k,u,a,b,_=rates[i]
        rates[i]=(k,u,a,b,'按本版独立图号数量重新计数，项目平均单价用于规划。')
    counts={}
    each=read(OUT/'Variants.csv')
    ref=read(ROOT/'procurement/Catalogue.csv')
    board=sum(D(t['Unit_CNY'])*D(t['Qty'])for t in read(ROOT/'hardware/YT1/Assembly/BOM.csv'))
    assert board==11
    for m in SELECTIONS:
        active=m in SELECTIONS[:2]
        raw=[D(0)]*len(rates)
        if active:
            raw[:12]=[D(r['基数']) for r in original[:12]]
            raw[3]=D(3)
            raw[22:25]=[D(t['基数'])for t in original[22:25]]
            raw[25]=board
            for i,k in enumerate(('USD','EUR')):
                cost=sum(D(t['参考单价'])*D(next(z[m]for z in each if z['SKU']==t['SKU']))for t in ref if t['币种']==k)
                assert cost==raw[i],(k,cost)
        part=ROOT/'fabrication/Q26'/(m if active else 'Tools')/'Parts.csv'
        qty=Counter()
        for t in read(part):
            if not active and int(next(x[m]for x in each if x['SKU']==t['采购号']))==0:continue
            method=t['工序']
            qty[t['图号']]+=int(t['数量'])
            if t['图号']in ('W01E','W30-F'):i=12
            elif t['图号']in ('CP01','CP02','R01-V'):i=13
            elif t['图号']=='QDP':i=26
            elif method in ('方管','导轨','线槽'):continue
            else:i={'CNC':14,'车削':15,'车铣':15,'机加工':16,'切割':17,'FDM':18,'SLS':19,'MJF':20,'实配':21}[method]
            raw[i]+=D(t['数量'])
        assert sum(raw[12:22])+raw[26]==sum(qty.values())-(40 if active else 0),m
        counts[m]=raw
    result=[]
    for i,(k,u,a,b,note)in enumerate(rates):
        result.append({'预算项目':k,'基数单位':u,'较低费率':n(a),'较高费率':n(b),**{m:n(counts[m][i])for m in SELECTIONS},'说明':note})
    out(OUT/'Allowance.csv',result)
    sums={}
    for m,base in counts.items():
        sums[m]=[n(sum(base[i]*rates[i][k]for i in range(len(rates))))for k in (2,3)]
    refs=[OUT/(s+'.csv')for s in ['Allowance','Variants','Places','Bags','Delta']]+[PATH/('Build/'+s+'.csv')for s in ['Cut','Stock','Lines']]
    meta=dict(model='Q26.1',currency='CNY',basis='原项目目录与费率假设，按本版实际加工清单重算。不含 14 项现场费用、气弹簧整支询价及新增定制溢价。未取得报价。',
            scenario=sums,sources={p.relative_to(ROOT).as_posix():sha(p)for p in refs})
    (OUT/'Selection.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(sums)

if __name__=='__main__':report()
