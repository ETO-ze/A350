"""Classify the as-assembled axial hits with respect to the working subassembly.
Neither an assembly simulation nor permission to remove an unsupported object.
"""
from collections import Counter,defaultdict
import json,math
from .screw_list import OUT,ROOT,DR,num,sha,rows,write,indexed
from .screw_groups import grouped,Station

# These are workbench instructions, keyed by bag. They do not imply a global
# chronology between operations that take place on separate benches.
ACCESS={
 3:'W01E 单独支起，从背面锁四柱，随后再放到 W30-F 上方。',
 4:'先接 W21 上端。最后才穿装台面主束，核 W01.33 至 44 上方空间。',
 5:'装柜板前从架下锁 W21 下端。气管及配电板都会挡住部分入口。',
 6:'先把 B01 翻面装好四柱，检查帽顶，再与电机座合并上台。',
 7:'先锁 B03 与 J1 定子，再装 RU85 和上部回转总成。',
 8:'上部敞开时固定 B04。B05 试合后取下，到 B8 再合装。',
 9:'支承整套装入。锁外圈后才装 B06 和肩部，不拆轴承滚子环。',
 12:'先固定基座，再装 K21 导槽、衬带和活动束。',
 13:'单独支承 A11，先从 B06 下方装入。两种入口高度分开量。',
 14:'在 J2、A12、A13 和上臂均未就位时锁内圈。先核 B05 方向。',
 15:'先在肩部固定 A13，随动束和 K19Y 后装。',
 16:'托住 J2，先在 A11 上锁定子，再接上臂和护板。',
 17:'肘与上臂离机预装，A31 前臂尚未合入。',
 20:'J4 与 A32 在独立夹具上合装，支承与腕架稍后装。',
 21:'先装 J4 输入榫，再放 A33 和整套 RU42。',
 22:'内圈输出和腕背梁未装时锁 RU42 外圈。保留整套轴承。',
 23:'合 A35、A41，锁定内圈后才接腕背梁和 J5。',
 25:'应先固定 A42，后成形沿腕气管及反馈线。',
 26:'先固定 J5。Y22 两侧 M5、M6 支路留到分线时就位。',
 27:'在独立夹具上完成 A53 与 J6，再靠近 J5。',
 28:'先锁 A54，M6 尾束尚未就位。核 K24 和线端朝向。',
 31:'J5、A53 会挡直批杆。根部两颗必须在离机合入 J6 前完成。',
 32:'预装支架后再固定法兰。快换盘和双尾线座未装，D61 仅在量测时使用。',
 33:'先将 Q61 固定到 A62Q，后续才装主盘、电气模块和插头。',
 34:'仅按原厂认可图确认接口与主盘的装法。当前轴向占位不能验证装入。',
 36:'先把管束放入半夹，保持 AH3 松弛并避开直批杆。实配后再定线端。',
 37:'K26 先穿线再合上。M8 插头和工具暂不接，ET、EM 留出退让，实配核抽钉。',
 41:'外层线束未落槽时先装 K21，再贴衬带。需返工先让相关线束退让。',
 54:'T1 工具盘单独装四颗，再与气爪子件合并。先核供方装配要求。',
 55:'先从 T11 反面固定气爪，气爪和 T1 工具盘在不同夹具上预装。',
 58:'T1-A 弯头暂不装。先从工具侧合并两个子装配，再接管。',
 59:'T2 工具盘独立预装，T21、定位桥和两路真空管均后装。',
 60:'先从 T21 背面接两根 T22，尚未与工具盘合装。',
 61:'先把 T21 固定到 M02，之后才装 T23、两只吸盘和气路。',
 64:'空托座先固定到台面，核 W01E 孔位，PB1 最后放入。',
 66:'翻转 PB2L，从背面固定 PB3。S067 合盖清点后再用 S065 将预装横梁装上。',
 68:'先从 V01 底面固定立柱，支具防倒，再把立柱和底座一起上台。',
 70:'先支承悬梁并固定到立柱，后走相机 V1。',
 71:'V04 与相机单独装妥，再与悬梁连接。复核旋入和落座。',
 72:'先把光源装到 V05，随后支承灯体一起接至悬梁。',
 78:'在 E01 底面装短柱。托盘和配电板未在下方。',
 80:'合并托盘与底板后才能挂到 CP01。先量底部余隙。',
 81:'断电、支承板边。先固定两块 PCB 并检查底面，再接线和装罩。',
 85:'柜板未就位时先布穿台散线，暂让开 P0 入口，半块锁定后再接柜。',
 86:'先在台下试摆 D1、D2。气管和散线可退让时锁紧。H-D1-1、2 均退让 AHLOCK，柜板后挂。',
 87:'灯线保持可退让，先装穿台导向，核两侧弯曲后再固定线端。',
 102:'离架从背面固定 CA7。上架后下横梁挡住入口，不在架内补装。',
 105:'先放 CA2 并锁 EJ3、EJ4，后排 HA-PS6A。成品 32 需用实物核对。',
 106:'拆下卡装滤芯，先固定 FL3、FL4 底架，之后再卡装并实配。',
 109:'先固定电缆座，再理 HA-V2、HA-PS6B 和 AH3。复核卡扣和接头位置。',
 110:'CP02-5 先锁再上 TE。CP02-7 也要在 HA-V3 进位之前锁好。'}
