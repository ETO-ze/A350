"""Trace v2. Read-only interval data, not a motor controller or a CAN transmitter."""
import csv,hashlib,json,time
from collections import Counter
from pathlib import Path
from struct import unpack_from
from .spec import ROOT,MODELS
from .transport import seal,ERRORS,decode
MAGIC=b'\xa6\x35\x02\xfc'
LENGTH=252
CAP=5_000_000
FIX=ROOT/'verification'/'Trace'
CHANNELS={1:(33,14),2:(20,60),3:(50,36),4:(33,14),5:(33,14),6:(50,5.5)}
FLAGS=('under_voltage','drive','overheat','encoder','stall','uncalibrated')
REJECTS=tuple('CAN'+str(i)+'_'+s for i in (1,2)for s in ('format','other','unknown_id','wrong_bus','wrong_host'))
SCOPE='仅为 S2 在读取 FIFO 时观察到的电机端反馈。未验证机械零位、载荷、绝缘、温升裕量或动作许可。'
def convert(raw,scale):return round((2*raw-65535)*scale/65535,7)
def need(w,why):
    if not w:raise ValueError('Trace '+why)
def record(b):
    need(len(b)==LENGTH and b[:4]==MAGIC and seal(b[:-2])==b,'header_or_crc')
    tick,us,fio,di,flags,error=unpack_from('<IIBBBB',b,4)
    span,late,seen,alarms=unpack_from('<IHBB',b,26)
    need((tick&3)==0 and flags<=15 and di<=15 and seen<=63 and alarms<=63 and span>0,'header_fields')
    state=dict(tick=tick,end_us=us,span_us=span,missed_windows=late,seen=seen,alarm_mask=alarms,
               fio=fio,di=di,echo=flags&1,power=(flags>>1)&1,stop=(flags>>2)&1,can_up=(flags>>3)&1,
               fault=ERRORS[error]if error<len(ERRORS)else'unknown-'+str(error),**dict(zip(REJECTS,b[16:26])))
    rows=[]
    for i in range(6):
        a=i+1
        k=34+36*i
        count2,count24,alarm,allflags,modes,kind,status,reserved=b[k:k+8]
        count=count2+count24
        need(not reserved and bool(seen>>i&1)==bool(count)and bool(alarms>>i&1)==bool(alarm),'mask')
        raw=b[k+8:k+16];fault=b[k+26:k+34]
        need(alarm or not any(fault),'alarm_bytes')
        first,last,hot,lo,hi=unpack_from('<5H',b,k+16)
        gap=unpack_from('<H',b,k+34)[0]
        row=dict(tick=tick,axis=a,bus=1+i//3,model=MODELS[i],count2=count2,count24=count24,count21=alarm,
                 flags=' '.join(decode(FLAGS,allflags)),modes=' '.join(decode(('reset','cali','motor','unknown'),modes)),
                 alarm_or=fault.hex().upper()if alarm else'')
        if count:
            need(kind in (2,24)and (count2 if kind==2 else count24),'last_type')
            need(allflags<64 and allflags|(status&63)==allflags and modes<16 and modes&(1<<(status>>6)),'state_bits')
            angle,speed,nm,temp=unpack_from('>HHHH',raw)
            need(lo<=nm<=hi and hot>=temp and last<=first<=span and gap<=span,'extrema')
            if count==1:
                need(lo==nm==hi and hot==temp and not gap and first==last and
                     allflags==status&63 and modes==1<<(status>>6),'singleton')
            if first!=65535 and max(count2,count24)<255:
                need(gap<=first-last<=(count-1)*gap,'time_range')
            speed_max,nm_max=CHANNELS[a]
            row.update(last_type=kind,last_status=status,raw_be=raw.hex().upper(),
                       pos_rad=convert(angle,12.57),speed_rad_s=convert(speed,speed_max),torque_Nm=convert(nm,nm_max),
                       last_C=temp/10,max_C=hot/10,min_Nm=convert(lo,nm_max),max_Nm=convert(hi,nm_max),
                       first_age_us=first,last_age_us=last,max_inside_us=gap)
        else:
            need(not any(b[k+3:k+26]+b[k+34:k+36]),'stale_measurement')
        rows.append(row)
    return state,rows

