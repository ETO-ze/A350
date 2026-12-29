"""IO12 static voltage and current envelopes. The V_f and V_CE windows are
hypotheses to verify on the bench. Nothing here substitutes for a current or thermal test.
"""
import json
from itertools import product
from .io12_links import W,ROOT,DOC,OUT,read,save,cables,cross_check
from .io12_layout import sha

SOURCES={
 'silver_key':'https://www.ckswitches.com/media/1456/ksa_ksl_mk2.pdf',
 'return_opto':'https://en.everlight.com/wp-content/plugins/ItemRelationship/product_files/pdf/EL817-G.pdf',
 'S2_opto':'https://en.everlight.com/wp-content/plugins/ItemRelationship/product_files/pdf/EL357N-G.pdf',
 'CTR_note':'https://en.everlight.com/wp-content/uploads/2021/07/General-Purpose-Photo-Coupler-CTR-Measurement-and-Calculation-Ver1.0EN.pdf',
 'load_resistor':'https://www.lcsc.com/product-detail/C2785667.html',
 'PS06':'https://www.uni-royal.cn/images/upload/UniroyalCatalog2024.06.07.pdf#page=23',
 'gate':'https://www.onsemi.com/download/data-sheet/pdf/fqp30n06l-d.pdf',
 'FIO_input':'https://www.ti.com/lit/ds/symlink/sn74hcs165.pdf',
 'S2_input':'https://www.st.com/resource/en/datasheet/stm32g474ve.pdf',
}
def bom():
    f=ROOT/'hardware/FIO/Assembly/BOM.csv'
    p=ROOT/'hardware/S2/Assembly/BOM-Board.csv'
    u=OUT/'Assembly/Parts.csv'
    fio={n:r['Value']for r in read(f)for n in r['Designators'].split()}
    test={n:r['Value']for r in read(u)for n in r['Refs'].split()}
    s2={n:r['Comment']for r in read(p)for n in r['Designator'].split(',')}
    resistor,=[a for a in read(u) if a['Value']=='3k3']
    assert (resistor['MPN'],resistor['LCSC'],resistor['Qty'])==('PS06W2F3301T5E','C2785667','52')
    assert len(test)==121 and len(fio)==144 and len(s2)==366
    for j in range(8):
        assert [fio['R'+str(5*j+v)] for v in range(1,6)]==['1k5','1k5','4k7','4k7','1k']
        assert [test['R'+str(4*j+v)]for v in range(1,5)]==['18k','3k3','3k3','3k3']
    for j in range(4):
        assert [fio['R'+str(6*j+v)]for v in range(48,54)]==['1k5','1k5','4k7','6k8','10k','18k']
        assert all(test['R'+str(7*j+v)]=='3k3'for v in range(33,40))
        assert test[f'U{j+1}']=='EL817C' and fio[f'U{j+10}']=='EL816C'
        assert s2[f'U{j+12}']=='EL357N(C)(TA)-G'
        assert s2[f'R{61+j}']=='0805W8F1002T5E'
        assert s2[f'R{53+2*j}']==s2[f'R{54+2*j}']=='1206W4F2201T5E'
        assert fio[f'Q{j+1}']=='Q60' and fio[f'D{j+21}']=='Z10'
    assert test['R61']==fio['R72']=='18k'
    assert len(cross_check(cables()))==12
    return {q.relative_to(ROOT).as_posix():sha(q)for q in (f,p,u,W/'Cores.csv',
        ROOT/'hardware/FIO/Documents/Pin-Net.csv',ROOT/'hardware/S2/Documents/Pads.csv',DOC/'Pads.csv')}

