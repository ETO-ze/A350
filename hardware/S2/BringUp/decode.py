"""Convert copied S2 monitor lines to JSON without opening a port or sending data."""
import argparse
import json
import re
import sys
from pathlib import Path

def require(test, field):
    if not test:
        raise ValueError('Invalid '+field)

def decode(line, vdda=3.3):
    require(0 < vdda <= 3.6,'VDDA')
    items=line.strip().split()
    keys='ARM_N HSE LIM ENC IDX DI_N FLT_N KEY_N VBUS_N ADC ADS IMU NOR C1 C2 R485'.split()
    require(len(items)==len(keys) and [p.partition('=')[0] for p in items]==keys,'S2 fields')
    row={p.partition('=')[0]:p.partition('=')[2] for p in items}
    for key,n in [('ARM_N',2),('HSE',1),('LIM',8),('IDX',4),('DI_N',4),('FLT_N',2),('KEY_N',1),('VBUS_N',1)]:
        require(len(row[key])==n and set(row[key])<={'0','1'},key)
    def hexval(s,d):
        require(re.fullmatch('[0-9A-F]{'+str(d)+'}',s),'hex value')
        return int(s,16)
    def vector(k,n):
        a=row[k].split(',')
        require(len(a)==n,k)
        return a
    enc=[hexval(x,8 if i==0 else 4) for i,x in enumerate(vector('ENC',4))]
    axes={a:dict(count=enc[i],index_pin=int(row['IDX'][i]),
                 min_closed=row['LIM'][2*i]=='1',max_closed=row['LIM'][2*i+1]=='1')
          for i,a in enumerate('XYZA')}
    def voltage(s,ratio):
        if s=='ERR':return None
        require(re.fullmatch('[0-9]{4}',s) and int(s)<=4095,'ADC code')
        return round(int(s)*vdda*ratio/4095,5)
    def external(s,scale):
        if s=='ERR':return None
        code=hexval(s,4)
        if code>=32768:code-=65536
        return round(code*.000125*scale,5)
    analog=dict(zip(['vin_protected_v','vs_v','adc0_v','adc1_v'],
                    [voltage(x,r) for x,r in zip(vector('ADC',4),[11,3,1,1])]))
    analog.update(zip(['vin0_v','vin1_v','iin0_ma','iin1_ma'],
                      [external(x,r) for x,r in zip(vector('ADS',4),[4,4,10,10])]))
    def bus(key):
        s=row[key]
        if s=='OFF':return {'listening':False}
        require(re.fullmatch(r'[0-9A-F]{8}/(?:-|S[0-9A-F]{3}[DR]|E[0-9A-F]{8}[DR])/[01]',s),key)
        n,header,lost=s.split('/')
        return dict(listening=True,count=int(n,16),last=None if header=='-' else header,lost=lost=='1')
    require(row['IMU']=='ERR' or re.fullmatch(r'[0-9A-F]{2}',row['IMU']),'IMU')
    hexval(row['NOR'],6)
    require(re.fullmatch('[0-9A-F]{8}/[0-9A-F]{2}/[0-9A-F]{8}',row['R485']),'R485')
    count,rx,errors=(int(x,16) for x in row['R485'].split('/'))
    return dict(schema='robobridge-s2/monitor-v1',arm_n=row['ARM_N'],hse_ready=row['HSE']=='1',
                axes=axes,digital_inputs=[x=='0' for x in row['DI_N']],
                rail_faults=dict(zip(['5VS','VEX'],[x=='0' for x in row['FLT_N']])),
                key_pressed=row['KEY_N']=='0',vbus_detected=row['VBUS_N']=='0',vdda_assumed_v=vdda,
                nominal_analog=analog,imu_id=row['IMU'],flash_id=row['NOR'],
                can1=bus('C1'),can2=bus('C2'),rs485=dict(count=count,last=rx if count else None,errors=errors))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path,nargs='?',help='UTF-8 serial log, defaults to stdin')
    ap.add_argument('--vdda',type=float,default=3.30,help='Measured analog supply in volts')
    args=ap.parse_args()
    stream=None
    count=0
    try:
        stream=args.file.open(encoding='utf-8-sig') if args.file else sys.stdin
        for n,line in enumerate(stream,1):
            if not line.strip() or line.startswith('RBG4 S2 | MONITOR |'):continue
            try:result=decode(line,args.vdda)
            except ValueError as exc:raise ValueError(f'Line {n} / {exc}') from exc
            print(json.dumps(result,ensure_ascii=True,allow_nan=False))
            count+=1
        if not count:raise ValueError('No complete S2 sample')
    except (ValueError,OSError) as exc:
        print(str(exc),file=sys.stderr)
        return 2
    finally:
        if stream and stream is not sys.stdin:stream.close()
    return 0

if __name__=='__main__':
    sys.exit(main())
