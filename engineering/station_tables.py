"""Publish a reproducible join order from the DR1 bag, screw and shape tables."""
from .station_order import *
from .station_steps import details
from .station_assign import anchors,locate,extras,contacts
def csv_in(k):return read(OUT/(k+'.csv'))
def j_in(k):return json.loads((OUT/(k+'.json')).read_bytes())
def rowid(w):return [w.index,f'O{w.card:02}',w.key]
def audit(p):
    shaft=anchors(p);err=locate(p,shaft)
    assert not err,err
    events,shift=contacts(p)
    assert Counter(r[6]for r in events)==dict(LATER=485,UNIT=102,LID=34,PARK=29,VENDOR=4)
    assert {(r[2],r[3],r[4])for r in csv_in('Shift')}==shift
    source=json.loads((DR/'Readback.json').read_bytes())['step_sha256']
    assert source==j_in('Solids')['step_sha256']==j_in('Staging')['source']==j_in('Blender')['step_sha256']
    assert digest(ROOT/'blender/A350-Stages.blend')==j_in('Blender')['blend_sha256']
    tr=csv_in('Trial')
    assert len(tr)==1038 and {(r[0],r[1],r[2])for r in tr}=={(v,k,t)for k,v in p.byref.items()for t in ('tool','head')}
    assert sum(int(r[4])for r in tr)==j_in('Solids')['pairs']==1893
    trial={(r[1],r[2],v)for r in tr if r[6]for v in r[6].split(' | ')}
    assert trial=={(p.screws[k][3],kind,b)for k,kind,b in shift}and sum(int(r[5])for r in tr)==len(shift)
    for _,op,bag,ref,kind,body,mode,_,other,__,vol in events:
        w=p.steps[op]
        assert float(vol)>0 and p.assigned[body]==other
        if mode in ('UNIT','LATER','VENDOR'):
            assert body not in w.current and op!=other
            if mode=='VENDOR':assert bag in w.hold
        elif mode=='LID':assert op=='PD'and body in w.current and 'CV'not in w.upstream
        else:assert mode=='PARK'and (ref,kind,body)in trial
    # Reject any stale figures made before changing the routing.
    trial2=csv_in('Clearance');fixture=csv_in('Fixtures')
    assert len(trial2)==60 and all(not r[-1]and float(r[9])>0 for r in trial2)
    assert {(r[2],r[3])for r in trial2}=={(r[3],probe)for r in p.screws.values()
           if p.bybag[r[0]]in ('LK','LQ','HP0','HD','HV')for probe in ('tool','head','gauge')}
    assert {k for k,g,b in shift}<={k for k,r in p.screws.items()if r[3]in{v[2]for v in trial2}}
    assert min(float(r[9])for r in trial2)==j_in('Staging')['minimum_tail_to_tool_mm']
    assert sum(int(r[2])for r in fixture)==118 and all(r[-1]=='PASS'and (OUT/r[0]).is_file()for r in fixture)
    arc=csv_in('RouteEnds');assert len(arc)==34 and all(max(abs(float(x))for x in r[2:])<.001 for r in arc)
    labels=csv_in('Callouts')
    assert len(labels)==295 and all(r[2]in p.assigned and all(0<float(t)<1 for t in r[3:5])and float(r[5])>0 for r in labels)
    assert len(csv_in('Leaders'))==len(labels)
    doc=json.loads((TMP/'views.json').read_bytes())
    assert source==doc['step'] and len(doc['views'])==47
    assert set(p.assigned)-doc['colors'].keys()=={'01/USB_CLEARANCE_ONLY_USB_CLEARANCE_ONLY','01/SM_CLEARANCE_ONLY_SM_CLEARANCE_ONLY','01/IO_UNUSED_IO_UNUSED'}
    seen=set()
    for i in doc['views']:
        if i['no']==34:continue
        seen.update(v for z in i['groups']for v in z['bodies'])
    assert all(not w.new or any(k in seen for k in w.new)for w in p.steps.values())
    return shaft,events,source