def frames(data):
    """Skip malformed bytes only with an explicit gap event and byte offset."""
    i=0
    while i<len(data):
        j=data.find(MAGIC,i)
        if j<0:
            yield i,'unframed',len(data)-i
            break
        if j>i:yield i,'unframed',j-i
        if j+LENGTH>len(data):
            yield j,'incomplete',len(data)-j
            break
        try:parsed=record(data[j:j+LENGTH])
        except ValueError as e:
            yield j,str(e).split()[-1],1
            i=j+1
        else:
            yield j,None,parsed
            i=j+LENGTH

def analyse(data,axes=tuple(range(1,7)),gap_us=18000,*,demo=False):
    need(len(data)<=CAP,'capture_too_large')
    need(axes and len(axes)==len(set(axes))and set(axes)<=set(CHANNELS),'select_1_to_6_once')
    need(10000<=gap_us<=39000,'gap_us_out_of_range')
    counts=Counter();events=[];windows=[];allrows=[];previous=None
    tail={};summary={k:dict(axis=k,model=MODELS[k-1],observed_windows=0,missing_windows=0,packets=0,
            type2=0,type24=0,type21=0,max_gap_us=0,peak_abs_Nm=None,peak_C=None)for k in range(1,7)}
    def note(reason,axis=0,detail=''):
        counts[reason]+=1
        if len(events)<512:events.append(dict(offset=at,window=len(windows),axis=axis,reason=reason,detail=detail))
    at=0
    for at,err,pair in frames(data):
        if err:
            note(err,detail=str(pair));tail.clear()
            continue
        w,rows=pair;windows.append(w)
        if previous is not None:
            if (w['tick']-previous['tick'])%2**32!=4 or (w['end_us']-previous['end_us'])%2**32!=w['span_us']:
                note('clock_gap');tail.clear()
        previous=w
        if not 38000<=w['span_us']<=42000:note('window_length',detail=str(w['span_us']))
        if w['missed_windows']:note('uart_backlog',detail=str(w['missed_windows']))
        if w['fault']!='OK':note('board_fault',detail=w['fault'])
        for k in ('echo','power','can_up'):
            if not w[k]:note('missing_'+k)
        if w['stop']:note('stop_key')
        for field in REJECTS:
            if w[field]:note(field,detail=str(w[field]))
        for r in rows:
            allrows.append(r);a=r['axis'];s=summary[a];n=r['count2']+r['count24']
            s['type21']+=r['count21']
            if r['count21']:note('alarm',a,r['alarm_or'])
            if max(r['count2'],r['count24'],r['count21'])==255:note('count_limit',a)
            if not n:
                s['missing_windows']+=1
                if a in axes:note('missing_axis',a)
                tail.pop(a,None)
                continue
            if a not in axes:note('unselected_axis',a)
            if r['flags']:note('feedback_fault',a,r['flags'])
            if 'unknown'in r['modes']:note('mode_unknown',a)
            if r['max_C']>=75:note('temperature',a,str(r['max_C']))
            if r['first_age_us']==65535:note('age_limit',a)
            start=w['span_us']-r['first_age_us']
            outside=start+tail.get(a,0)
            r['gap_from_previous_us']=outside if a in tail else None
            gap=max(outside,r['max_inside_us'],r['last_age_us'])
            if gap>gap_us:note('sample_gap',a,str(gap))
            tail[a]=r['last_age_us']
            s['max_gap_us']=max(s['max_gap_us'],gap)
            s['peak_abs_Nm']=max(s['peak_abs_Nm']or 0.,abs(r['min_Nm']),abs(r['max_Nm']))
            s['peak_C']=max(s['peak_C']or 0.,r['max_C'])
            s['observed_windows']+=1;s['packets']+=n;s['type2']+=r['count2'];s['type24']+=r['count24']
    if len(windows)<3:note('short_capture')
    return (dict(status='hold'if counts else 'synthetic'if demo else 'observed',synthetic=demo,
            expected_axes=list(axes),limit_us=gap_us,source_sha256=hashlib.sha256(data).hexdigest(),source_bytes=len(data),
            rejected_frames={k:sum(w[k]for w in windows)for k in REJECTS},
            windows=len(windows),axis_summary=list(summary.values()),issues=dict(counts),events=events,
            omitted_events=sum(counts.values())-len(events),scope=SCOPE,enable_power=False,enable_motion=False),
            windows,allrows)

