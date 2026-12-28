"""Freeze the checked C6 lookups as a small portable standard-library index."""
from .station_order import ROOT,DR,OUT,read,digest
from collections import defaultdict,Counter
from decimal import Decimal
from a350 import handbook as bench
from a350.plug import Kit
from a350.stages import Stages
import json,gzip
B=DR/'Bench'
STOCK=ROOT/'procurement/Drive'
FAB=ROOT/'fabrication/Drive'
def tag(a,n):return a+str(n).zfill(2)
def unique(seq):return list(dict.fromkeys(seq))
def save(d,p):
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
def assemble():
    catalog=Stages()
    pins=Kit()
    keys=defaultdict(list);items=[];bags={};pages={};where={}
    kinds=Counter()
    def add(kind,tokens,name,detail,page):
        refs=unique(where[t]for t in page if t)
        idx=str(len(items))
        assert refs and kind in bench.GROUPS
        items.append([kind,name,detail,refs]);kinds[kind]+=1
        for value in unique(bench.norm(t)for t in tokens if t):
            keys[value].append(idx)
    for row in read(B/'Pages.csv'):
        gl,code,sub,title,src,n=row
        f=tag(code,sub);g=int(gl)
        assert f not in where
        label=code+' '+sub.zfill(2)
        where[f]=g;pages[g]=[label,title,src]
        add('page',[f,label],label+'    '+title,src,[f])
    assert len(pages)==580
    detail={k:[d['详图']for d in catalog.details.values()if k in d['关联卡'].split()]for k in catalog.card}
    tobag={r['袋号']:tag('CS',int(r['袋图页']))for r in catalog.bag.values()}
    for k,r in catalog.op.items():
        card=r['卡号'];f=r['前序']or'独立准备'
        deck=[card,*detail[card]]+[tobag[u]for u in r['袋号'].split()]
        info=['前序  '+f,r['操作'],r['核对']]
        if r['移交']:info.append('移交  '+r['移交'])
        if r['待快换认可图']:info.append('待快换认可图  '+r['待快换认可图'])
        add('op',[k],k+'    '+r['名称'],'\n'.join(info),deck)
    for k,r in catalog.bag.items():
        add('bag',[k],k+'   '+r['规格']+' ×'+r['数量']+'    '+r['工序']+'    '+r['工具'],
            '    '.join(u for u in [r['SKU'],r['配件'],r['条件'],r['装配提示']]if u)+'\n'+r['螺钉位号'],
            [tobag[k],r['卡号'],*detail[r['卡号']]])
        bags[r['二维码']]=k
    for k,r in catalog.place.items():
        name=r['位号'];b=r['袋号'];w=catalog.op[r['工序']]
        a=catalog.screw(k)
        desc=[r['入口件STEP']+' → '+r['接收件STEP'],r['条件']+'    '+r['工具']+'    '+r['配件'],w['核对']]
        ext=[]
        if '临时摆放'in a:
            t=a['临时摆放']
            desc+=[t['参考直段']+'。'+t['限制']]
            if t['让开']:desc+=['先挪开    '+'  '.join(t['让开'])]
            ext+=[t['穿线页']]
        if any(u['分类']=='VENDOR'for u in catalog.contacts.get(k,[])):desc+=['待供应商确认整颗退钉和安装方法。']
        add('bolt',[name],name+'    '+b+'    '+r['规格']+'    '+r['工序'],'\n'.join(i.strip()for i in desc),
            [r['卡号'],tobag[b],*ext,*detail[r['卡号']]])
    for k,r in catalog.body.items():
        add('step',[k],r['STEP']+'    '+r['工序']+'    '+catalog.op[r['工序']]['名称'],
            '    '.join(t for t in [r['用途'],r['袋号'],r['位号']]if t)+(
            '\n装好后挡住  '+' '.join(sorted(catalog.bybody[k])) if k in catalog.bybody else''),
            [r['卡号'],tobag.get(r['袋号']),*detail[r['卡号']]])
    sku=defaultdict(list)
    for r in catalog.bag.values():sku[r['SKU']].append(tobag[r['袋号']])
    for r in read(FAB/'Parts.csv'):
        target=[tag('DM',n)for n in range(int(r[11]),int(r[12])+1)]
        sku[r[1]].extend(target)
        add('part',[r[0],r[1]],r[0]+'    '+r[5]+'    '+r[1],
            ' / '.join([r[6],r[7],r[10],'C6 数量 '+r[23],'图示孔位 '+r[13],r[25]]),target)
    # A purchased SKU may be drawn from several workstations. Sum the full
    # trace, then reconcile every configuration to the published roll-up.
    for item in catalog.place.values():
        for part in item['配件'].split():
            sku[part].append(tobag[item['袋号']])
    trace=defaultdict(list)
    for row in read(STOCK/'Trace.csv'):trace[row[0]].append(row)
    totals=read(STOCK/'Variants.csv')
    variants={r[0]:r for r in totals}
    assert len(variants)==len(totals)==465 and set(variants)==set(trace)
    for key,v in variants.items():
        for col in range(5,16):
            assert sum(Decimal(r[col+2])for r in trace[key])==Decimal(v[col]),(key,col)
    assert sum(Decimal(r[14])>0 for r in totals)==451
    for r in read(STOCK/'RFQ.csv'):
        key=r[0];v=variants[key]
        assert len(v)==18 and r[3]==v[4]
        dest=sku.get(key,['DM03'])
        top=('C6 净用量 '+v[14]+' '+r[3]+'    '+r[4]+'。见采购工作簿和 Trace.csv。')
        if not sku.get(key):top+='图页为配置说明。'
        add('sku',[key],key+'    '+r[2],top,dest)
    for name in sorted(pins.catalog):
        q=pins.find(name);matches=q['leads'];other=q['related']
        text=[]
        for rows,title in [(matches,''),(other,'相连  ')]:
            for a in rows:
                size=a['length']+' mm'if a['length'].replace('.','').isdigit()else a['length']
                text.append(title+a['id']+'    '+a['a']+' ↔ '+a['b']+'    '+a['cut']+'    '+a['form']+' '+size+'    '+a['color'])
        if q['mixed_media']:text.insert(0,'此编号跨多个域，请按电气与气路的完整端号区分。')
        dest=[tag('P',j)for j in [q['default_page'],*q['pages']]]
        direct={v['cut']for v in matches+other}
        if 'EM'in direct or direct&{'SL7','SL8'}:dest+=['O39']
        if any(s.startswith('HA-')for s in direct):dest+=['O42']
        if any(s.startswith(('C01-','C02-'))for s in direct):dest+=['O44']
        add('pin',[name],name+f'    {len(matches)} 条直连    {len(other)} 条关联','\n'.join(text),dest)
    assert kinds=={'page':580,'op':114,'bag':111,'bolt':519,'step':2054,'part':170,'sku':465,'pin':1285}
    d=dict(keys=dict(sorted(keys.items())),objects=items,labels=bags,pages=pages)
    raw=json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf8')
    arc=B/'Finder.json.gz'
    arc.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0))
    meta={'manual_sha256':json.loads((B/'Checks.json').read_bytes())['sha256'],'records_sha256':digest(arc),
        'keys':len(keys),'objects':len(items),'by_category':kinds,'labels':len(bags),
        'purchasing_checks':len(totals)*11,'multiple_results':sum(1 for t in keys.values()if len(t)>1)}
    save(meta,B/'Finder.json')
    print(meta)
if __name__=='__main__':assemble()
