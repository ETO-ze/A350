"""Run the exact S2 binary against synthetic peripherals, using Unicorn 2 and pyelftools.
Checks software state and GPIO writes only. This does not model timing, voltages, or motion.
"""
from pathlib import Path
from decode import decode
from struct import pack, unpack
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_MCLASS, UC_MODE_THUMB, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UC_PROT_READ, UC_PROT_EXEC
from unicorn.arm_const import UC_CPU_ARM_CORTEX_M4, UC_ARM_REG_SP
from elftools.elf.elffile import ELFFile
import sys

base = Path(__file__).resolve().parent
blob = (base/'RBG4-S2-monitor.bin').read_bytes()
sp,pc,fault = unpack('<3I',blob[:12])
assert sp == 0x20004000 and pc&1 and fault&1
assert set(unpack('<126I',blob[8:512])) == {fault}
with (base/'RBG4-S2-monitor.elf').open('rb') as f:
    elf=ELFFile(f)
    assert elf.header.e_entry==pc and elf.get_machine_arch()=='ARM'
    for seg in elf.iter_segments():
        if seg.header.p_type=='PT_LOAD' and seg.header.p_filesz>0:
            start=seg.header.p_paddr-0x08000000
            assert start>=0 and blob[start:start+seg.header.p_filesz]==seg.data()

C1,C2,CAN_RAM=0x40006400,0x40006800,0x4000a400
ADC,USART2,USART3,RCC=0x50000000,0x40004400,0x40004800,0x40021000
A,B,C,D,E,F=[0x48000000+0x400*i for i in range(6)]
TIM5,TIM3,TIM1,TIM4=0x40000c00,0x40000400,0x40012c00,0x40000800
# Independent GPIO list from the S2 schematic. Includes PD10 (485 DE).
LOW={A:[3],B:[0,1,2,3,4,5,6,10,14,15],C:[8],D:[3,10],E:[3,4,13,14],F:[2,9,10]}
SILENT={D:[1,8],B:[13],A:[11,12],C:[10,11,12]}
assert sum(map(len,LOW.values()))==21

class LocalBus:
    """Record I2C pin edges and respond to ADS1115 register requests and IMU ID reads."""
    def __init__(self,case):
        self.case=case
        self.scl=self.sda=self.slave=1
        self.lines=0
        self.active=False
        self.sent=[]
        self.config=None
        self.reg={}
        self.conversions=[0x1388,0x4e20,0x0c80,0x3e80]
        self.transactions=[]
    def set(self,scl,sda):
        if self.scl and scl and sda!=self.sda:
            if not sda:
                self.sent=[]
                self.cur=0
                self.bit=0
                self.reading=False
                self.active=True
                self.slave=1
            else:
                self.active=False
                self.slave=1
            self.sda=sda
            return
        if not self.scl and scl and self.active:
            self.lines+=1
            self.slave=1
            if self.bit<8:
                if not self.reading:
                    self.cur=self.cur*2+sda
                elif self.octets:
                    self.slave=(self.octets[0]>>(7-self.bit))&1
                self.bit+=1
            else:
                if self.reading:
                    assert self.octets
                    self.octets.pop(0)
                    assert sda==int(not self.octets), 'incorrect master ACK'
                else:
                    self.slave=int(self.case=='nack')
                    self.sent.append(self.cur)
                    if not self.slave:
                        self.byte()
                self.bit=self.cur=0
        self.scl,self.sda=scl,sda
    def byte(self):
        a=self.sent[0]
        assert a in (0x90,0x91,0xd4,0xd5)
        if a&1:
            self.reading=True
            ptr=self.reg[a>>1]
            if a==0xd5:
                assert ptr==0x0f
                self.octets=[0x6a]
            else:
                assert self.config in (0xc383,0xd383,0xe383,0xf383)
                if ptr==1:
                    data=self.config if self.case!='adc_busy' else self.config&0x7fff
                else:
                    assert ptr==0 and self.case!='adc_busy'
                    data=self.conversions[(self.config>>12)&3]
                self.octets=[data>>8,data&255]
        elif len(self.sent)==2:
            self.reg[a>>1]=self.sent[1]
        elif len(self.sent)==4:
            assert self.sent[0:2]==[0x90,1]
            self.config=self.sent[2]*256+self.sent[3]
            self.transactions.append(self.config)
        elif len(self.sent)>4:
            raise AssertionError('unexpected register write')

