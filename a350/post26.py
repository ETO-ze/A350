"""Offline B02 trial post measurement and placement aid. Standard library only."""
import argparse,csv,itertools,json,math,sys
from pathlib import Path
from decimal import Decimal,InvalidOperation

HEAD='serial lot operator gauge H d X1 Y1 Z1 E1 X2 Y2 Z2 E2 U thread1 thread2'.split()
STATIONS=((-52,-52),(-52,52),(52,-52),(52,52))
M=lambda v:Decimal(str(v))

def blank(path,n):
    dest=Path(path)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('x',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([HEAD]+[['']*len(HEAD)for _ in range(n)])

def read(path):
    with open(path,encoding='utf-8-sig',newline='')as f:
        rr=csv.reader(f,strict=True)
        if next(rr,None)!=HEAD:raise ValueError('请用 B02 原表头，顺序也请保留')
        rows=[]
        for r in rr:
            if len(r)!=len(HEAD):raise ValueError('列数不符')
            rows.append(dict(zip(HEAD,r)))
    return rows

def demo():
    return [dict(zip(HEAD,[f'SIM{i}','SYNTH','DEMO','SIM',str(z),'18.01','0.01','0.01',
                        '18','15.12','-0.01','0.01','17.99','15.08','0.005','OK','OK']))
            for i,z in enumerate(('69.983','69.998','70.024','70.011'),1)]

def numbers(rows,example=False):
    if len(rows)not in(1,4):raise ValueError('每份读数须为试件 1 根或整组 4 根')
    out={};issues=[]
    for r in rows:
        if set(r)!=set(HEAD) or any(not v.strip() for v in r.values()):raise ValueError('缺少记录或读数')
        tag=r['serial'].strip().upper()
        if tag in out:raise ValueError('支柱序号重复')
        if not example and (r['lot'].strip().upper()=='SYNTH'or tag.startswith('SIM')):
            raise ValueError('示例不作为实测')
        vals={}
        for k in HEAD[4:-2]:
            try:v=M(r[k])
            except InvalidOperation:raise ValueError(tag+' '+k+' 读数无法解析')from None
            if not v.is_finite() or v.copy_abs()>1000 or v.as_tuple().exponent< -8:
                raise ValueError(tag+' '+k+' 读数范围或精度异常')
            vals[k]=v
        u=vals['U']
        if u<=0:raise ValueError(tag+' U 须大于零')
        for name,t in [('H',70),('d',18),('Z1',18),('Z2',18),('X1',0),('Y1',0),('X2',0),('Y2',0)]:
            lim=M('.05'if name[0]in'XY'else'.10')
            if abs(vals[name]-t)+u>lim:issues.append(tag+' '+name+' 区间超界')
        for face in '12':
            e=vals['E'+face]
            if e-u<15 or e+u>vals['Z'+face]-u:issues.append(tag+' 端'+face+' 有效牙长或全径深待核')
            if r['thread'+face].strip().upper()!='OK':issues.append(tag+' 端'+face+' 6H 规检未确认')
        out[tag]=vals['H'],u
    return out,issues

def plane(seq,data):
    # Four heights at (-52,-52),(-52,+52),(+52,-52),(+52,+52) in millimetres.
    a,b,c,d=[data[t][0]for t in seq]
    u=sum(data[t][1]for t in seq)
    twist=abs(a-b-c+d)
    x=c+d-a-b
    y=b+d-a-c
    slope=math.hypot(float(x),float(y))/208.
    return {'order':list(seq),'diagonal_error_mm':float(twist),'worst_diagonal_mm':float(twist+u),
            'max_fit_residual_mm':float(twist/4),'height_spread_mm':float(max(a,b,c,d)-min(a,b,c,d)),
            'slope_x_mrad':float(x/208*1000),'slope_y_mrad':float(y/208*1000),
            'tilt_deg':round(math.degrees(math.atan(slope)),7)}

def evaluate(rows,example=False):
    data,issues=numbers(rows,example)
    result={'mode':'模拟样例'if example else'用户输入，未见证','count':len(data),'review':issues,
            'note':'仅作空台首件预检。实配还需核端面、沉孔、螺纹、贴合、平行度及紧固要求。'}
    if issues or len(data)==1:return result
    plans=[plane(seq,data)for seq in itertools.permutations(sorted(data))]
    a=min(plans,key=lambda v:(v['worst_diagonal_mm'],v['tilt_deg'],v['order']))
    result.update({'given_order':plane(tuple(data),data),'candidate':a,
                   'trial_positions':[{'post':name,'x':x,'y':y,'bottom':f'B01.{i+5:02d}',
                                      'top':f'B03.{i+1:02d}'}for i,(name,(x,y))in enumerate(zip(a['order'],STATIONS))]})
    return result

def main():
    ap=argparse.ArgumentParser(description='Q26 B02 支柱。Drive 见图 33，S48 见图 30。选 1 根或 4 根核读数。')
    g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--blank',metavar='CSV');g.add_argument('--demo',action='store_true')
    g.add_argument('--measure',metavar='CSV')
    ap.add_argument('--single',action='store_true',help='生成单根试样表')
    args=ap.parse_args()
    if args.single and not args.blank:ap.error('--single 仅用于 --blank')
    try:
        if args.blank:
            blank(args.blank,1 if args.single else 4);return 0
        answer=evaluate(demo()if args.demo else read(args.measure),args.demo)
        print(json.dumps(answer,indent=2,ensure_ascii=False))
        return 2 if answer['review']else 0
    except (OSError,ValueError,csv.Error)as e:
        print('B02  '+str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
