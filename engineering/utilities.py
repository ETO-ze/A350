"""Cold air preparation, pneumatic cross-connections and prototype energy envelopes."""
import math,json
import numpy as np
from .installation import OUT
from .field import source,D
from .export import writecsv
from a350 import spec as s
VER=s.ROOT/'verification'
def air():
    rows=[];ports=set()
    def hose(line,a,b,d,desc,cut='现场实量'):
        for port in (a,b):
            if port in ports:raise ValueError('double termination '+port)
            ports.add(port)
        rows.append([line,a,b,d,desc,cut])
    hose('AA01','SHOP.OUT','AV0.1','8','干燥无油气源至可锁定手动排气阀')
    hose('AA02','AV0.2','FR.1','8','先隔离，过滤减压')
    hose('AA03','FR.2','PG.IN','8','残压表、超压保护和受控进排气组件')
    hose('AA04','PG.OUT','MAN.IN','8','目标表压 0.55 MPa，先在台架设定')
    hose('AA05','MAN.1','PS0.P','4','总压就绪')
    for j in (1,2,3):hose(f'AA0{j+5}',f'MAN.{j+1}',f'V{j}.1','6','供气')
    for j,port,code in [(1,2,'L'),(2,4,'U')]:
        hose('AP'+str(j)+'A',f'V1.{port}',f'T{code}.IN','4','无电锁紧' if j==1 else'得电解锁')
        hose('AP'+str(j)+'B',f'T{code}.B',f'PS{j}.P','4','支管尽短，接校验表核实掉压阈值')
    hose('AE1','V3.2','TE.IN','6','两只真空发生器共同驱动，分开抽气')
    for i,k in enumerate('AB',3):
        hose('AE'+str(i),'TE.'+k,f'EJ{i}.1','6','单独通气至喷射器，3 口原装消声排气')
        hose('AV'+str(i)+'A',f'EJ{i}.2',f'TV{i}.IN','4','负压侧，含独立真空过滤')
        hose('AV'+str(i)+'B',f'TV{i}.B',f'PS6{k}.P','4','该吸盘专用检测')
    for r in source('Cut.csv'):
        id=r['编号']
        if id.startswith(('AH','AT')):
            a=r['起点']
            h={'AHLOCK':'黄环，锁','AHUNLOCK':'红环，解锁','AH5':'蓝环，开爪','AH3':'灰环 3，负压 A','AH4':'灰环 4，负压 B'}
            hose(id,a,r['终点'],'4',h.get(id,'工具端短管'),r['备料每根_mm'])
    for tag,a in enumerate(['AV0.3','V1.3','V1.5','V2.3','V3.3','EJ3.3','EJ4.3','MH16.B'],1):
        hose('EX'+str(tag),a,'ATM.'+str(tag),'—','原装排气或按手册安装足流量消声器，不能封堵','—')
    writecsv(OUT/'Air.csv',['管号','口A','口B','管外径_mm','用途','毛坯_mm'],rows)
    print('air schedule',len(rows))
    return rows

def compute():
    # Branch current envelopes are explicit engineering allocations, never estimates of supply current from Kt.
    rcold=.024
    r=rcold*(1+.00393*(65.-20))
    wires={u['编号']:float(u['备料每根_mm'])*.001 for u in source('Cut.csv')}
    per=source('Forces.csv',VER)
    rows=[]
    for j,(name,cur,prot,kt) in enumerate(zip(s.MODELS,[1.,2.5,2.5,.75,.75,.5],[3,5,5,3,3,2],[1.48,2.36,1.09,1.48,1.48,.94]),1):
        a=per[j-1]
        assert a['module']==name
        lead=wires['48-'+str(j)]
        rms=float(a['time_rms_Nm'])/kt
        peak=float(a['rigid_peak_Nm'])/kt
        voltage=2*r*lead*cur
        assert voltage<1.
        rows.append([j,name,round(lead,4),cur,prot,round(voltage,4),round(voltage*cur,4),kt,round(rms,3),round(peak,3)])
    writecsv(VER/'BranchPower.csv','joint type cut_one_way_m budget_DC_A candidate_fuse_A wire_drop_V wire_loss_W Kt_Nm_per_Arms phase_rms_proxy_A phase_max_proxy_Arms'.split(),rows)
    loads=source('CycleLoads.csv',VER)
    t,ke,out,neg=np.array([[float(r[k]) for k in ['time_s','rigid_kinetic_J','positive_mech_W','negative_mech_W']]for r in loads]).T
    # A simple ambient-to-disc switch point. Not an assertion of delivered flow or of holding time.
    airdata={}
    for a,b in [('AH3','AT3'),('AH4','AT4')]:
        L=(wires[a]+wires[b])*1000
        airdata[a]=round(math.pi*1.25**2*L/1000.,2)
    f=1.05
    coils=3*2.6/24*f
    supply=48.;threshold=53.;res=2200.;caps=.0088
    u=dict(model='calculated, provisional, no test measurements',rated_bus_V=supply,
      bus_budget_A=sum(i[3]for i in rows),allocated_W=sum(i[3]for i in rows)*48.,
      lead_max_drop_V=max(i[5]for i in rows),lead_total_loss_W=round(sum(i[6]for i in rows),3),
      wire_65C_ohm_per_m=round(r,6),mechanical_peak_out_W=round(float(max(out)),4),
      mechanical_peak_negative_W=round(float(max(neg)),4),
      negative_cycle_J=round(float(np.trapezoid(neg,t)),4),negative_avg_W=round(float(np.trapezoid(neg,t)/t[-1]),4),
      kinetic_peak_J=round(float(max(ke)),5),dsr_trip_V=threshold,dsr_switches=[0,1,1,0,1,0],
      dsr_nominal_capacitance_F=caps,dsr_only_J_at_48V=round(.5*caps*supply**2,3),
      dsr_48to53_J=round(.5*caps*(threshold**2-supply**2),3),bleed_ohm=res,
      bleed_W_at_53V=round(threshold**2/res,4),bleed_dsr_only_53to10_s=round(caps*res*math.log(threshold/10),2),
      each_valve_nominal_A=round(2.6/24,4),coils_25v2_A=round(coils,4),
      q1_through_q4_budget_A=round(coils+.030,4),board_external_loads_A=round(coils+.030+.240,4),
      estimated_vol_ml=airdata,one_pad_ideal_45kPa_N=round(45000*math.pi*.008**2,3),
      test_piece_weight_N=round(.06*9.80665,3),center_to_innermost_surface_P5_mm=round(27.573-8.4,3))
    assert u['q1_through_q4_budget_A']<.8 and 75.-sum(v*(2**i)for i,v in enumerate(u['dsr_switches']))==threshold
    (VER/'Utilities.json').write_text(json.dumps(u,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print(u)
if __name__=='__main__':air();compute()