def test(case):
    m=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    m.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
    m.mem_map(0x08000000,131072,UC_PROT_READ|UC_PROT_EXEC)
    m.mem_write(0x08000000,blob)
    m.mem_map(0x20000000,16384)
    m.mem_write(0x20000000,b'\xcd'*16384)
    regions=[(0x40000000,0x30000),(A,0x10000),(ADC,0x1000),(0xe000e000,0x1000)]
    for addr,size in regions:
        m.mem_map(addr,size)
    def wr(a,v):m.mem_write(a,pack('<I',v))
    def rd(a):return unpack('<I',m.mem_read(a,4))[0]
    for a in LOW:wr(a,0xffffffff)
    m.reg_write(UC_ARM_REG_SP,sp)
    src={USART2+0x1c:128,USART3+0x1c:0x28 if case=='rxerr' else 0x20,USART3+0x24:0x5a,
         0xe000e010:0x10005,RCC:0x300 if case=='hse_off'else 0x20300,
         TIM5+0x24:0x12345678,TIM3+0x24:0x5bac,TIM1+0x24:0x0bad,TIM4+0x24:0xf129}
    pins={A:0x14,B:0x880,C:0xa210,D:0x800,E:0x1483,F:0}
    for i,a in enumerate((C1,C2)):
        wr(a+0x18,0x19 if case=='can_clock' and i==0 else 1)
        if case!='no_frame':
            wr(a+0x90,1+((i+1)<<8)+(1<<25 if case=='can_loss' else 0))
            wr(CAN_RAM+848*i+176+72*(i+1),0x61123456 if i else 0x456<<18)
    wr(ADC+8,1<<29)
    op={key:0 for key in LOW}
    out=bytearray()
    bus=LocalBus(case)
    flash=[]
    serial=[]
    ch=None
    adc_ready=False
    systick=0
    current=0
    def onwrite(m,t,a,w,v,data):
        nonlocal adc_ready,ch,flash,current
        if a==USART2+0x28:
            out.append(v)
            if out.count(b'\n')==(6 if case=='normal' else 3):m.emu_stop()
        if a==USART3+0x28 or any(x<=a<x+0x50 for x in [0x40000000,0x40013400,0x40014000,0x40015000]) or CAN_RAM<=a<0x4000b000:
            raise AssertionError('unexpected peripheral write '+hex(a))
        if a==USART3:assert not v&8
        for i,b in enumerate((C1,C2)):
            if b<=a<b+0x100:assert a-b in [0x18,0x1c,0x80,0x94]
            if a==b+0x94:
                assert case!='no_frame' and v==i+1
                wr(b+0x90,0)
            if a==b+0x18 and not v&1:assert v&32
        if a>=A and a<A+0x1800:
            assert (a-A)%0x400 in (0,4,0x18,0x20,0x24),('unexpected GPIO write',hex(a))
            assert rd(RCC+0x4c)&0x3f==0x3f
        if a-0x18 in LOW:
            b=a-0x18
            prior=op[b]
            op[b]=(op[b]|(v&0xffff))&~(v>>16)
            for j in LOW[b]:assert not op[b]&(1<<j), ('command went high',hex(b),j)
            if b==D:
                assert op[b]&0xc000==0xc000,'permission went low'
                if prior&128 and not op[b]&128:flash=[]
                if not prior&128 and op[b]&128 and flash:
                    assert len(flash)==32 and flash[:8]==[1,0,0,1,1,1,1,1] and not any(flash[8:]),flash
                    serial.append(len(flash))
            if b==E and not op[D]&128 and not prior&4 and op[E]&4:
                flash.append((op[E]>>6)&1)
                current=(0xef4017>>(32-len(flash)))&1
            if b==C and v&0xc000c0:
                bus.set((op[C]>>6)&1,(op[C]>>7)&1)
        if a in LOW:
            for j in LOW[a]:assert v>>(2*j)&3 in [1,3]
            for j in SILENT.get(a,[]):assert v>>(2*j)&3==3
            if a==D and v>>28!=15:assert op[D]&0xc000==0xc000
            if a==C:
                for j in [6,7]:
                    if v>>(2*j)&3==1:assert rd(C+4)&(1<<j)
        if a==ADC+8 and v&1:adc_ready=True
        if a==ADC+8 and v&4:
            ch=rd(ADC+0x30)>>6
            assert ch in [6,7,8,9]
        if a==USART3+0x20:src[USART3+0x1c]=0

    def onread(m,t,a,w,v,data):
        nonlocal ch,systick
        if a in src:
            z=src[a]
            if a==0xe000e010:
                systick+=1
                if systick%4:z=5
            if a==USART3+0x24:src[USART3+0x1c]=0
            wr(a,z)
        if a-0x10 in LOW:
            b=a-0x10
            z=pins[b]|op[b]
            if b==E:z|=current<<5
            if b==C:
                z&=~0xc0
                if case!='scl_stuck':z|=bus.scl<<6
                z|=(bus.sda&bus.slave)<<7
            wr(a,z)
        if a==ADC+8:
            q=rd(a)
            if case!='cal_timeout':q&=~(1<<31)
            if case!='convert_timeout':q&=~4
            wr(a,q)
        if a==ADC:wr(a,int(adc_ready and case!='adc_off')|(4 if ch is not None and case!='convert_timeout' else 0))
        if a==ADC+0x40:wr(a,[2704,2068,3180,612][ch-6]);ch=None
    for x,n in regions:
        m.hook_add(UC_HOOK_MEM_WRITE,onwrite,begin=x,end=x+n-1)
        m.hook_add(UC_HOOK_MEM_READ,onread,begin=x,end=x+n-1)
    m.emu_start(fault if case=='fault' else pc,0,timeout=20000000,count=2000 if case=='fault' else 12000000)
    assert op[D]&0xc000==0xc000 and rd(D)>>28==5
    for b,nums in LOW.items():
        for j in nums:assert rd(b)>>(2*j)&3==1
    if case=='fault':
        assert not out
        return 'held inactive'
    assert rd(RCC+0x58)&0x1006000e==0x1006000e and rd(RCC+0x60)&(1<<11)
    for port,bit,af in [(A,0,2),(A,1,2),(A,6,2),(A,7,2),(E,9,2),(E,11,2),(D,12,2),(D,13,2),(D,5,7),(D,9,7)]+([] if case=='hse_off' else [(D,0,9),(B,12,9)]):
        assert rd(port)>>(2*bit)&3==2
        assert rd(port+0x20+4*(bit//8))>>(4*(bit%8))&15==af
    if case!='cal_timeout':assert rd(ADC+0x14)==0xfff<<18
    assert rd(USART2)==9 and rd(USART3)==5 and rd(USART2+12)==rd(USART3+12)==139
    assert rd(0xE000E014)==3999999 and rd(0x40007008)&(1<<14)
    for t in [TIM5,TIM3,TIM1,TIM4]:
        assert rd(t+8)==3 and rd(t+0x2c)==(0xffffffff if t==TIM5 else 0xffff)
    lines=out.decode('ascii').splitlines()
    assert len(lines)==(6 if case=='normal' else 3) and 'KEEP J13 OFF' in lines[1],lines
    assert len(serial)==len(lines)-2
    line=lines[-1]
    assert all('ARM_N=11 HSE=' in s for s in lines[2:])
    samples=[decode(x) for x in lines[2:]]
    report=samples[-1]
    assert report['axes']['X']['min_closed'] and report['axes']['Y']['max_closed']
    assert report['can1']['listening']==(case not in ['can_clock','hse_off'])
    assert report['can2']['listening']==(case!='hse_off')
    if case=='normal':
        assert samples[0]['nominal_analog']['iin1_ma'] is None
        assert [report['nominal_analog'][k]for k in ['vin0_v','vin1_v','iin0_ma','iin1_ma']]==[2.5,10.,4.,20.]
        assert report['axes']['A']['count']==0xf129
        assert decode(line.replace('1388','FFFF'))['nominal_analog']['vin0_v']==-.0005
        for bad in [line[:-1],line.replace('2704','4096'),line.replace('ARM_N','TEST'),line.replace('1388','nann')]:
            try:decode(bad)
            except ValueError:continue
            raise AssertionError('accepted invalid input')
        print(line)
        assert bus.transactions==[0xc383,0xd383,0xe383,0xf383,0xc383]
        assert 'ADS=1388,4E20,0C80,3E80' in line
    for i,b in enumerate((C1,C2)):
        paused=case=='hse_off' or (case=='can_clock' and i==0)
        if not paused:
            assert rd(b+0x18)&0x21==0x20 and rd(b+0x1c)==0x2000c01
        expected='OFF' if paused else '00000000/-/0' if case=='no_frame' else '00000001/'+('E01123456R' if i else 'S456D')+'/'+str(int(case=='can_loss'))
        assert f'C{i+1}='+expected in line,line
    assert 'ARM_N=11 HSE='+str(int(case!='hse_off')) in line
    assert 'ENC=12345678,5BAC,0BAD,F129' in line
    layout=[(A,4),(A,5),(C,5),(E,7),(E,10),(E,12),(E,15),(B,11)]
    expected_lim=''.join(str((pins[p]>>bit)&1) for p,bit in layout)
    assert 'LIM='+expected_lim in line and 'IDX=1101 DI_N=1010 FLT_N=11 KEY_N=1 VBUS_N=1' in line,line
    assert 'ADC='+('ERR,ERR,ERR,ERR' if case in ('adc_off','cal_timeout','convert_timeout') else '2704,2068,3180,0612') in line
    assert 'IMU='+('ERR' if case in ('nack','scl_stuck') else '6A')+' NOR=EF4017' in line
    if case in ('adc_busy','nack','scl_stuck'):assert 'ADS=ERR,ERR,ERR,ERR' in line
    assert 'R485='+('00000000/00/00000001' if case=='rxerr' else '00000001/5A/00000000') in line
    return 'ok'

if __name__=='__main__':
    cases=('normal','no_frame','can_loss','can_clock','hse_off','rxerr','cal_timeout','adc_off','convert_timeout','nack','adc_busy','scl_stuck','fault')
    for mode in (sys.argv[1:] or cases):print(mode,test(mode),flush=True)