def capture(port,n,*,factory=None,clock=time.monotonic):
    """Read RX only, align the partial first interval, retain any later wire errors."""
    need(3<=n<=15000,'records_out_of_range')
    if factory is None:
        import serial
        factory=serial.Serial
    stream=factory(port=None,baudrate=115200,bytesize=8,parity='N',stopbits=1,timeout=.08,
                   xonxoff=False,rtscts=False,dsrdtr=False)
    stream.dtr=stream.rts=False
    stream.port=port
    buf=bytearray();prefix=b'';aligned=False
    with stream:
        until=clock()+n*.04+1.2
        while clock()<until and len(buf)<n*LENGTH:
            part=stream.read(min(4096,n*LENGTH-len(buf),max(1,stream.in_waiting)))
            buf.extend(part)
            if not aligned and len(buf)>=LENGTH:
                start=buf.find(MAGIC)
                if start<0:
                    if len(buf)>=2*LENGTH:aligned=True
                elif start>=LENGTH:aligned=True
                elif len(buf)>=start+LENGTH:
                    # At most one incomplete interval at open. Never conceal
                    # a malformed packet or garbage in the middle.
                    if seal(buf[start:start+LENGTH-2])==buf[start:start+LENGTH]:
                        prefix=bytes(buf[:start]);del buf[:start]
                    aligned=True
    return bytes(buf),prefix

def export(folder,result,*,prefix=b''):
    summary,windows,axes=result
    if prefix:(folder/'Leading.bin').write_bytes(prefix)
    for fn,rows in [('Windows',windows),('Axes',axes),('Events',summary['events'])]:
        if not rows:continue
        names=list(dict.fromkeys(key for row in rows for key in row))
        with (folder/(fn+'.csv')).open('x',encoding='utf-8-sig',newline='')as f:
            w=csv.DictWriter(f,names,lineterminator='\n')
            w.writeheader();w.writerows(rows)
    with (folder/'Summary.json').open('x',encoding='utf-8',newline='\n')as f:
        json.dump(summary,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def command(sub):
    p=sub.add_parser('trace',help='专用 Trace 固件六轴监听记录。只有 --port 会读取串口，不发送命令')
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--input',type=Path,help='已保存的 J7 二进制记录')
    g.add_argument('--example',choices=('normal','loss','alarm','wrong'),nargs='?',const='normal',
                   help='Cortex-M4 虚拟外设记录，默认 normal')
    g.add_argument('--port',help='仅连接 Trace 版 J7 TX 对应的本地接收串口')
    p.add_argument('--records',type=int,help='仅 --port，默认 250 个窗口，范围 3 至 15000')
    p.add_argument('--axes',type=int,nargs='+',default=list(range(1,7)),help='预期的轴号，默认 1 至 6')
    p.add_argument('--gap-us',type=int,default=18000,help='预期最大读取间隔 10000–39000 µs，默认 18000')
    p.add_argument('--out',type=Path,help='新目录。--port 时必填，以便保留原始字节')
def run(a):
    live=a.port is not None
    need(not live or (a.out and a.port.strip()),'provide_output_directory_and_port')
    need(live or a.records is None,'records_only_with_port')
    need(10000<=a.gap_us<=39000,'gap_us_out_of_range')
    need(len(a.axes)==len(set(a.axes))and set(a.axes)<=set(CHANNELS),'invalid_axis_set')
    if a.out and a.out.exists():raise ValueError('Trace 输出目录已存在，请指定新目录')
    prefix=b''
    if live:
        n=250 if a.records is None else a.records
        need(3<=n<=15000,'records_out_of_range')
        a.out.mkdir(parents=True,exist_ok=False)
        data,prefix=capture(a.port,n)
    else:
        src=a.input or FIX/(a.example+'.bin')
        with src.open('rb')as f:data=f.read(CAP+1)
        need(len(data)<=CAP,'capture_too_large')
        if a.out:a.out.mkdir(parents=True,exist_ok=False)
    if a.out:
        with (a.out/'J7.bin').open('xb')as f:f.write(data)
    demo=bool(a.example)or any(p.read_bytes()==data for p in FIX.glob('*.bin'))
    result=analyse(data,a.axes,a.gap_us,demo=demo)
    r=result[0];r['ignored_initial_bytes']=len(prefix)
    if live:
        r['requested_windows']=n
        if r['windows']!=n:
            r['status']='hold'
            r['issues']['capture_count']=1
    if a.out:
        export(a.out,result,prefix=prefix)
        r['saved']=str(a.out)
    return {k:v for k,v in r.items()if k!='events'}|dict(first_events=r['events'][:4])