for k in (48,49,50,51):ACCESS[k]='独立翻转停放座，先装支柱和开关支架，核两座左右方向后再固定到 W01E。'
for k in (90,91):ACCESS[k]='空导轨先锁到 CP01，核对插槽和底厚，再卡装端挡、端子和器件。'
for k in range(92,96):ACCESS[k]='先取下顶盖，从空的线槽内固定底槽，去屑、布线、检查后扣盖。'

def tree(name):
    sets={};born={}
    for r in rows('assembly/'+name+'-steps.csv'):
        op=r['工序']
        p=set((r['新增件位号']+' '+r['本步螺钉']).split())
        for k in p:
            assert k not in born
            born[k]=op
        for old in r['合并子装配'].split():
            assert not p&sets[old]
            p|=sets[old]
        assert len(p)==int(r['当前实体数'])
        sets[op]=p
    return sets,born

def assess():
    a=Station().run();bags=grouped(a)
    byid={t.step:t for t in a.install.values()}
    T,G=tree('arm')
    E,F=tree('panel')
    cp=indexed('wiring/Cabinet/Access.csv','螺钉')
    hmap=indexed('wiring/Wrist/Tools.csv','钉位')
    panel=defaultdict(list)
    hits=rows(OUT/'Hits.csv')
    geo=json.loads((OUT/'Geometry.json').read_bytes())
    assert geo['step']==json.loads((DR/'Readback.json').read_bytes())['step_sha256']
    probes={(x['step'],x['shape']):x for x in rows(OUT/'Probes.csv')}
    assert len(hits)==geo['contacts']==654 and len(probes)==1038
    evidence=[];classified=defaultdict(set);building=defaultdict(lambda:defaultdict(list))
    cuts=Counter()
    def channel(t,r):
        pre,body=r['body'].split('/',1)
        part=body.split('_',1)[0]
        if pre=='01':
            if t.op in T and part in G:
                assert t.ref in T[t.op]and part not in T[t.op],(t.ref,part)
                return '独立工序',G[part]
            if t.op=='OP-Q1':
                assert part in ('M8M','T1-M8') and part not in T['OP-F6']
                return '独立工序',G[part]
            if t.op=='OP-N1':
                assert part=='PB1'
                return '放入托具前','C6'
            if t.op=='OP-C1':
                assert t.base=='PB2L' and part not in ('PB3','PB2L')
                return '横梁离机预装','C6'
        if pre=='04'and t.op in E:
            if part=='CP01':
                return '控制盒离板预装','CP-E'
            k=part.removeprefix('Patch-')
            if k=='R01-V':k='R01'
            assert k not in E[t.op]and k in F and t.ref in E[t.op]
            return '独立工序',F[k]
        if pre=='03':
            if part=='Air-low':
                assert t.part=='CA7'
                return '背板离架预装','F-CP02'
            assert t.op=='OP-W1'and part=='W30-F'
            return '台面离架预装','F-S'
        if pre in ('04','05'):
            if t.op in ('F-S','H-P'):
                assert part in ('C81','C82')
                return '挂板前','F-CP01'
            assert t.ref in cp
            panel[t.ref,r['shape']].append(body)
            if t.op=='CP-D':
                assert part==t.start and r['shape']=='tool'
                assert abs(float(r['common_mm3'])-math.pi*(t.af/math.sqrt(3)+.05)**2*2.)<.00001
                return '取下槽盖','槽内'
            assert (t.op=='CP-R'and pre=='04')or(t.op=='CP-A'and pre=='05'and part in ('FL3','FL4'))
            return '卡装之前','轨道' if pre=='04' else '滤芯'
        assert int(pre)in (2,6,7,8,9,10,12,13,17),(t.ref,r)
        if t.op in ('H-P','OP-L1'):
            # These split guides hold the loose line they must clear.
            # Never treat deleting the solid as proof of an insertion path.
            if t.op=='H-P':
                assert t.ref in hmap and hmap[t.ref]['建议']=='先理线再接柜',t.ref
            return '松线实配','先穿后合'
        return '端接前留位',pre+'/'+part

    for r in hits:
        t=byid[r['step']]
        kind=r['shape']
        category,evid=channel(t,r)
        k=int(t.section[1:])
        assert k in ACCESS
        classified[t.ref].add(category)
        cuts[category]+=1
        building[t.step][kind].append(r['body'])
        evidence.append([t.section,t.ref,kind,r['body'],r['common_mm3'],category,evid])
    # The smaller local CP model omits a frame, fittings and entering hoses.
    # Its internal-only matches must survive the transfer into the full station.
    for key in cp:
        for ty,n in [('head','拔出挡件'),('tool','刀杆75挡件')]:
            assert set(panel[key,ty])==set(cp[key][n].split()),(key,n,panel[key,ty],cp[key][n])
    details=[];index=[];tags=Counter()
    for b in bags:
        obstructed=0;tc=hc=0;manual=0
        for t in b.screws:
            box=building[t.step]
            for ty in ('head','tool'):
                r=probes[t.step,ty]
                assert len(box[ty])==int(r['contacts']) and ' | '.join(box[ty])==r['bodies']
            labels=classified[t.ref]
            assert bool(labels)==bool(box['tool']or box['head'])
            obstructed+=bool(labels)
            tc+=bool(box['tool']);hc+=bool(box['head']);manual+='松线实配'in labels
            if labels:
                tags.update(labels)
                details.append([b.code,8+b.index,b.op,t.ref,t.step,' '.join(box['tool']),' '.join(box['head']),
                                ' '.join(sorted(labels)),ACCESS[b.index]])
        if obstructed:index.append([b.code,8+b.index,b.op,b.quantity,tc,hc,obstructed,manual,ACCESS[b.index]])
    assert {int(r[0][1:])for r in index}==set(ACCESS)
    assert len(details)==231 and len(index)==61
    assert sum(r[4]for r in index)==230 and sum(r[5]for r in index)==143
    write(OUT/'Stages.csv','袋号 位号 探查 挡件STEP 交叠_mm3 处置 关联工位或对象',evidence)
    write(OUT/'Blockers.csv','袋号 图页 工位 位号 STEP 杆75挡件 抽钉挡件 分类 先后与实配',details)
    write(OUT/'Sequence.csv','袋号 图页 工位 颗数 杆75受挡 抽钉受挡 至少一项 松线实配 先后与实配',index)
    data=dict(scope='Static as-built digital pose. Body names and contact volumes refer to the two nominal probes only. Staging guidance does not verify insertion paths, maintenance, threads or safety.',
        bins=len(index),locations=len(details),contacts=len(evidence),
        per_location_nonexclusive=dict(sorted(tags.items())),contacts_by_kind=dict(sorted(cuts.items())),
        clear_in_both_probes=519-len(details),panel_local_comparisons=len(cp)*2,
        hand_fit=sum(r[7]for r in index),hand_fit_ids=[r[3]for r in details if '松线实配'in r[7]])
    (OUT/'Stages.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print(data)
if __name__=='__main__':assess()
