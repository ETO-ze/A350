"""Synthetics are transient. Never save a filled production inspection form."""
from tempfile import TemporaryDirectory
from copy import deepcopy
from a350.fit26 import *


def synthetic():
    data=list(form())
    raw=dict(LOT='SYNTHETIC-ONLY',METER='UT-26',DOC='SYNTHETIC-ONLY',U='.015',STEM='12.5')
    for id in POINTS:raw['H.'+id]='10'
    values=dict(OD='50',SHIFT='.008',AX='.34',EXIT='3.24',ERR='.06',M3='3.00',TIP='5.35',PITCH='.015',
       BORE='26.60',ECC='.012',LAND0='.15',LAND1='1.45',SKIRT='2.0',LOSS='.1',FREE='8',
       DDEPTH='5',SIDE='.12',TILT='.18',YAW='.18',DIA='3.005')
    for r in data:
        k=r[0]
        if k in raw:r[4]=raw[k]
        else:
            name=k.split('.')[1]
            r[4]=values.get(name,r[3])
    return data


def main():
    sample=synthetic()
    keys={a[0]:i for i,a in enumerate(sample)}
    def put(table):
        with p.open('w',encoding='utf-8-sig',newline='')as g:csv.writer(g,lineterminator='\n').writerows([HEAD,*table])
    errors=[]
    def reject(table,name,bench=False):
        put(table)
        try:r=review(parse(p,bench),bench)
        except ValueError:errors.append(name);return
        assert r['status']=='hold' and r['issues'] and not r['motion']and not r['order'],(name,r)
        errors.append(name)
    cases={
        'LOT':'','METER':'-','U':'0','H.TM2':'9.934','DOC':'N/A','MC.LO':'72','STEM':'15.999',
        'T1.R2':'9.982','T1.TM1':'1.999','T1.TD':'6.93','T1.OD.HI':'50.033',
        'T1.ECC':'.053','T1.SKIRT':'1.47','T1.LAND0':'.26','T1.LAND1':'1.23',
        'T1.PIN.HI':'3.0','T1.FACE.LO':'14.75','T1.FACE.HI':'14.72','T1.PITCH':'.024',
        'T1.DDEPTH':'2.9','T1.LOSS':'.240','T1.FREE':'7.78','T1.BORE':'25.40','T1.M3':'3.12',
        'T1.EXIT':'3.15','T1.SHIFT':'.018','T1.BD.HI':'6.01','T1.BS.LO':'6.008','T1.BH.HI':'3.51',
        'T1.BL.HI':'11.12','T1.SL.LO':'6.0','T1.AX':'.19','T1.TOP.HI':'18.2','T1.LOW.LO':'13.42',
        'T1.GAP.HI':'1.2','T1.FLAG.LO':'.90','T1.FSC.HI':'6.06','T1.TIP':'5.08',
        'T1.SEAT.HI':'50.13','T1.QC.LO':'20.41','T1.QC.HI':'20.88',
        'T1.PRE.LO':'83.48','T1.TC.LO':'43.47','T1.OUT':'98.1','T1.TILT':'.201',
        'T1.SIDE':'.205','T1.YAW':'182','T1.ERR':'.075'}
    with TemporaryDirectory(prefix='a350-q26-gauge-')as td:
        p=Path(td)/'record.csv'
        template(p)
        try:template(p)
        except FileExistsError:errors.append('keep-existing')
        else:raise RuntimeError('overwritten')
        assert p.read_bytes()==(BASE/'Gauge/Record.csv').read_bytes()
        put(sample)
        r=review(parse(p));b=review(parse(p,True),True)
        assert r['status']=='manual_review'and b['status']=='bench_review',(r,b)
        for k,t in r['tools'].items():
            assert t['M5_effective']==7.635 and t['M5_tail']==.235
            assert t['M3_upper']==[5.1,5.1]and t['M3_lower']==[6.,6.]
            assert t['bush_end_mm']==[.4,.4] and t['register_mm']==[.038,.062]
            assert t['M2_flag']==[5.,5.]and t['M3_radial']==.06
            s=t['D04_seat_mm']
            assert s['gap_hi']>1.57 and 0<s['remaining']<.03
            assert 'D04_seat_mm' not in b['tools'][k]
        for j in TOOLS:
            # All three mutations still pass the static detector gap check.
            for term,x in (('GAP.HI','1.15'),('PRE.HI','83.85'),('TC.LO','43.36')):
                data=deepcopy(sample)
                data[keys[j+'.'+term]][4]=x
                put(data)
                r=review(parse(p))
                assert r['status']=='hold'and[r[0]for r in r['issues']]==[j+'.D04'],r
                assert review(parse(p,True),True)['status']=='bench_review'
                errors.append(j+'.D04.'+term)
            # A flat pose right at the limit, then one micrometre over.
            for x,status in (('1.10','manual_review'),('1.101','hold')):
                data=deepcopy(sample)
                data[keys[j+'.TILT']][4]='0'
                data[keys[j+'.GAP.HI']][4]=x
                put(data)
                r=review(parse(p))
                assert r['status']==status,r
                if status=='hold':errors.append(j+'.D04.edge')
            for key,val in cases.items():
                if not key.startswith('T1.')and j!='T1':continue
                key=key.replace('T1.',j+'.')
                data=deepcopy(sample)
                data[keys[key]][4]=val
                reject(data,key)
        reject(sample+[sample[0]],'duplicate')
        reject(sample[:-1],'missing')
        for value in ('=1+2','0.04E2','-1','NaN','Infinity','1,8','±0.05'):
            data=deepcopy(sample)
            data[keys['T2.OD.LO']][4]=value
            reject(data,value)
        data=deepcopy(sample)
        data[0][3]='Q1C'
        reject(data,'wrong-version')
        for key in ('T1.BD.HI','T2.LOW.LO','U','LOT'):
            data=deepcopy(sample);data[keys[key]][4]=''
            reject(data,'loose-'+key,True)
        assert len(keys)==len(sample)==summary()['rows']
    report=dict(rows=len(sample),negative_cases=len(errors),positive_cases=2+2*len(TOOLS),template=identity(),
        real_readings=0,synthetic=True,motion=False,order=False)
    print(report)
    (BASE/'Gauge/Tests.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':main()
