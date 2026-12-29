"""IO12 bench. Decode a strict sequence of original 72-byte reports, no actuation API."""
import argparse
import csv
from decimal import Decimal
import io
import re
import hashlib
import json
import sys
import time
from pathlib import Path
if __package__:
    from .transport import Mode,report
else:
    from transport import Mode,report

HERE=Path(__file__).resolve()
EXAMPLE=HERE.parents[1]/'hardware'/'IO12'/'Documents'/'Virtual.j7'
SAMPLE_BYTES=72
# plan_begin seeds the six model coordinates in the shipped read-only image.
BENCH_POSE=(115.70,85.80,-101.90,0.,-73.91,-115.70)
DWELL=6
MAX_FRAMES=4500
HDR=b'\xa6\x35\x01'
INPUT_LABELS=('锁紧气压','解锁气压','T1 编码','T2 编码','夹爪闭合','真空达标','夹爪张开','独立锁定')
PILOT_LABELS=('解锁','张爪','真空','照明')
SEQUENCE=(0,)+tuple(v for j in range(1,13)for v in (1<<(j-1),0))

def route(j):
    if not 1<=j<=12:raise ValueError('只接受 S1 至 S12')
    if j<=8:
        title=INPUT_LABELS[j-1]
        links=[f'IO12 J{j}',f'FIO1 J{j}.2',f'FIO1 U{j}',f'FIO1 D{j+8}','FIO1 J9.6','S2 J9.6']
    else:
        i=j-9
        pilot=f'J{10+i//2}.{2+i%2}'
        title=PILOT_LABELS[i]
        links=['IO12 '+pilot,'FIO1 '+pilot,f'FIO1 U{10+i}',f'FIO1 Q{i+1}',
               f'FIO1 J{12+i}.2',f'IO12 J{12+i}.2',f'IO12 D{17+i}',f'IO12 U{i+1}',
               f'IO12 J9.{(1,2,4,5)[i]}',f'S2 J{25+i//2}.{1+i%2}',f'S2 U{12+i}']
    v=1<<(j-1)
    return dict(key=f'S{j}',function=title,fio=v&255,di=v>>8,path=links)

def keynum(s):
    s=s.strip().upper()
    if s.startswith('S'):s=s[1:]
    if not s.isascii()or not s.isdigit()or not 1<=int(s)<=12:raise argparse.ArgumentTypeError('S1…S12')
    return int(s)

def signals(mask):
    return ' + '.join(f'S{i+1}'for i in range(12)if mask>>i&1)or'全松开'

def explain(v):
    return f'{signals(v)} [FIO={v&255:02X}, DI={v>>8:02X}]'

class Invalid(ValueError):
    def __init__(self,code,frame,reason):
        self.code=code;self.frame=frame
        super().__init__(f'{code} · 第 {frame} 帧 · {reason}')

