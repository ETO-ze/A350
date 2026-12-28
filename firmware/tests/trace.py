"""Exercise the actual passive G474 image on both emulated CAN inputs."""
from pathlib import Path
import json,struct,hashlib,tempfile
from collections import Counter
from firmware.tests.cortex import run
from firmware import build
from a350 import cantrace as t
from a350.transport import seal

def enc(v,scale):return max(0,min(65535,round(32767.5*(v/scale+1))))
class Fixture:
    count=5
    def __init__(self,case):
        self.case=case;self.next=2000;self.index=0
    def tx_ready(self,us):
        return self.case!='blocked'or not 42000<=us<89000
    def bus(self,now,inject):
        if now<self.next:return
        self.next+=10000
        i=self.index;self.index+=1
        name=self.case
        if name=='hse':return
        for a in range(1,7):
            if name=='single'and a!=2:continue
            if name=='loss'and a==6 and 4<=i<8:continue
            if name=='gap'and a==5 and i in (2,8):continue
            if name=='empty'and i>=4:continue
            bus=(a-1)//3;kind=2 if a in (1,3,4)else 24
            mode=0;flags=0;who=253;addr=a;temp=270+10*a+i
            extended=1<<30;dlc=8<<16
            # Known big-endian CAN vectors, independent of the host mapping.
            vel,torque=[(33,14),(20,60),(50,36),(33,14),(33,14),(50,5.5)][a-1]
            rot=(a-3)/3+i/5000
            rate=(a-4)/64
            load=(-1)**a*a*.42
            if name=='alarm'and i==5:
                if a==1:flags=1
                if a==2:flags=4;temp=810;load=-11.25
                if a==3:flags=56
                if a==4:mode=3
                if a==5:kind=21
                if a==6:flags=2;temp=750
            if name=='alarm'and i==6 and a==5:kind=21
            if name=='wrong'and i==5:
                if a==1:addr=4
                if a==2:who=0xfc
                if a==3:kind=18
                if a==4:dlc=7<<16
                if a==5:addr=7
                if a==6:extended=0
            if name=='wrong'and i==9:
                if a==1:extended|=1<<29
                if a==2:dlc|=1<<21
                if a==3:dlc|=1<<20
                if a==4:extended|=1<<31
                if a==5:addr=0
                if a==6:who=0xfb
            raw=struct.pack('>4H',enc(rot,12.57),enc(rate,vel),enc(load,torque),temp)
            if name=='extremes':
                raw=struct.pack('>4H',*(3*([0]if a%2 else [65535])),0 if a%2 else 65535)
            if kind==21:raw=bytes.fromhex('0120000000000020'if i==5 else'0220000000100001')
            h=(kind<<24)|(mode<<22)|(flags<<16)|(addr<<8)|who
            inject(bus,extended|h,dlc,raw)

CASES={'normal':{},'single':{},'loss':{'missing_axis':1},'empty':{'missing_axis':24},
       'gap':{'sample_gap':2},'alarm':{'feedback_fault':4,'temperature':2,'mode_unknown':1,'alarm':1,'sample_gap':1},
       'wrong':{'CAN1_format':1,'CAN2_format':2,'CAN1_other':1,'CAN1_wrong_bus':1,
                'CAN1_wrong_host':1,'CAN2_unknown_id':2,'CAN2_wrong_host':1,'sample_gap':12},
       'extremes':{'temperature':15},'echo':{'missing_echo':5},
       'hse':{'missing_can_up':5,'board_fault':5,'missing_axis':30},
       'fifo':{'board_fault':4},
       'blocked':{'uart_backlog':4,'clock_gap':1,'window_length':1,'age_limit':6}}
def execute(image,case):
    log,data=run(image,0,case,trace=Fixture(case))
    r,ws,rows=t.analyse(data,(2,)if case=='single'else tuple(range(1,7)),demo=True)
    print(case,log['fifo_acked'],r['issues'],flush=True)
    assert len(ws)==5 and len(rows)==30
    assert r['issues']==CASES[case],(r['issues'],r['events'][:4])
    assert r['status']==('hold'if CASES[case]else'synthetic')
    if case=='normal':
        assert all(q['count2']+q['count24']==4 for q in rows)
        assert all(w['seen']==63 and w['alarm_mask']==0 for w in ws)
        for i,q in enumerate(rows):
            a=i%6+1;j=i//6*4+3
            assert abs(q['pos_rad']-((a-3)/3+j/5000))<=.0002
            assert abs(q['speed_rad_s']-(a-4)/64)<.0008
            assert abs(q['torque_Nm']-(-1)**a*a*.42)<.001
            assert q['last_C']==(270+10*a+j)/10==q['max_C']
    if case=='loss':
        assert ws[1]['seen']==31 and ws[2]['seen']==63
        assert not any(k in rows[11]for k in ('raw_be','pos_rad','max_C','max_Nm'))
    if case=='alarm':
        q=rows[7]
        assert q['last_C']==29.7 and q['max_C']==81 and abs(q['min_Nm']+11.25)<.001
        assert ws[1]['alarm_mask']==16 and rows[10]['alarm_or']=='0320000000100021'
        assert rows[10]['count21']==2
    if case=='fifo':
        assert [q['fault']for q in ws]==['OK','CAN','CAN','CAN','CAN']
    if case=='wrong':
        assert sum(r['rejected_frames'].values())==12 and r['rejected_frames']['CAN1_format']==r['rejected_frames']['CAN2_format']==3
    if case=='extremes':
        for row in rows:
            a=row['axis'];sign=1 if a%2==0 else -1
            assert row['pos_rad']==12.57*sign
            assert row['speed_rad_s']==sign*[33,20,50,33,33,50][a-1]
            assert row['torque_Nm']==sign*[14,60,36,14,14,5.5][a-1]
    log.update(detected=r['issues'],source_sha256=r['source_sha256'])
    return log,data

