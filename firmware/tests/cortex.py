"""Read the actual ELF / binary at reset under a Cortex-M4 instruction emulator.

MMIO is a software test fixture. It models logical GPIO, shift register,
two CAN message RAMs, status frames and a virtual microsecond counter,
not clock-cycle timing, CPU margin, hardware watchdog or real bus physics.
"""
from pathlib import Path
import hashlib,json,struct
from elftools.elf.elffile import ELFFile
from unicorn import (Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_MODE_MCLASS,UC_HOOK_MEM_WRITE,
    UC_HOOK_MEM_READ,UC_PROT_READ,UC_PROT_EXEC)
from unicorn.arm_const import UC_CPU_ARM_CORTEX_M4,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC
from firmware.tests.plant import Motor,Frame
from firmware import build
from a350.transport import Mode,Op,request,report
from a350.spec import ROOT
FLASH=0x08000000;RAM=0x20000000
UART=0x40004400;RCC=0x40021000;TIM=0x40000000;DWD=0x40003000
CAN=[0x40006400,0x40006800];RAMCAN=0x4000a400
GP=[0x48000000+i*1024 for i in range(6)]
A,B,C,D,E,F=GP

def run(image,tag,case,*,trace=None,io12=None,wire=None):
    active=bool(tag)
    logger=trace is not None
    assert not(active and logger)
    if wire is not None:
        assert active and case=='stop' and io12 is None and image.stem=='nondeploy'
    if io12 is not None:
        # Passive jig, one set of dry contact states per 40 ms status period.
        assert not active and not logger and case=='io12' and 3<=len(io12)<=512
        assert all(0<=i<=255 and 0<=j<=15 for i,j in io12)
    blob=image.read_bytes()
    sp,reset,trap=struct.unpack_from("<3I",blob)
    assert sp==RAM+65536 and reset&1 and trap&1
    with image.with_suffix(".elf").open("rb")as file:
        e=ELFFile(file)
        sym={s.name:s["st_value"]for s in e.get_section_by_name(".symtab").iter_symbols()}
        for seg in e.iter_segments():
            if seg.header.p_type=="PT_LOAD"and seg.header.p_filesz:
                s=seg.header.p_paddr-FLASH
                assert s>=0 and blob[s:s+seg.header.p_filesz]==seg.data()
    if logger:
        assert not {'motors','command','request_frame','plan_advance','transmit','feedback','site','tick'}&set(sym)
        assert {'trace_rx','trace_report','trace_late','trace_bad_frame'}<=set(sym)
    irq=struct.unpack_from("<I",blob,4*54)[0]
    assert irq==sym["USART2_IRQHandler"]and reset==sym["Reset_Handler"]
    m=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    m.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
    m.mem_map(FLASH,512*1024,UC_PROT_READ|UC_PROT_EXEC);m.mem_write(FLASH,blob)
    for base,size in [(RAM,0x18000),(TIM,0x30000),(A,0x2000),(0xe000e000,0x1000)]:
        m.mem_map(base,size)
    m.mem_write(RAM,b"\xcd"*0x10000)
    m.reg_write(UC_ARM_REG_SP,sp)
    def wr(a,v):m.mem_write(a,struct.pack("<I",v&0xffffffff))
    def rd(a):return int.from_bytes(m.mem_read(a,4),"little")
    def byte(a):return m.mem_read(a,1)[0]
    if active:wr(0xe000ed00,0x410fc241);wr(0x20010f40,0x217471a3)
    wr(RCC,0x300 if case=="hse"else 0x20300)
    wr(UART+28,0x80)
    for port in GP:wr(port,0xffffffff)
    inmap={A:0,B:128,C:0,D:0,E:3,F:0}
    for p in GP:wr(p+16,inmap[p])
    now=0;countdog=0;gpio={p:0 for p in GP};tx=bytearray();reports=[]
    fc={base:0 for base in CAN};allmsgs={base:0 for base in CAN}
    responded={base:0 for base in CAN}
    table={base:[] for base in CAN}
    actual=1 if active else 0b11010010
    shift=0;echoes=[];phase=0;ng=0;stops=0;can_frames=0
    lead=0;seq=0;cookie=350001;outputs=set();last=0;ack_count=0
    nodes=[Motor(a)for a in range(6)]
    observed=bytearray()
    def stimulus():
        nonlocal actual
        actual,returns=io12[len(reports)]
        # Active-low EL357N outputs are independent inputs at PC13,PC14,PC15 and PD4.
        for k,(port,pin)in enumerate(((C,13),(C,14),(C,15),(D,4))):
            mask=1<<pin
            inmap[port]=(inmap[port]&~mask)|(0 if returns>>k&1 else mask)
            wr(port+16,inmap[port]|gpio[port])
    if io12 is not None:stimulus()
    def feed(b):
        # Interrupt reception itself is checked separately below. Each binary
        # request is deposited into the real ring at a packet boundary.
        addr=sym["head"];head=byte(addr)
        for v in b:
            m.mem_write(sym["ring"]+head,bytes([v]))
            head=(head+1)&255;assert head!=byte(sym["tail"])
        m.mem_write(addr,bytes([head]))
    def packet(r):
        nonlocal seq,lead,last
        assert r.tag==tag and r.tick>last,(r,last)
        last=r.tick
        reports.append(r)
        if io12 is not None:
            assert (r.fio,r.di)==io12[len(reports)-1]
            assert r.mode==Mode.BENCH and r.flags==3 and not r.outputs and not r.error
            observed.extend(tx)
            if len(reports)==len(io12):m.emu_stop()
            else:stimulus()
            return
        if not active:
            if len(reports)==1:
                feed(request(Op.PHOTO,350,0,3))
            if len(reports)==3:m.emu_stop()
        elif r.mode==Mode.TRIPPED:
            if len(reports)>2 and reports[-3].mode==Mode.TRIPPED:m.emu_stop()
        elif r.mode==Mode.IDLE:
            if r.ready:feed(request(Op.PHOTO,cookie,0,tag));seq=1
        elif r.mode in (Mode.PHOTO,Mode.CONFIGURE,Mode.EXECUTE):
            if r.mode==Mode.PHOTO and r.ready:op=Op.RUN
            elif r.mode==Mode.EXECUTE and r.stage>=1:
                if case=="unplug"and not lead:lead=1
                op=Op.STOP if case=="stop"else Op.PING
            else:op=Op.PING
            if not lead:feed(request(op,cookie,seq,tag,2 if op==Op.RUN else 0))
            seq+=1
        if len(reports)>95:raise RuntimeError(reports[-1])
    def inject(i,h0,h1,data):
        assert logger and len(data)==8 and i in (0,1)
        b=CAN[i]
        k=responded[b]%3;responded[b]+=1
        assert len(table[b])<3
        table[b].append(k)
        ptr_rx=RAMCAN+848*i+176+k*72
        m.mem_write(ptr_rx,struct.pack("<II",h0,h1)+data)
    def read(mu,t,a,w,v,ud):
        nonlocal now
        if a==TIM+0x24:
            now+=100
            wr(a,now)
            if logger:
                trace.bus(now,inject)
                wr(UART+28,128 if trace.tx_ready(now)else 0)
        elif a==C+16:
            x=rd(a)&~(1<<11)
            wr(a,x|((0 if case=="echo"else shift&1)<<11))
        for b in CAN:
            if a==b+24 and not rd(a)&1:wr(a,rd(a)&~2)  # INIT exit clears CCE
            if a==b+0x50:wr(a,(1<<2)if logger and case=="fifo"and b==CAN[1]and 43000<=now<45000 else 0)
            if a==b+0xc4:wr(a,(fc[b]<<16)|3)
            if a==b+0x90:wr(a,(table[b][0]<<8)|len(table[b])if table[b]else 0)
    def write(mu,t,a,w,v,ud):
        nonlocal shift,phase,countdog,ng,stops,can_frames,ack_count
        if a>=A and a<F+1024:
            base=GP[(a-A)//1024]
            if a-base==24:
                before=gpio[base]
                gpio[base]=(before|v&65535)&~(v>>16)
                wr(base+16,inmap[base]|gpio[base])
                if base==A and v==1<<31:
                    shift=actual^255;phase=0
                if base==C and v==1<<10:
                    shift=(shift>>1)|((gpio[C]>>12&1)<<7)
                    phase+=1
                    if phase==8:echoes.append(shift)
                if base==D:
                    assert gpio[D]&(1<<14),"unsafe external step enable"
                    if not active:assert gpio[D]&(1<<15),"unexpected DO enable"
                if base in (D,E,F):
                    value=(gpio[E]>>3&3)|(gpio[F]>>8&4)|(gpio[D]&8)
                    outputs.add(value)
                    if not active:assert not value
            if not active and base in (B,D)and a==base:
                assert (v>>(26 if base==B else 2))&3==3,"CAN TX configured"
            return
        if a==UART+0x28:
            tx.append(v&255)
            if logger:
                if len(tx)==252:
                    reports.append(bytes(tx));tx.clear()
                    if len(reports)>=trace.count:m.emu_stop()
            elif len(tx)==72:packet(report(tx));tx.clear()
        if a==DWD and v==0xaaaa:countdog+=1
        for i,b in enumerate(CAN):
            if a==b+0x94:
                assert table[b].pop(0)==v
                ack_count+=1
            if a!=b+0xcc:continue
            assert active and v==1<<fc[b]
            j=fc[b];fc[b]=(j+1)%3
            ptr=RAMCAN+848*i
            ptr_tx=ptr+632+j*72
            h0=rd(ptr_tx);assert (h0>>29)==2 and rd(ptr_tx+4)==8<<16
            f=Frame.new(h0&0x1fffffff,bytes(m.mem_read(ptr_tx+8,8)))
            ix=(f.id&255)-1
            assert ix//3==i
            allmsgs[b]+=1;can_frames+=1
            if f.id>>24==4:stops+=1
            if wire is None:
                replies=[nodes[ix].answer(f)]
                if case=="silent"and ix==5 and nodes[ix].on:continue
            else:
                # Optional offline arbitration model. Only delivered requests
                # reach the six virtual drives. No real device I/O.
                replies=wire.enqueue(i,f,nodes)
            for ans in replies:
                k=responded[b]%3;responded[b]+=1
                assert len(table[b])<3
                table[b].append(k)
                ptr_rx=ptr+176+k*72
                m.mem_write(ptr_rx,struct.pack("<II",ans.id|(1<<30),8<<16)+bytes(ans.data))
    if wire is not None:wire.instrument(m)
    for a,z in [(TIM,0x4000b400),(A,F+1023)]:
        m.hook_add(UC_HOOK_MEM_WRITE,write,begin=a,end=z)
        m.hook_add(UC_HOOK_MEM_READ,read,begin=a,end=z)
    m.emu_start(reset,0,count=300000000 if io12 is not None else 18000000,
                timeout=240000000 if io12 is not None else 60000000)
    if len(reports)<3:raise AssertionError((case,len(reports),hex(m.reg_read(UC_ARM_REG_PC)),now,tx[:12]))
    r=reports[-1]
    if logger:
        assert outputs=={0}and not can_frames and rd(UART)==9
        assert not rd(0xe000e104)&(1<<6)
    elif io12 is not None:
        assert len(reports)==len(io12) and outputs=={0} and not can_frames and not table[CAN[0]] and not table[CAN[1]]
    elif not active:
        if case=="hse":assert r.fault=="CLOCK",r
        else:
            assert r.mode==Mode.BENCH and not r.outputs and not can_frames
            assert r.fio==(255 if case=="echo"else actual),r
            assert (r.flags&1)==int(case!="echo")
            assert r.di==15 and r.flags&2
    else:
        if wire is None:
            assert r.mode==Mode.TRIPPED and r.fault=={"silent":"FEEDBACK","unplug":"LINK","stop":"STOP"}[case],r
            assert stops>=36 and not r.outputs and not any(m.on for m in nodes)
        else:
            assert r.mode==Mode.TRIPPED and r.fault==wire.expected_fault and not r.outputs,r
            wire.finish(nodes,stops,ack_count,allmsgs,rd)
        assert outputs=={0,8}
    if case!="hse":
        for b in CAN:
            assert rd(b+28)==0x401
            assert rd(b+24)==(64 if active else 32),hex(rd(b+24))
    assert echoes[:3]==[165,90,165],echoes[:4]
    assert countdog>=10
    assert rd(UART+12)==139
    if io12 is not None:
        assert len(observed)==len(io12)*72 and len(echoes)==len(io12)*4
        assert all(q==[165,90][i%2] for i,q in enumerate(echoes))
        return dict(case=case,packets=len(reports),feed_count=countdog,frame_tx=[allmsgs[b]for b in CAN],
            fifo_acked=ack_count,do_values=sorted(outputs),shift_reads=len(echoes),
            injected_commands=0),bytes(observed)
    if logger:
        return dict(case=case,packets=len(reports),feed_count=countdog,frame_tx=[allmsgs[b]for b in CAN],
            fifo_acked=ack_count,do_values=sorted(outputs),uart_rx=False,actuation_symbols=False),b"".join(reports)
    # Exercise the compiled RX ISR, including the 8-bit wraparound and ORE.
    wr(UART+28,32);wr(UART+36,0x35)
    m.mem_write(sym["head"],b"\xff");m.mem_write(sym["tail"],b"\x01")
    m.reg_write(UC_ARM_REG_LR,FLASH+91)
    m.emu_start(irq,FLASH+90,count=1000)
    assert byte(sym["head"])==0 and byte(sym["ring"]+255)==0x35
    wr(UART+28,8);m.reg_write(UC_ARM_REG_LR,FLASH+91);m.emu_start(irq,FLASH+90,count=1000)
    assert byte(sym["serial_fault"])==1
    return dict(case=case,packets=len(reports),sensors=r.fio,mode=r.mode.name,
        cause=r.fault,feed_count=countdog,frame_tx=[allmsgs[b] for b in CAN],
        fifo_acked=ack_count,do_values=sorted(outputs),isr_wrap_and_error=True)

def suite():
    monitor,_=build.target()
    simulation,tag=build.target(testing=True)
    data={"scope":"ARM instruction emulation, mock timing and MMIO",
          "bench_sha256":hashlib.sha256(monitor.read_bytes()).hexdigest(),"runs":[]}
    for case in ("inputs","echo","hse","stop","unplug","silent"):
        r=run(monitor,0,case)if case in ("inputs","echo","hse")else run(simulation,tag,case)
        print(r,flush=True);data["runs"].append(r)
    (ROOT/"verification"/"Cortex.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8",newline="\n")
if __name__=="__main__":suite()
