"""Q26 W01 cutting schedule. Preserve prior repair margins; ET is a fit-up."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
from a350.spec import ROOT
from .export import writecsv

P=ROOT/'mechanical/Interface/Q26'
D=ROOT/'assembly/Drive'
W=ROOT/'hardware/YT1/Wiring'
L=P/'Low'
OUT=P/'Build'
PRE=('EM','SL7','SL8')
T1=('ET','DSC','DSO')
LENGTH='每根或每对毛坯_mm'


def read(base,name):
    with (base/(name+'.csv')).open(encoding='utf-8-sig',newline='')as f:
        data=list(csv.DictReader(f,strict=True))
        assert data and all(None not in r and None not in r.values()for r in data)
        return data


def put(name,items):
    cols=list(items[0])
    assert all(list(r)==cols for r in items)
    writecsv(OUT/(name+'.csv'),cols,[list(r.values())for r in items])


def index(rows,k):
    a={r[k]:r for r in rows}
    assert len(a)==len(rows)
    return a


def budget(cuts):
    # P0 includes only the fixed run in world coordinates. Its length
    # delta is paid ONCE per blank. H and L share one twisted pair.
    leads=index(read(L,'Runs'),'wire')
    lengths={}
    mapped=defaultdict(list)
    for a in read(D,'Budget'):
        code=a['下料号']
        t=a['线名']
        fixed=float(a['P0段_mm'])
        key=t[:3] if t in ('C01-A','C02-A')else t if t.startswith('AX-')else ''
        # C01-B's 28.96 mm is downstream of Y11 on the unchanged part.
        assert (fixed>0.)==(bool(key) or t=='C01-B')
        if key:
            assert abs(fixed-float(leads[key]['old_mm']))<.0003
        assert cuts[code][LENGTH]==a['新毛坯_mm']
        mapped[code].append((key,a['线名'],a['极性'],float(a['需量_mm']),fixed))
    for a in read(D,'Uncut'):
        code=a['线名']
        assert cuts[code][LENGTH]==a['保留料长_mm']
        mapped[code].append((code,code,'',float(a['修正总需_mm']),float(leads[code]['old_mm'])))
    used=Counter()
    rows=[]
    detail=[]
    for code,contributors in mapped.items():
        c=cuts[code]
        prev=int(c[LENGTH])
        extra=[float(leads[k]['growth_mm'])if k else 0. for k,*_ in contributors]
        new=prev if code in PRE else prev+5*math.ceil(max(extra)/5.)
        lengths[code]=new
        if max(extra)>0.:
            detail.append([code,' '.join(dict.fromkeys(k for k,*_ in contributors)),c['规格'],
                prev,round(max(extra),6),new,new-prev,c['根或芯数'],c['维修预留_mm'],c['形式']])
        c[LENGTH]=str(new)
        c['依据']='Build/Budget'
        for (k,n,h,m,f),e in zip(contributors,extra):
            if k:used[k]+=1
            geo=m+e
            assert new>=geo and (new-geo>=prev-m-1.e-6 or code in PRE)
            rows.append([code,n,h,k,round(f,6),round(f+e,6),e,round(m,5),round(geo,6),
                         c['维修预留_mm'],prev,new,round(new-geo,6)])
    assert set(used)==set(leads) and {k:v for k,v in used.items()if v>1}=={'C01':2,'C02':2}
    assert len(lengths)==24 and len(rows)==40 and len(detail)==16
    writecsv(OUT/'Budget.csv',
        '备料键 线名 极性 低位段 原P0_mm 新P0_mm 增量_mm Drive总需含预留_mm Q26总需含预留_mm 其中维修预留_mm Drive毛坯_mm Q26毛坯_mm 余量_mm'.split(),rows)
    writecsv(OUT/'Change.csv',
        '备料键 低位段 规格 Drive_mm P0最长增量_mm Q26_mm 备料差_mm 根或芯数 维修预留_mm 形式'.split(),detail)
    return {row[0]:row[6]for row in detail if row[6]},[r for r in rows if r[0]in PRE]


def harness(cuts):
    new=read(W,'Conductors')
    traces=index(new,'core')
    assert len(traces)==14
    removed={r['was']for r in new if r['was']}
    assert removed=={f'TC-{i:02}'for i in range(1,13)if i!=2}
    for k,h,part,stock in zip(T1,('P1','P2','P3'),('Phoenix 1404178','SMC D-M9PV','SMC D-M9PV'),(1500,500,500)):
        c=cuts[k]
        rows=[l for l in new if l['loom']==k]
        assert len(rows)==int(c['根或芯数'])
        reach=max(float(l['geometry_mm'])for l in rows)
        assert stock>reach
        c.update(终点=h,规格=part+' 随附 '+str(stock)+' mm',维修预留_mm='待配',形式='保留原厂端',依据='YT1/FirstArticle',
          说明=f'最长芯几何约 {reach:.2f} mm。另计端接、调整与放松',备注='核对实体后逐芯试配。几何长度不可作下料值')
        c[LENGTH]='首件配作'
    cuts['ET2'].update(规格='M8 A 公头 8 针，3 与 4 内桥',依据='YT1/Kit',
         说明='含锁套外露 ≤Ø14×34。单独绝缘其余六针，待认可',备注='仅 T2，禁与 ET 混用')
    lines=[]
    gone=set()
    for r in read(D,'Lines'):
        n,k=r['线号'],r['备料键']
        if n in removed:
            if n=='TC-01':
                for t in new:
                    a=t['loom']
                    j=t['pad']
                    nc=t['net']=='NC'
                    lines.append(dict(zip(r,[
                        t['core'],'CP',t['source'],t['housing'],a,cuts[a][LENGTH],cuts[a]['形式'],
                        t['zh']+' '+t['color'],t['color'],'YT1',t['net']+' / 插入 '+j,
                        '',('此针在板端悬空，线两端仍接。禁止并线'if nc else '')])))
            gone.add(n)
            continue
        if k in cuts and r['域']!='PE':
            r['按键查长度_mm']=cuts[k][LENGTH]
        lines.append(r)
    assert gone==removed
    named=index(lines,'线号')
    assert len(named)==276 and not any('YT+.'in str(r)or 'YT-.'in str(r)or 'YTO.'in str(r)or 'YTC.'in str(r)for r in lines)
    assert all(named[f'ET-{i}']['B端']==f'P1.{i}'for i in range(1,9))
    assert {r['B端']for r in lines if r['备料键']in T1}=={f'P{p}.{i+1}'for p,n in enumerate([8,3,3],1)for i in range(n)}
    for r in read(W,'M8'):
        u=named[r['line']]
        assert u['备料键']=='EM' and u['A端']==r['handoff'] and u['B端']=='MT.'+r['pin']
        assert traces['ET-'+r['pin']]['net']==r['T1_net']
    assert named['TC-02']['备料键']=='ET2'
    names=defaultdict(list)
    for r in lines:
        k=r['备料键']
        if k in cuts:
            names[k].append(r['线号'])
            if r['域']=='PE':assert r['按键查长度_mm']=='现场'
            else:assert r['按键查长度_mm']==cuts[k][LENGTH]
        else:assert r['域']=='IN'or k=='实配'
    blanks=[]
    for k,r in cuts.items():
        assert names[k]
        blanks.append([k,r[LENGTH],r['形式'],' '.join(names[k]),len(names[k]),*['']*5])
    writecsv(OUT/'CutRecord.csv',
      '下料号 Q26备料_mm 形式 使用该料的线号或管号 引用行数非数量 实物料号 实际下料规格和根数 实测路径_mm 端部余量 签收日期'.split(),blanks)
    put('Cut',list(cuts.values()))
    put('Lines',lines)
    return len(named)


def stock(cuts):
    revised=[]
    used=set()
    rows=[]
    for r in read(D,'Stock'):
        keys=r['对应下料'].split()
        need=sum(int(cuts[k][LENGTH])for k in keys)
        assert len(keys)==int(r['件数'])
        used.update(keys)
        drive=float(r['含损耗备料_m'])
        total=max(drive,math.ceil(need*11/5000)*.5)
        previous=int(r['本整机需求_mm'])
        if total>drive:revised.append([r['行'],r['物料'],drive,total])
        rows.append([r['行'],r['物料'],len(keys),need,total,previous,drive,total-drive,r['对应下料'],r['说明']])
    assert set(cuts)-used=={*PRE,*T1,'ET2','D1','D2','LDR-24','CAM-USB'}
    writecsv(OUT/'Stock.csv',
        '行 物料 件数 Q26需求_mm 含损耗备料_m Drive需求_mm Drive采购_m 比Drive增购_m 对应下料 说明'.split(),rows)
    return revised


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    c=index(read(D,'Cut'),'下料号')
    inc,spare=budget(c)
    count=harness(c)
    add=stock(c)
    assert len(c)==140 and len(inc)==13
    files=[D/(n+'.csv') for n in ('Budget','Uncut','Cut','Lines','Stock')]+[W/'Conductors.csv',W/'M8.csv',L/'Runs.csv']
    data=dict(stock_changes=add,lead_extension_mm=inc,remaining_5m_mm={r[0]:r[-1]for r in spare},
         cutting_keys=len(c),line_records=count,
         inputs={f.relative_to(ROOT).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()for f in files},
         scope='P0 Z18.5. Amounts rounded up to 5 mm over the entire old blank. 10% stock rounded up to half-metres. Keep the three 5 m products. ET DSC DSO are fit-only. See YT1. Excludes field leads, PE design and final allowance approval.')
    (OUT/'Stock.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print('Cables',count,len(c),inc,add,data['remaining_5m_mm'],flush=True)


if __name__=='__main__':main()