def host_tests(b):
    saved={}
    def bad(name,data,expected=None):
        r=t.analyse(data)[0]
        assert r['status']=='hold' and r['enable_motion']is r['enable_power']is False
        if expected:assert expected in r['issues'],(name,r['issues'])
        saved[name]=r['issues']
    def changed(idx,x):
        q=bytearray(b[:250]);q[idx:idx+len(x)]=x
        return seal(bytes(q))+b[252:]
    bad('middle gap',b[:252]+b[504:],'clock_gap')
    bad('duplicate window',b[:252]+b,'clock_gap')
    bad('foreign header',b'\x00'+b,'unframed')
    bad('short final',b[:-1],'incomplete')
    bad('bad checksum',b[:200]+bytes([b[200]^4])+b[201:],'header_or_crc')
    bad('no data',b'','short_capture')
    bad('truncated header',b[:3],'unframed')
    bad('status masquerading as trace',b'\xa6\x35\x01'+bytes(69),'unframed')
    for name,index,value,flag in [
        ('invalid tick',4,1,'header_fields'),('missing mask',32,62,'mask'),
        ('bad axis reserved',41,1,'mask'),('unknown last',39,1,'last_type'),
        ('contradictory source',39,24,'last_type'),('impossible modes',38,0,'state_bits'),
        ('spoof fault',40,32,'state_bits'),('impossible temperature',55,0,'extrema'),
        ('alarm mask',33,4,'mask'),('stale alarm',60,1,'alarm_bytes'),('trailing compression',68,0,'time_range'),
        ('boot stop',14,15,'stop_key'),('clock outage',14,3,'missing_can_up'),('rail warning',14,9,'missing_power'),
        ('delayed port',30,3,'uart_backlog'),('reset controller',15,1,'board_fault'),
        ('count clipped',34,255,'count_limit')]:
        bad(name,changed(index,bytes([value])),flag)
    bad('empty slot with angle',changed(32,b'\x3e'+bytes([0,0])),'stale_measurement')
    bad('gap with no spread',changed(34+34,b'\x00\x00'),'time_range')
    # 32-bit tick and microsecond counters wrap at different points.
    chunks=[]
    for i in range(5):
        q=bytearray(b[252*i:252*i+250])
        struct.pack_into('<II',q,4,(2**32-8+4*i)%2**32,(2**32-55000+40000*i)%2**32)
        chunks.append(seal(bytes(q)))
    assert not t.analyse(b''.join(chunks))[0]['issues']
    for invalid in ((),(1,1),(0,2),(7,)):
        try:t.analyse(b,invalid)
        except ValueError:pass
        else:raise AssertionError(invalid)
    class Port:
        def __init__(self,**kw):
            assert kw['port']is None and kw['baudrate']==115200
            self.buf=prefix+b
        @property
        def in_waiting(self):return min(len(self.buf),chunk)
        def __enter__(self):
            assert self.port=='VIRTUAL'and not self.dtr and not self.rts
            return self
        def __exit__(self,*args):pass
        def read(self,n):
            assert self.buf
            d,self.buf=self.buf[:n],self.buf[n:]
            return d
        def write(self,*a):raise AssertionError('UART transmission attempted')
    reads=0
    for chunk in [1,7,97,252,512,4096]:
        for i in [0,1,2,3,4,19,196,240,251]:
            prefix=b[252-i:252]
            assert t.capture('VIRTUAL',5,factory=Port)==(b,prefix)
            reads+=1
    with tempfile.TemporaryDirectory()as d:
        folder=Path(d);res=t.analyse(b,demo=True)
        t.export(folder,res)
        with (folder/'Axes.csv').open(encoding='utf-8-sig')as f:rows=list(t.csv.DictReader(f))
        assert len(rows)==30 and rows[0]['model']=='RS00' and rows[5]['model']=='RS05'
        assert json.loads((folder/'Summary.json').read_bytes())==res[0]
        try:t.export(folder,res)
        except FileExistsError:pass
        else:raise AssertionError('overwrote records')
    return dict(held=saved,fragmented_uart_inputs=reads,counter_wrap=True,no_uart_write=True,unique_directory=True)
def main():
    image,_=build.target(trace=True)
    for kwargs in (dict(testing=True),dict(site=build.virtual()),dict(site={})):
        try:build.target(trace=True,**kwargs)
        except ValueError:pass
        else:raise AssertionError('mixed profile')
    d={'scope':'Synthetic Cortex-M4 and MMIO inputs. No physical data or timing qualification.',
       'image_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),'runs':[]}
    keep={}
    for case in CASES:
        log,b=execute(image,case)
        d['runs'].append(log)
        if case in ('normal','loss','alarm','wrong'):keep[case]=b
    d['host']=host_tests(keep['normal'])
    t.FIX.mkdir(exist_ok=True,parents=True)
    for case,b in keep.items():(t.FIX/(case+'.bin')).write_bytes(b)
    (t.FIX/'Verification.json').write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(len(CASES),'image runs,',len(d['host']['held']),'corrupted records rejected,',d['host']['fragmented_uart_inputs'],'partial reads')
if __name__=='__main__':main()