def build():
    p=load()
    shaft,events,source=audit(p)
    op=[];bags=[];fast=[];shape=[];forms=[];codes=[];loose={}
    affected=Counter(r[3]for r in events)
    parking=Counter(r[3]for r in events if r[6]=='PARK')
    for card,(t,refs,notice)in p.pages.items():
        codes.append([f'O{card:02}',t,' '.join(w.key for w in p.cards[card]),' '.join(refs),notice])
    for k,(a,b)in shaft.items():
        r=p.screws[k];w=p.steps[p.bybag[r[0]]]
        parts=extras(r,a,b)
        for n in parts:
            assert n not in loose and p.assigned[n]==w.key
            loose[n]=r
        fast.append(rowid(w)+[r[0],r[3],r[4],r[5],r[6],k,a,b,' | '.join(parts),r[16],r[32],affected[r[3]],parking[r[3]]])
    fast.sort(key=lambda x:(x[0],x[3],ns(x[4])))
    for w in p.steps.values():
        keys=' '.join(w.bags);holds=' '.join(w.hold)
        op.append(rowid(w)+[w.title,' '.join(w.needs),' '.join(p.links[w.key]),keys,
            len(w.bolts),len(w.new),len(w.current),holds,w.notes,w.check])
        forms.append(rowid(w)+[w.title,keys,holds,w.check]+['']*7)
        for k in w.bags:
            a=p.bags[k]
            h=[t for t in fast if t[3]==k]
            assert len(h)==int(a[9])and set(a[14].split())=={t[4]for t in h}
            assert all((a[7],a[8],a[10],a[12])==(t[5],t[6],t[7],t[13])for t in h)
            bags.append(rowid(w)+[k,a[7],a[8],a[9],a[10],a[11],a[12],a[14],a[1],a[2],a[15],a[16]])
        for n in w.new:
            part='螺钉'if n in p.screws else '随钉件'if n in loose else '装配或参考'
            r=p.screws.get(n)or loose.get(n)
            shape.append(rowid(w)+[n,part,r[0]if r else'',r[3]if r else''])
    assert len(loose)==128 and len(shape)==2054 and len(bags)==111 and len(fast)==519
    assert sum(int(r[6])for r in bags if r[9]=='待快换认可图')==100
    assert len([b for b in bags if b[9]=='待快换认可图'])==27
    hdr='序号 卡号 工序 '
    write('Cards','卡号 作业 工序 参阅 提醒',codes)
    more=[]
    for pg,(t,cards,ops,refs,desc)in details().items():
        assert set(cards)<=p.pages.keys()and set(ops)<=p.steps.keys()and len(desc)==3
        more.append([f'O{pg:02}',t,' '.join(f'O{n:02}'for n in cards),' '.join(ops),' '.join(refs),pg+3])
    assert len(more)==10
    write('Details','详图 名称 关联卡 工序 参阅 场景',more)
    write('Operations',hdr+'名称 前序 移交 袋号 螺钉数 新增实体 合并后实体 待快换认可图 操作 核对',op)
    write('Bags',hdr+'袋号 SKU 规格 数量 工具 配件 条件 螺钉位号 袋图页 标签页 二维码 装配提示',bags)
    write('Fasteners',hdr+'袋号 位号 SKU 规格 工具 STEP 入口件STEP 接收件STEP 随钉件STEP 配件 条件 终态占道数 暂让数',fast)
    write('Stages',hdr+'STEP 用途 袋号 位号',shape)
    write('Access','图页 工序 袋号 位号 形体 占道件 分类 处理 隶属工序 隶属页 共体_mm3',events)
    write('Record',hdr+'名称 袋号 待快换认可图 核对 机号 版本与来料 实测与单据 处置 未决项 姓名 日期',forms)
    files=['Cards','Details','Operations','Bags','Fasteners','Stages','Access','Rests','Trial','Shift','Clearance','Separation',
           'Callouts','Fixtures','RouteEnds']
    data=dict(step_sha256=source,cards=len(codes),details=len(more),operations=len(op),bodies=len(shape),
        stages_with_supplier_conditions=sum(bool(w.hold)for w in p.steps.values()),held_bags=27,held_positions=100,
        bags=len(bags),screws=len(fast),accessories=len(loose),head_and_receiver_bounds=2*len(fast),
        max_axis_or_boundary_deviation_allowed_mm=.015,affected_positions=len(affected),
        detailed_contacts=Counter(r[6]for r in events),free_line_positions=len(parking),
        advisory='Offline sequence only. Empty record, no fitted hardware, tightening values, load test or energisation.',
        inputs={name+'.csv':digest(OUT/(name+'.csv'))for name in files},
        sources={'Screws/'+k+'.csv':digest(SC/(k+'.csv'))for k in ['Bags','Places','Hits']})
    (OUT/'Checks.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')
    print(len(op),'operations;',len(bags),'bags;',len(fast),'screws;',len(events),'contacts;',len(shape),'STEP assignments.')
if __name__=='__main__':build()
