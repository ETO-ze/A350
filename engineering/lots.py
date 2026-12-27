"""Separate dry-fit and PCB samples from dependent work. Quantities partition one KIT."""
from .procurement import rows,save,VB
from collections import Counter
from decimal import Decimal as D

def main():
    rfq=rows('procurement/RFQ.csv')
    catalog={r['SKU']:r for r in rfq}
    budget=Counter({k:D(r['KIT备料'])for k,r in catalog.items()})
    lots=[]
    def add(name,parts):
        for k,n in parts.items():
            r=catalog[k]
            assert n and n<=budget[k],(name,k,n,budget[k])
            budget[k]-=n
            lots.append([name,k,r['名称或规格'],r['单位'],n,r['条件'],r['依据']])
    add('01 双板单独制样',{k:n for k,n in budget.items() if k.startswith(('LAB-S2','LAB-FIO','PCB-','IC-'))})
    # T12 screws are separate from the screws fixing P16.
    add('02 气爪和钩指实配',{'OEM-MH16':1,'MAKE-T12':2,'ISO-SH3-10':4,'SHIM-T13':2})
    piece={('ISO-'if x['part'].startswith('SH')else'MAKE-')+x['part']:int(x['qty'])for x in rows(VB)if x['variant']=='P11'}
    add('03 P11 单座试配',{**piece,'MAKE-W11':1,'MARK-ID11':1})
    add('04 B99 单座试配',{'MAKE-PB1':1,'MAKE-PB2':1,'MAKE-PB3':1,'ISO-SH2.5-10':4,'ISO-SH3-6':4,
        'ISO-SH3-8':2,'PN3':8,'MAKE-WB1':1,'PB4-13':1,'PB4-14':1,'PB4-15':1})
    add('05 六槽载具和试重',{'MAKE-C61':1,'MAKE-C62':1,'MAKE-C63':4,'MAKE-P14':6,
        'MAKE-PB1':1,'MAKE-PB2L':1,'MAKE-PB3':1,'ISO-SH2.5-10':4,'ISO-SH3-12':4,
        'ISO-SH3-8':2,'PN3':4,'MAKE-WB1':1,'PB4-13':1,'PB4-16':1})
    add('06 主从盘接口询价',{k:n for k,n in budget.items() if catalog[k]['分类']=='快换'})
    add('07 其余物料和工序',{k:n for k,n in budget.items()if n and not k.startswith('SITE-')})
    add('08 现场集成',{k:n for k,n in budget.items() if n})
    assert budget.total()==0
    assert len({x[1] for x in lots})==len(catalog)
    save('Lots.csv','备料分组 SKU 名称或规格 单位 数量 条件 依据'.split(),lots)
    print(Counter(x[0]for x in lots))
if __name__=='__main__':main()
