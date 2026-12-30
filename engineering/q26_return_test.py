"""Synthetic fixture only. No credentials or customer documents."""
from copy import deepcopy
from tempfile import TemporaryDirectory
from .q26_return import *
from .qc_request import write,HEAD,fields as previous
from .qc_test import synthetic
from .wrist_parts import nominal,build_station,get,T,export_step
from .q26_exchange import fields
from .geometry import box


def suite(root):
    sample=synthetic(root)
    template=[]
    for f in fields():
        x=f.target if f.kind in ('三值','数值')else'Y'if f.kind=='确认'else'SYNTHETIC ONLY'
        if f.key=='CODE':x='9120-011M-000-000-SQ-TEST'
        m=x if f.kind=='三值'else''
        template.append(f.fixed()+[x,m,m,'Demo.pdf','1','SIMULATED'])
    def trial(data,expect,tag=None):
        write(root/'Return.csv',HEAD,data)
        r=Review();limits(root,r)
        assert not r.summary()['motion']and not r.summary()['order']
        if expect:assert any(a[0]==expect and (not tag or a[1]==tag)for a in r.issues),(expect,r.issues)
        else:assert not r.issues,r.issues
    trial(sample,'FORM')
    trial(template,'')
    trial(template+[template[-1]],'FORM')
    trial(template[:-1],'FORM')
    by={r[0]:j for j,r in enumerate(template)}
    cases=[
        ('Q.OD',7,'49.8','REFIT'),('Q.OD',8,'50.031','REFIT'),('Q.OD',8,'49','VALUE'),
        ('TBASE',6,'N','REFIT'),('Q.PIN',6,'N','REFIT'),('Q.RIM',6,'N','REFIT'),
        ('Q.REV',6,'-','VALUE'),('Q.EDGE',6,'N','REFIT'),('DUST',6,'N','REFIT'),
        ('Q.DOWEL',7,'3.1','REFIT'),('SEAM',7,'39.5','CHAIN'),('SEAM',6,'NaN','VALUE'),
        ('Q.RIM',10,'2','PDF'),('Q.RIM',9,'../Demo.pdf','PDF'),('SIP',6,'25','VALUE'),
        ('M5',7,'7.9','REFIT'),('GM',6,'500','LOAD'),('Q.PIN',4,'M03','FORM')]
    for k,j,value,reason in cases:
        a=deepcopy(template);a[by[k]][j]=value
        trial(a,reason,None if reason=='CHAIN'else k)
    trial(template,'')
    r=check(root)
    assert len(r.issues)==4 and all(e[0]=='STEP'for e in r.issues)
    print(len(cases)+5,'form tests',flush=True)
    A=nominal(build_station())
    for k,names in {'SIP':['M01','SIP-P1','SIP-P2'],'Master':['QC-M','M8M'],
                    'Tool1':['T1-QC','T1-M8'],'Tool2':['T2-QC','T2-M8']}.items():
        export_step([(n,move(get(A,n),T),'888888')for n in names],root/(k+'.step'))
    r=check(root)
    print(r.summary()['status'],r.pairs,r.narrow,r.overlaps[:8],r.issues[:8],flush=True)
    assert not r.issues and r.customer==238 and r.received==9
    assert r.summary()['status']=='MANUAL_REVIEW' and not r.summary()['external_register_approved']
    g=reference()
    for k in '12':
        bank=[Solid.body('tool',move(get(A,'T'+k+'-QC'),T))]
        a=Review();rim(k,bank,a)
        assert len(a.probes)==7 and not a.issues and not a.overlaps
        a=Review();rim(k,[],a)
        assert len(a.issues)==7
        bump=Solid.body('excess OD',box(24.9,25.12,59.15,60.15,-.65,.65))
        a=Review();rim(k,bank+[bump],a)
        assert a.overlaps
        a=Review();pairs(a,'lip',[bump],g['T'+k])
        assert any(row[2]=='T'+k+'/T'+k+'-S_Q26A'for row in a.overlaps)
        for key in ('T'+k,'Rack'+k):
            assert not any('M02'in p.name or'M03'in p.name for p in g[key])
    summary=dict(synthetic=True,source='Numerical surrogate only. No vendor reply, no review or release.',
        table_tests=len(cases)+5,fit_cases=1,land_tests=8,received=r.received,customer=r.customer,
        generated_groups=len(g),narrow=r.narrow,possible=r.pairs,nominal_intersections=len(r.overlaps),
        order=False,motion=False)
    print(summary)
    (HOME/'Synthetic.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    with TemporaryDirectory(prefix='Q26-return-')as d:suite(Path(d))
