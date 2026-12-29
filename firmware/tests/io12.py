"""Replay one actual read-only image under the existing Cortex-M4 model and fault the recorded data."""
import hashlib,io,json,struct,sys
from collections import Counter
from pathlib import Path
from a350.io12 import EXAMPLE,DWELL,Invalid,analyze,route,record,check_file
from a350.transport import report,seal
from .cortex import run
BASE=Path(__file__).resolve().parents[2]
DOC=BASE/'hardware'/'IO12'/'Documents'
IMAGE=BASE/'firmware'/'bin'/'A350-ReadOnly.bin'
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def sequence():
    states=[(0,0)]*15
    for i in range(12):
        # S1..8 at serial H..A; S9..12 at IN1..4.
        key=(1<<i,0)if i<8 else (0,1<<(i-8))
        states.extend([key]*15)
        states.extend([(0,0)]*15)
    return states
def capture():
    hashes=json.loads(IMAGE.with_suffix('.json').read_text(encoding='utf8'))['sha256']
    for f in (IMAGE,IMAGE.with_suffix('.elf')):assert digest(f)==hashes[f.name]
    summary,raw=run(IMAGE,0,'io12',io12=sequence())
    assert len(raw)==375*72 and summary['do_values']==[0] and summary['frame_tx']==[0,0]
    return summary,raw
def mockstream(data,fragment):
    f=io.BytesIO(data);out=io.BytesIO();notes=[]
    parsed=record(lambda n:f.read(min(fragment,n)),out,notes.append,clock=lambda:0)
    assert parsed==analyze(out.getvalue())
    assert [f'按下 S{j}'for j in range(1,13)]==[t for t in notes if t.startswith('按下')]
    return out.getvalue()
def test(raw):
    result=analyze(raw)
    assert result['min_dwell_frames']==15 and result['frames']==375
    assert all(k['frames']==15 for k in result['keys'])
    assert len({(k['fio'],k['di'])for k in result['keys']})==12
    pkts=[raw[k:k+72]for k in range(0,len(raw),72)]
    def new(t,pairs):
        f=bytearray(pkts[t][:70])
        for index,value in pairs.items():f[index]=value
        return seal(f)
    def change(t,data):return b''.join(pkts[:t]+[data]+pkts[t+1:])
    count=Counter()
    def bad(data,code):
        try:analyze(data)
        except Invalid as e:
            assert e.code==code,(e,code)
            count[code]+=1
        else:raise AssertionError(code)
    # Recompute CRC for every semantic fault, including all wrong one-hot channels.
    for key in range(12):
        t=15+key*30
        for other in range(12):
            if other==key:continue
            v=1<<other
            bad(change(t,new(t,{22:v&255,23:v>>8})),'ORDER')
            v|=1<<key
            bad(change(t,new(t,{22:v&255,23:v>>8})),'MULTI')
        for i in (1,5):
            bad(change(t+i,new(t+i,{22:0,23:0})),'SHORT')
        v=1<<key
        bad(change(t+16,new(t+16,{22:v&255,23:v>>8})),'SHORT')
    for index,code in {3:'MODE',4:'STATE',8:'STATE',10:'STATE',11:'STATE',12:'STATE',
                       20:'STATE',21:'STATE',24:'OUTPUT',26:'BUS',27:'STATE',28:'STATE',30:'STATE',
                       32:'BUS',44:'STATE',56:'STATE',68:'STATE',69:'BUS'}.items():
        bad(change(10,new(10,{index:1})),code)
    for value,code in [(1,'POWER'),(2,'ECHO'),(7,'FLAGS'),(11,'MODE'),(19,'STOP'),(131,'FLAGS')]:
        bad(change(20,new(20,{25:value})),code)
    for i in range(72):
        a=bytearray(pkts[2]);a[i]^=1
        bad(change(2,bytes(a)),'FRAME')
    bad(change(0,new(0,{23:16})),'DI')
    bad(change(0,new(0,{22:1})),'INITIAL')
    bad(change(8,new(8,{16:2})),'TICK')
    bad(b'','INCOMPLETE');bad(raw[:-1],'FRAME');bad(raw[:240*72],'INCOMPLETE')
    bad(raw[:88*72]+raw[89*72:],'GAP');bad(raw[:115*72]+raw[114*72:],'GAP')
    bad(change(374,new(374,{23:1})),'EXTRA')
    # Fully crossed pairs applied for the entire records. Report the very first wrong key.
    for i in range(12):
        for j in range(i+1,12):
            p=pkts.copy()
            for old,v in ((i,1<<j),(j,1<<i)):
                for n in range(15+30*old,30+30*old):p[n]=new(n,{22:v&255,23:v>>8})
            bad(b''.join(p),'ORDER')
    for start in (0xffffffd0,0x80000000):
        full=b''.join(new(i,dict(enumerate(struct.pack('<I',(start+i*4)&0xffffffff),16))) for i in range(375))
        assert analyze(full)['frames']==375
    compact=raw[:(360+DWELL)*72]
    for shift in range(72):
        logged=mockstream(raw[shift:],1+shift)
        assert logged==compact[(72 if shift else 0):]
    failed=False
    try:record(lambda n:b'',io.BytesIO(),lambda s:None,clock=iter([0,0,1,3]).__next__)
    except TimeoutError:failed=True
    assert failed
    return dict(frames=result['frames'],elapsed_between_samples_ms=result['span_ms'],step_count=len(result['keys']),
        ticks_per_packet=4,steady_packets=15,all_wrong_pairs=66,semantic_or_frame_rejections=sum(count.values()),
        causes=dict(sorted(count.items())),alignment_offsets=72,tick_wraps_checked=1,timeout_checked=True,
        firmware_sha256=digest(IMAGE),sample_sha256=result['sha256'])
def main(write=False):
    summary,raw=capture()
    res=dict(scope='Cortex-M4 binary with mock MMIO and GPIO states. No physical wiring or actuator test.',
             virtual=summary,decoder=test(raw))
    out=DOC/'Virtual.json'
    if write:
        EXAMPLE.write_bytes(raw)
        out.write_text(json.dumps(res,indent=2)+'\n',encoding='utf8',newline='\n')
    assert raw==EXAMPLE.read_bytes() and res==json.loads(out.read_text(encoding='utf8'))
    assert check_file(EXAMPLE)['frames']==375
    print(json.dumps(res))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run with assertions enabled')
    if sys.argv[1:]not in ([],['--write']):raise SystemExit('Only --write is supported')
    main(len(sys.argv)==2)
