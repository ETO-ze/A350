"""DC link sensitivity and shaft load duty, no physical clamp model."""
from .final_services import *
# Hypothetical changes around project values, not component tolerance claims.
VARIANTS=[
 ('sole_cap',1.,0.,1.,1.),('documented_bleed',1.,1.,1.,1.),
 ('cap_low',.8,1.,1.,1.),('supply_high',1.,1.,1.05,1.),
 ('bleed_weaker',1.,1.05,1.,1.),('combined',.8,1.05,1.05,1.),
 ('combined_partial',.8,1.05,1.05,.5),('combined_no_bleed',.8,0.,1.05,1.)]

def run(s,z,u):
    tau=z['rigid']+s['cable'][:,:6]
    shaft=tau*s['v']
    p=shaft.sum(1)
    # Piecewise constant net back power at interval midpoints. Independent
    # energy integral, with exact linear leak over each 10 ms interval.
    P=-.5*(p[:-1]+p[1:])
    cap=np.array([x[1]for x in VARIANTS])*u['dsr_nominal_capacitance_F']
    r=np.array([x[2]for x in VARIANTS])*u['bleed_ohm']
    src=np.array([x[3]for x in VARIANTS])*u['rated_bus_V']
    eta=np.array([x[4]for x in VARIANTS])
    k=np.divide(2.,r*cap,out=np.zeros_like(cap),where=r>0)
    decay=np.exp(-DT*k)
    work=np.divide(-np.expm1(-DT*k),k,out=np.full_like(cap,DT),where=k>0)
    low=.5*cap*src**2;hi=.5*cap*u['dsr_trip_V']**2
    E=low.copy();mx=low.copy();at=np.zeros_like(E);first=-np.ones(len(E),dtype=int)
    for j,x in enumerate(P,1):
        E=np.maximum(low,decay*E+work*(eta*x if x>0 else x))
        at[E>mx]=j
        mx=np.maximum(mx,E)
        first[(first<0)&(E>=hi)]=j
    rows=[]
    for i,(name,_,_,_,_)in enumerate(VARIANTS):
        rows.append(dict(path=s['name'],scenario=name,source_V=num(src[i]),cap_uF=num(cap[i]*1e6),
                  bleed_ohm=num(r[i])if r[i]else'absent',eta=num(eta[i]),headroom_J=num(hi[i]-low[i]),
                  unregulated_excursion_J=num(mx[i]-low[i]),unused_headroom_J=num(hi[i]-mx[i]),
                  threshold_reached=int(first[i]>0),first_s=num(first[i]*DT)if first[i]>0 else'',
                  first_event=s['events'][first[i]] if first[i]>0 else '',peak_time_s=num(at[i]*DT)))
    return rows

def main():
    verify();u=json.loads(ALLOCATION.read_bytes())
    ref={z['path']:z for z in read(OUT/'Services/Regeneration.csv')}
    rows=[]
    errors=[]
    for name in NAMES:
        s=path(name);a=run(s,cache(s),u)
        check(abs(a[0]['unregulated_excursion_J']-float(ref[name]['ideal_swing_J']))<1.e-7,'energy integration')
        errors.append(abs(a[1]['unregulated_excursion_J']-float(ref[name]['bleed_swing_J'])))
        rows.extend(a)
    table('Services/Reservoir.csv',rows)
    bounds=[]
    for nm,*_ in VARIANTS:
        tests=[q for q in rows if q['scenario']==nm]
        worst=min(tests,key=lambda z:z['unused_headroom_J'])
        bounds.append(dict(case=nm,path=worst['path'],remaining_J=worst['unused_headroom_J'],
               worst_r350_J=next(t['unused_headroom_J']for t in tests if t['path']=='R350'),
               reaches=sum(t['threshold_reached']for t in tests)))
    table('Services/ReservoirCases.csv',bounds)
    check(max(errors)<.003,'bleed integration mismatch',max(errors))
    data('Services/Reservoir.json',dict(scenarios=len(rows),max_previous_minus_exact_abs_J=num(max(errors)),summary=bounds,
       scope='Conditional energy budget only, ideal non-sinking supply and 10 ms interval average shaft work. The calculation with no clamp is truncated conceptually at the first threshold crossing. Negative arithmetic reserve is demand for dissipation or other losses, not predicted bus failure. No pre-charge, actual electrical efficiency, bus waveform, validated ratings, thermal or overvoltage protection.')
    )
    print('scenarios',len(rows),'max independent integration delta J',max(errors))
if __name__=='__main__':main()