def calc():
    # Units are V, kOhm, mA and mW. End point bounds envelope the tolerance box.
    eps=.01
    lo=lambda x:x*(1-eps)
    hi=lambda x:x*(1+eps)
    rails=(22.8,25.2)
    margin=.10
    field=(rails[0]-.80-margin,rails[1])
    test=(rails[0]-.85-margin,rails[1])
    logic=(3.3*.95,3.3*1.05)
    led=(1.6,2.6)
    opt=(.9,1.5)
    sat=(.10,.50)
    fet=(0,.25)
    gate=(8,12)
    items={}
    def store(name,low,high):
        assert 0<=low<=high
        items[name]=[round(low,6),round(high,6)]
        return low,high
    def detect(name,v):
        # Each bank consists of 3 x 3.30 k parallel, in series with 2 x 1.50 k;
        # the 4.70 k shunt is on the optocoupler LED itself.
        j=store(name+'_key_mA',(v[0]-opt[1])/hi(4.1),(v[1]-opt[0])/lo(4.1))
        m=store(name+'_opto_mA',j[0]-opt[1]/lo(4.7),j[1]-opt[0]/hi(4.7))
        return j,m
    kin,fi=detect('upper',field)
    kcmd,fo=detect('pilot',test)
    vctl=store('load_voltage_V',field[0]-fet[1],field[1])
    tx=store('EL817_IF_mA',(vctl[0]-opt[1]-led[1])/hi(3.3),(vctl[1]-opt[0]-led[0])/lo(3.3))
    sh=store('shunt_mA',vctl[0]/hi(3.3),vctl[1]/lo(3.3))
    load=store('IO12_load_mA',tx[0]+sh[0],tx[1]+sh[1])
    di=store('S2_DI_IF_mA',(test[0]-sat[1]-opt[1])/hi(6.05),(test[1]-sat[0]-opt[0])/lo(6.05))
    sink=store('FIO_upper_sink_mA',0,logic[1]/lo(4.7)+(logic[1]-led[0])/lo(1.))
    pull=store('S2_DI_sink_mA',0,logic[1]/lo(10))
    # Conditional steady state with assumed clamp window. Also bound full charging current.
    igate=store('gate_feed_mA',(field[0]-sat[1]-gate[1])/hi(6.8),(field[1]-sat[0]-gate[0])/lo(6.8))
    charge=field[1]/lo(6.8)
    f_ind=store('field_lamp_mA',(field[0]-led[1])/hi(18.),(field[1]-led[0])/lo(18.))
    t_ind=store('test_lamp_mA',(test[0]-led[1])/hi(18.),(test[1]-led[0])/lo(18.))
    field_idle=9*f_ind[1]     # IO12 D1..8 plus FIO1 D35
    field_upper=field_idle+kin[1]
    field_lower=field_idle+load[1]+f_ind[1]+igate[1]
    test_lower=t_ind[1]+kcmd[1]+di[1]
    limits=dict(field_idle=field_idle,field_upper=field_upper,field_lower=field_lower,
                test_idle=t_ind[1],test_upper=t_ind[1],test_lower=test_lower,
                field_all_keys=field_idle+8*kin[1]+4*(load[1]+f_ind[1]+igate[1]),
                test_all_keys=t_ind[1]+4*(kcmd[1]+di[1]))
    # Worst single-resistor dissipation. Some bounds intentionally combine independent extremes.
    key_max=max(kin[1],kcmd[1])
    ab=rails[1]
    powr=dict(IO12_key_3k3=(key_max*hi(1.1))**2/lo(3.3),
              IO12_key_single_short_3k3=ab**2/lo(3.3),
              IO12_load_shunt_3k3=ab**2/lo(3.3),
              IO12_load_series_3k3=(ab-led[0]-opt[0])**2/lo(3.3),
              IO12_return_3k3=(di[1]*hi(1.65))**2/lo(3.3),
              IO12_ready_18k=(ab-led[0])**2/lo(18),
              S2_DI_2k2=di[1]**2*hi(2.2),
              FIO_input_1k5=key_max**2*hi(1.5),
              FIO_LED_shunt_4k7=opt[1]**2/lo(4.7),
              FIO_gate_6k8_steady=(ab-sat[0]-gate[0])**2/lo(6.8),
              FIO_gate_6k8_bound=ab**2/lo(6.8),
              FIO_gate_clamp_bound=gate[1]*igate[1],
              EL817_CE_steady=sat[1]*di[1],
              EL817_CE_emitter_short=ab**2/(4*lo(1.65)),
              EL817_input=opt[1]*tx[1])
    ratio=dict(FIO_upper=100*sink[1]/fi[0],FIO_pilot=100*igate[1]/fo[0],
               FIO_pilot_charge=100*charge/fo[0],IO12_return=100*di[1]/tx[0],
               S2_DI=100*pull[1]/di[0])
    fault=ab/lo(1.1)
    assert min(kin[0],kcmd[0])>1 and key_max<fault<50 and ab<32 and ab*fault<1000
    assert max(powr.values())<250 and powr['EL817_CE_emitter_short']<150
    assert powr['FIO_gate_6k8_bound']<125 and max(ratio.values())<95
    assert limits['field_lower']<35 and limits['test_lower']<13
    # Orthogonal branch calculations enumerate independent tolerance end points.
    count=0
    for prefix,vsrc in [('upper',field),('pilot',test)]:
        for v,drop,*rs in product(vsrc,opt,*([(1-eps,1+eps)]*6)):
            R=1/sum(1/(3.3*k)for k in rs[:3])
            cur=(v-drop)/(R+1.5*(rs[3]+rs[4]))
            tip=cur-drop/(4.7*rs[-1])
            a,b=items[prefix+'_opto_mA']
            assert a-1.e-6<=tip<=b+1.e-6
            count+=1
    for v,vc,drop,*rs in product(test,sat,opt,*([(1-eps,1+eps)]*4)):
        R=1/sum(1/(3.3*k)for k in rs[:2])
        cur=(v-vc-drop)/(R+2.2*(rs[2]+rs[3]))
        assert di[0]-1.e-6<=cur<=di[1]+1.e-6
        count+=1
    def pack(x):return {k:round(v,6)for k,v in x.items()}
    return dict(scope='Analytical DC envelopes for short bench key holds, nominal room temperature. No load or temperature data. No protection rating.',
        source=bom(),sources=SOURCES,
        assumptions=dict(external_V=rails,field_V=field,test_V=test,logic_V=logic,
          D33_drop_max_V=.80,D25_drop_max_V=.85,wiring_drop_allowance_V=margin,R_fraction=eps,
          indicator_V=led,opto_V=opt,opto_on_Vce=sat,gate_steady_V=gate,fet_on_Vds=fet),
        endpoints_checked=count,ranges=items,
        shunt=dict(MPN='PS06W2F3301T5E',LCSC='C2785667',rating_mW=500,
                   peak_fraction=round(powr['IO12_load_shunt_3k3']/500,6),
                   positions=['R39','R46','R53','R60']),rail_upper_mA=pack(limits),per_part_upper_mW=pack(powr),
        effective_ctr_demand_pct=pack(ratio),key_bank_full_rail_mA=round(fault,6),
        switched_bound_VA=round(ab*fault/1000,6),
        scope_limits=['Positive tolerance extremes are analytic estimates. Field and test totals exclude leakage and inrush.',
        'FIO gate feed is conditional on a conducting opto, 8..12 V gate and clamp behaviour. Confirm Vgs and Vds.',
        '200..400 percent rating for C bins on EL817-G and EL357N-G applies at 5 mA, VCE 5 V, 25 C. Measure transfer here.',
        'No insulation proof, bench limits only. Do not intentionally short anything.'])

if __name__=='__main__':
    d=calc()
    save(DOC/'Limits.json',d)
    print(d['ranges'],d['rail_upper_mA'],d['effective_ctr_demand_pct'])