class Sequence:
    def __init__(self):
        self.step=0
        self.frames=0
        self.start=None
        self.last=None
        self.dwell=[]
        self.digest=hashlib.sha256()
    @property
    def complete(self):
        return self.step==len(SEQUENCE)-1 and self.dwell[-1]>=DWELL
    def prompt(self):
        if self.complete:return '完成'
        if not self.dwell or self.dwell[-1]<DWELL:return '保持 '+signals(SEQUENCE[self.step])
        mask=SEQUENCE[self.step+1]
        return '按下 '+signals(mask) if mask else '全部松开'
    def accept(self,pkt):
        idx=self.frames+1
        def require(ok,code,msg):
            if not ok:raise Invalid(code,idx,msg)
        try:r=report(pkt)
        except ValueError as e:raise Invalid('FRAME',idx,'帧头、长度、模式或 CRC 异常')from e
        require(r.mode==Mode.BENCH and not r.active,'MODE','需要 A350-ReadOnly 台架模式')
        require(not r.outputs,'OUTPUT','DO 请求非零，停止测试')
        require(r.flags&1,'ECHO','移位回读错误，核对 FIO1 J9 到 S2 J9 六芯线')
        require(r.flags&2,'POWER','S2 电源或禁止输出状态异常')
        require(not r.flags&16,'STOP','本地停止键有效')
        require(r.flags==3,'FLAGS','就绪位或保留位异常')
        require(not (r.ack or r.hot or any(r.measured)),'BUS','检测到驱动反馈，台架必须脱开两路总线')
        require(not (r.cookie or r.sequence or r.error or r.axis or r.tag or r.stage or r.recipe or
                r.origin or r.subtick or r.rejected or r.setup or r.target!=BENCH_POSE or any(r.nm)),
                'STATE','会话、故障、请求或只读初始姿态不符')
        require(not r.di&0xf0,'DI','四路输入之外有置位')
        require(r.tick%4==0,'TICK','采样相位不符')
        if self.last is not None:
            require((r.tick-self.last)&0xffffffff==4,'GAP',f'时标从 {self.last} 到 {r.tick}，应间隔 4 拍')
        v=r.fio|(r.di<<8)
        expected=SEQUENCE[self.step]
        require(v.bit_count()<=1,'MULTI','多路同时置位，检查并线或连按。实收 '+explain(v))
        if not self.dwell:
            require(not v,'INITIAL','开始时需全部松开。实收 '+explain(v))
            self.start=r.tick
            self.dwell.append(1)
        elif v==expected:
            self.dwell[-1]+=1
        else:
            require(self.dwell[-1]>=DWELL,'SHORT',f'{signals(expected)} 仅 {self.dwell[-1]} 帧，至少需 {DWELL} 帧')
            require(self.step+1<len(SEQUENCE),'EXTRA','完成后出现额外输入 '+explain(v))
            need=SEQUENCE[self.step+1]
            detail=''
            if v:detail+='。实收路径 '+' → '.join(route(v.bit_length())['path'])
            require(v==need,'ORDER',f'应为 {explain(need)}，实收 {explain(v)}'+detail)
            self.step+=1
            self.dwell.append(1)
        self.digest.update(pkt)
        self.last=r.tick
        self.frames+=1
    def result(self):
        if not self.complete:
            raise Invalid('INCOMPLETE',self.frames+1,'记录未结束，下一步应'+self.prompt())
        return dict(result='sequence_ok',scope='仅核对台架串口记录，不能证明实体接线、安全状态、载流或 S2 DO',
            frames=self.frames,first_tick=self.start,last_tick=self.last,
            span_ms=(self.frames-1)*40,min_dwell_frames=min(self.dwell),
            sha256=self.digest.hexdigest(),neutral_frames=self.dwell[::2],
            keys=[{**route(j),'frames':self.dwell[2*j-1]}for j in range(1,13)])

def analyze(data):
    if len(data)>MAX_FRAMES*SAMPLE_BYTES:raise ValueError('日志最长 180 秒')
    seq=Sequence()
    for i in range(0,len(data),SAMPLE_BYTES):seq.accept(data[i:i+SAMPLE_BYTES])
    return seq.result()

def check_file(path):
    with Path(path).open('rb')as f:raw=f.read(MAX_FRAMES*SAMPLE_BYTES+1)
    return analyze(raw)

def record(receive,log,notice,clock=time.monotonic):
    """RX callback only. Drop at most one partial leading frame. Reject any later gap."""
    seq=Sequence();buffer=bytearray();deadline=clock()+180;last_byte=clock()
    locked=False
    previous=''
    while not seq.complete:
        now=clock()
        if now>=deadline or now-last_byte>=2:raise TimeoutError('J7 接收超时，记录无效')
        tip=seq.prompt()
        if tip!=previous:notice(tip);previous=tip
        chunk=receive(SAMPLE_BYTES-len(buffer) if locked else 1)
        if not chunk:continue
        last_byte=clock()
        buffer.extend(chunk)
        if not locked:
            # Start can fall in the middle of a status packet. Never skip a corrupt full packet.
            if buffer.endswith(HDR):
                notice(f'对齐帧头，略过前面 {len(buffer)-3} 字节')
                buffer[:]=HDR
                locked=True
            elif len(buffer)>=SAMPLE_BYTES+2:
                raise Invalid('HEADER',1,'未找到只读版 J7 帧头')
            continue
        if len(buffer)==SAMPLE_BYTES:
            pkt=bytes(buffer);buffer.clear()
            log.write(pkt);log.flush()
            seq.accept(pkt)
    return seq.result()

def listen(port,destination):
    # Wire only S2 J7.1 to adapter GND, J7.2 (PD5) to a compatible 3.3 V UART RX.
    # No DTR, RTS, TX, supply or connection to J7.3.
    import serial
    with Path(destination).open('xb') as out:
        with serial.Serial(port=port,baudrate=115200,bytesize=8,parity='N',stopbits=1,
                           timeout=.08,rtscts=False,dsrdtr=False,xonxoff=False) as s:
            return record(s.read,out,lambda t:print(t,flush=True,file=sys.stderr))

