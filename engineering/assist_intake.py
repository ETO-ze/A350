"""Rebuild the S48 record blanks and synthetic data. Does not read real units."""
from pathlib import Path
import json,hashlib
from a350 import assist as s

def main():
    data=s.D/'Input'
    data.mkdir(exist_ok=True)
    def force(d):return 85.*(1.+.275*(168.-d)/50.)
    p=dict(format=s.TYPE,record='example',model=s.MODEL,serial='DEMO-85',reference='合成推力范围，仅演示字段',
        free_mm=168.,stroke_mm=50.,length_error_mm=.1,F1_N=85.,F1_error_N=.5,low_C=10.,high_C=35.,
        speed_mm_s=16.,force_error_N=1.,intervals=[dict(from_mm=i,to_mm=i+2,
            min_N=round(force(i+2)-3,4),max_N=round(force(i)+23,4))for i in range(124,164,2)])
    j=dict(format=s.GATE,record='example',id='DEMO-A11B',reference='合成空架，只演示字段',serial=p['serial'],
        low_deg=39.5,high_deg=90.5,angle_error_deg=.1,upper_offset_mm=.03,lower_offset_mm=.03,offset_error_mm=.02,
        upper_flex_mm=.06,lower_flex_mm=.08,end_tilt_deg=.4,tilt_error_deg=.1,service_deg=104.4,service_error_deg=.1,free_mm=168.,free_error_mm=.1)
    assert tuple(j)==s.VER and tuple(p)==s.KEYS
    c=dict.fromkeys(p)
    c.update(format=s.TYPE,record='supplier',model=s.MODEL,
        intervals=[dict(from_mm=x['from_mm'],to_mm=x['to_mm'],min_N=None,max_N=None)for x in p['intervals']])
    h=dict.fromkeys(j)
    h.update(format=s.GATE,record='measurement')
    for file,item in [('CurveBlank',c),('FixtureBlank',h),('CurveExample',p),('FixtureExample',j)]:
        (data/(file+'.json')).write_text(json.dumps(item,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')
    names=['BOM.csv','Drill.csv','Work.csv','Torque.csv','Buckets.csv','Input/CurveExample.json','Input/FixtureExample.json']
    hashes={k:hashlib.sha256((s.D/k).read_bytes()).hexdigest()for k in names}
    print('HASHES='+str(hashes).replace(', ',',\n        '))
    if hashes==s.HASHES:print(s.matched(p,j))
    else:print('Confirm the new tables before updating the offline reader.')

if __name__=='__main__':main()
