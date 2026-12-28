"""Independent graph, continuity fault insertion and bad-input regressions for the MT4 sheets."""
import copy,csv,json,tempfile,itertools
from pathlib import Path
from a350 import continuity as c
from a350.linebook import read
from a350.spec import ROOT
from .qc_request import write
DEST=c.BOARD/'Test'
# Deliberately independent of the directed walk used for printing the forms.
def graph():
    def knot(k):return k.split('.')[0] if k.startswith('Y') else k
    edges={k:(knot(a),knot(b)) for k,a,b,*_ in read(ROOT/'wiring/Cabinet/Continuity.csv') if k.startswith(('AX-','CN-'))}
    assert len(edges)==34
    return edges
def partition(edges,drop=None,bridge=None):
    vertices=set(itertools.chain.from_iterable(edges.values()))
    assert len(vertices)==52
    owner={n:n for n in vertices}
    def union(a,b):
        old=owner[b]
        for v in owner:
            if owner[v]==old:owner[v]=owner[a]
    for key,e in edges.items():
        if key!=drop:union(*e)
    if bridge:union(*bridge)
    return owner
def coverage():
    board=c.plan('bare')
    pairs=[(a.name,b.name,k=='wire')for _,a,b,k in board]
    edges=graph()
    ref=partition(edges)
    def disagree(lookup):
        return sum((lookup[a]==lookup[b])!=v for a,b,v in pairs)
    ends=sorted(set(itertools.chain.from_iterable((a,b)for a,b,_ in pairs)))
    assert len(ends)==44 and len(set(ref.values()))==18 and not disagree(ref)
    opens=[];shorts=[];swaps=[];hidden=0
    for k in edges:opens.append(disagree(partition(edges,drop=k)))
    for x,y in itertools.combinations(sorted(ref),2):
        if ref[x]!=ref[y]:shorts.append(disagree(partition(edges,bridge=(x,y))))
    for x,y in itertools.combinations(ends,2):
        if ref[x]==ref[y]:
            hidden+=1;continue
        z=ref.copy();z[x],z[y]=ref[y],ref[x];swaps.append(disagree(z))
    assert min(opens+shorts+swaps)>0
    return dict(nodes=len(ref),touch_points=len(ends),conductors=len(edges),connected_sets=len(set(ref.values())),
        single_open=len(opens),hard_bridge_different_sets=len(shorts),transposed_endpoints_different_sets=len(swaps),
        missed_in_above_three_classes=0,same_set_transpositions_indistinguishable=hidden,
        min_mismatch_rows=[min(l)for l in (opens,shorts,swaps)])
def changed(r,field,v,idx=6):
    q=copy.deepcopy(r)
    next(t for t in q if t[0]==field)[idx]=v
    return q