WIRING=EXAMPLE.parents[1]/'Wiring'
# The readings cannot redefine either their terminals or the workmanship limits.
REF={
 'Cores.csv':'7152a79728bf146cca989749ad6b7083d9054e35b4708d641ff2387c68c18810',
 'Lengths.csv':'7e2cf9f5887513c01301cb8db1c0d8e68eae1b24a812a0c943ff6c09f8e9a561',
 'Meter-blank.csv':'279fc46eeae4eff9ac8d80e0556d46169394104e70a8a982de45178a855752b0',
 'Plugs.csv':'08474bfe4d0df75465ec1fa4dca7f2ac2c35349dce39e9374ea4006efcb771f7'}
def table(raw):
    try:
        rows=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True))
    except (csv.Error,UnicodeError)as e:
        raise ValueError('请用 UTF-8 逗号分隔的 CSV 文件')from e
    if not rows or not rows[0]or any(len(r)!=len(rows[0])for r in rows):raise ValueError('CSV 列数或空行异常')
    return rows
def ref_table(name):
    raw=(WIRING/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=REF[name]:raise ValueError('基准表已变化，请用同版原件 '+name)
    head,*records=table(raw)
    return [dict(zip(head,r))for r in records]
def wire(name):
    q=name.strip().upper().replace('FIO1.','FIO.')
    rows=ref_table('Cores.csv')
    keys={r['Harness']for r in rows if q in (r['ID'],r['Harness'],r['A'],r['B'],r['A'].rsplit('.',1)[0],r['B'].rsplit('.',1)[0])}
    if q=='K09':keys={'K09A','K09B'}
    if q=='S2.J7.3':keys={'RX'}
    if not keys:raise ValueError('查不到这条线。示例 K09、K09A-2、S2.J9、IO12.J9.4')
    chosen=[r for r in rows if r['Harness']in keys]
    ends={r[k].rsplit('.',1)[0]for r in chosen for k in ('A','B')}
    tips=['断开电源，线号按板端焊盘编号核对。试剪含余量，先比线再压接。']
    if 'H01'in keys:tips.append('两端均为 J9，SH6 至 PH6。VEX 只用 3.3 V，核定完成线长不超过 150 mm。')
    if keys&{'K09A','K09B'}:tips.append('K09A 占 J9 的 1、2、3 孔，K09B 占 4、5、6 孔。两根蓝线单独压接，离板分别通断。')
    if 'RX'in keys:tips.append('J7.3 留空，仅用 3.3 V UART RX 和 GND。禁止接 VCC、TX 和 RS-232。')
    if keys&{'K10','K11'}:tips.append('仅接 FIO1 和 IO12，S2 的先导输出必须拔掉。')
    if keys&{'DC1','DC2','DC3'}:tips.append('断开外部电源再核对极性。三路电源分开保护，保留各自回路。')
    return dict(query=q,lengths=[s for s in ref_table('Lengths.csv')if s['Harness']in keys],
                plugs=[s for s in ref_table('Plugs.csv')if s['Board_ref']in ends],cores=chosen,tips=tips)
def meter(path):
    with Path(path).open('rb')as f:raw=f.read(131073)
    if len(raw)>131072:raise ValueError('文件超过 128 KiB，使用随附核线表')
    head,*rows=table(raw)
    headers='Harness Type ID A B Unit Limit Measured'.split()
    if head!=headers:raise ValueError('表头必须与 Meter-blank.csv 相同')
    rem={r['ID']:r for r in ref_table('Meter-blank.csv')}
    if len(rows)!=len(rem)or len(rem)!=126:raise ValueError('需要 126 项独立记录')
    c=[];isolation=[];over=0;issues=[]
    for line,r in enumerate(rows,2):
        key=r[2]
        ref=rem.pop(key,None)
        if not ref:raise ValueError(f'第 {line} 行编号重复或错误')
        if any(ref[k]!=v for k,v in zip(headers[:-1],r[:-1])):raise ValueError(f'{key} 端点、量程或条件与原表不符')
        v=r[-1]
        if r[1]=='I'and v=='OL':
            over+=1
            continue
        if not re.fullmatch(r'[0-9]{1,15}(?:\.[0-9]{1,9})?',v):
            issues.append(f'{key} 缺少有效读数')
            continue
        x=Decimal(v)
        if r[1]=='C':
            c.append((x,key))
            if x>1:issues.append(f'{key} 导通电阻超过 1 Ω')
        else:
            isolation.append((x,key))
            if x<1000000:issues.append(f'{key} 芯间不足 1 MΩ')
    if issues:raise ValueError(f'{len(issues)} 项不合格或缺测，'+ '、'.join(issues[:6]))
    if len(c)!=58 or len(isolation)+over!=68 or rem:raise ValueError('核线项数不符')
    return dict(result='within_recorded_limits',harnesses=20,continuity=len(c),pairs=68,over_range=over,
                max_ohm=str(max(c)[0]),max_at=max(c)[1],
                min_cross_ohm=str(min(isolation)[0])if isolation else None,
                min_at=min(isolation)[1]if isolation else None,
                sha256=hashlib.sha256(raw).hexdigest(),
                scope='仅检查人工填入的脱板低压表读数。OL 须先核验量程及表笔，J7.3 须目检空孔。未证明实物、电气安全或耐压。')
def arguments(p):
    f=p.add_mutually_exclusive_group(required=True)
    f.add_argument('--log',type=Path,help='离线读取 J7 原始二进制帧')
    f.add_argument('--example',action='store_true',help='复核随附的 Cortex-M4 仿真记录')
    f.add_argument('--key',type=keynum,help='查按键到输入的完整路径，例如 S10')
    f.add_argument('--wire',help='按线束、线芯、板口或引脚查线，例如 K09B 或 IO12.J9')
    f.add_argument('--meter',type=Path,help='核对两端全脱开的低压表人工记录，填 Meter-blank.csv 的副本')
    f.add_argument('--rx',metavar='PORT',help='只读 J7，配合 --save 新文件，必须先断开所有执行器及两路 CAN')
    p.add_argument('--save',type=Path,help='保存新采样，不覆盖已有文件')
    p.add_argument('--json',action='store_true',help='结构化输出')
def command(commands):
    arguments(commands.add_parser('io12',help='IO12 试验板，查键、离线验帧或只收 J7'))
def execute(a):
    try:
        if bool(a.rx)!=bool(a.save):raise ValueError('--rx 需要非空端口并且必须与 --save 同用')
        if a.wire is not None:
            w=wire(a.wire)
            if a.json:print(json.dumps(w,ensure_ascii=False,indent=2))
            else:
                for s in w['lengths']:
                    print('{Harness}  {Function}  {AWG} AWG  模型 {Model_exit_to_exit_mm} mm  试剪 {Trial_blank_mm} mm'.format(**s))
                for s in w['plugs']:
                    print('{Board_ref}  {Housing}  {Terminal}  {Loaded}/{Cavities} 孔'.format(**s))
                for s in w['cores']:print('{ID}  {Colour}  {A} ({A_net}) ↔ {B} ({B_net})'.format(**s))
                print(*w['tips'],sep='\n')
            return 0
        if a.meter is not None:
            x=meter(a.meter)
            if a.json:print(json.dumps(x,ensure_ascii=False,indent=2))
            else:
                print('20 套记录符合表内条件。58 芯最大 {max_ohm} Ω ({max_at})，68 对芯间含 {over_range} 项 OL。'.format(**x))
                if x['min_at']:print('芯间最小读数 {min_cross_ohm} Ω ({min_at})'.format(**x))
                print(x['scope'])
            return 0
        if a.key:
            item=route(a.key)
            if a.json:print(json.dumps(item,ensure_ascii=False))
            else:
                print(item['key'],item['function'],f"FIO={item['fio']:02X}  DI={item['di']:02X}")
                print(' → '.join(item['path']))
            return 0
        if a.rx is not None:
            if not a.rx:raise ValueError('指定接收端口')
            result=listen(a.rx,a.save)
            if result!=check_file(a.save):raise ValueError('记录回读不一致')
            path=a.save
        else:
            path=EXAMPLE if a.example else a.log
            result=check_file(path)
        result['source']=str(path)
        result['simulation_example']=EXAMPLE.is_file() and result['sha256']==hashlib.sha256(EXAMPLE.read_bytes()).hexdigest()
        if a.json:print(json.dumps(result,ensure_ascii=False,indent=2))
        else:
            print('随附仿真' if result['simulation_example']else '待测记录',path)
            print('12 键顺序符合，{} 帧，最短状态 {} 帧。'.format(result['frames'],result['min_dwell_frames']))
            print(result['scope'])
        return 0
    except (ValueError,TimeoutError,OSError,ImportError)as exc:
        err={'result':'invalid','code':getattr(exc,'code','INPUT'),'frame':getattr(exc,'frame',None),'error':str(exc)}
        print(json.dumps(err,ensure_ascii=False) if a.json else str(exc),file=sys.stderr)
        return 2
if __name__=='__main__':
    parser=argparse.ArgumentParser(description='A350 IO12 / J7 接收与离线核验')
    arguments(parser)
    raise SystemExit(execute(parser.parse_args()))