def run():
    DEST.mkdir(parents=True,exist_ok=True)
    rows=c.paths()
    write(DEST/'Terminals.csv','cabinet loom_end MT4_label contact source_segments'.split(),
          [[v.root,v.name,v.probe,'独立绝缘柱'if v.name.startswith('REF')else
             next(r[2]for r in read(c.BOARD/'Documents'/'Networks.csv')if r[3]==v.probe.split('/')[1]),' '.join(v.lines)]for v in rows])
    templates={};tests=[];log={}
    for mode in c.OPTIONS:
        for full in [False,True]:
            pattern=c.plan(mode,full)
            roots,tips=c.contacts(mode)
            key='-'.join([mode,'full'if full else'base'])
            size=len(roots)+len(tips)
            assert len(pattern)==(size*(size-1)//2 if full else (50 if mode=='loose' else len(tips)+len(roots)*(len(roots)-1)//2))
            assert len(set(tuple(sorted([a.name,b.name]))for n,a,b,k in pattern))==len(pattern)
            outcome=c.analyse(c.sample(mode,full),mode,full,demo=True)
            assert outcome['status']=='synthetic'and not outcome['enable_motion']and not outcome['enable_power']
            assert not outcome['faults'] and outcome['count']==len(pattern)
            templates[key]=[len(pattern),outcome['expected'],c.stamp(mode,full)]
            if not full and mode in ('A','B','AB','bare','both','loose'):
                record=DEST/('Blank-'+mode+'.csv')
                with tempfile.TemporaryDirectory()as f:
                    t=Path(f)/'fresh.csv'
                    c.blank(mode,False,t)
                    record.write_bytes(t.read_bytes())
                    try:c.blank(mode,False,t)
                    except FileExistsError:pass
                    else:raise AssertionError('overwrote blank')
    def bad(name,rows,mode='bare'):
        try:outcome=c.analyse(rows,mode,demo=True)
        except ValueError:outcome={'status':'input_rejected'}
        assert outcome['status']in ('input_rejected','hold'),name
        tests.append([name,outcome['status']])
    r=c.sample('bare')
    def num(condition,mode='bare'):
        return next(t[0]for t in c.plan(mode)if condition(t[1].name,t[2].name,t[3]))
    first=num(lambda a,b,k:k=='wire')
    for key,v in [('ZERO0','.31'),('ZERO1','1.11'),('U1','0'),('U1','.21'),('U2','2.1'),('U3','-1'),('OPEN0','0'),
                  ('OPEN1','0.1'),('OLMIN','200'),('SAFE','NO'),('FIX','NO'),('CHECK1','121.3'),('CHECK0','0'),
                  ('STD','122'),('LOT',''),(first,'OL'),(first,'1.02'),(first,'=1+1'),(first,'nan'),(first,'1e1'),(first,'')]:
        bad(key+' '+v,changed(r,key,v))
    bad('dropped row',r[:-1])
    bad('duplicate row',r+[r[-1]])
    bad('swapped fixed id',changed(r,first,'P999',0))
    bad('swapped label',changed(r,first,'M6/X1.1',4))
    bad('wrong template mode',r,'both')
    for left,right,measure in [('FM1.2','VM0.2','0.12'),('S2.J14.1','S2.J14.2','120.1'),
            ('S2.J14.3','S2.J16.3','0.1'),('S2.J14.1','S2.J16.1','0.15'),('S2.J14.1','VM0.6','111000')]:
        ix=num(lambda a,b,k:{a,b}=={left,right}and k=='open')
        bad('bridge '+left+' '+right,changed(r,ix,measure))
    for k in ('rt1','rt2'):
        for val in ('60','OL','0.19','114.8','125.1'):
            bad('termination '+k+' '+val,changed(c.sample('both'),num(lambda a,b,t:t==k,'both'),val),'both')
    # Independently recompute the actual terminal readings after selected physical errors.
    for name,owner in [('broken upstream',partition(graph(),drop='CN-01')),('broken last',partition(graph(),drop='CN-21')),
          ('reference joined',partition(graph(),bridge=('REF1','VM0.3'))),('mixed H and L',partition(graph(),bridge=('Y21H','Y22L'))),
          ('motor negative joined',partition(graph(),bridge=('VM0.1','VM0.6')))]:
        lines=copy.deepcopy(r)
        for t in lines[1:]:
            if t[0].startswith('P'):t[6]='.2'if owner[t[1]]==owner[t[2]]else'OL'
        bad(name,lines)
    for a,b in [('M6.H','M6.L'),('M2V.GND','M2V.VBAT+'),('M1.GND','M3.GND')]:
        lookup=partition(graph());lookup[a],lookup[b]=lookup[b],lookup[a]
        lines=copy.deepcopy(r)
        for t in lines[1:]:
            if t[0].startswith('P'):t[6]='.25'if lookup[t[1]]==lookup[t[2]]else'OL'
        bad('transposition '+a+' '+b,lines)
    loose=c.plan('loose')
    assert {a.name for _,a,_,_ in loose[:34]}=={t[2]for t in read(c.TABLE) if t[0].startswith(('AX-','CN-'))}
    assert len({t.probe for _,a,b,_ in loose for t in (a,b)})==68
    bad('pre-splice open',changed(c.sample('loose'),'P006','OL'),'loose')
    bad('pre-splice pair bridge',changed(c.sample('loose'),'P050','0.15'),'loose')
    verify=coverage()
    log.update(scope='Synthetic passive graph. Distinct classes tested separately, bare loom only. Neither contact quality nor insulation inferred.',
        example_templates=templates,graph=verify,rejections=len(tests),invalid_or_held=tests,physical_samples=0,enable_power=False,enable_motion=False)
    (DEST/'Verification.json').write_text(json.dumps(log,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
    print(verify)
    print(len(templates),'modes',len(tests),'damaged cases')
if __name__=='__main__':run()
