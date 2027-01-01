"""Exhaustive one-sample input matrix from nominal execution states.
Uses the virtual C bridge only, with no access to the target or peripheral.
"""
from .final_sil import C, build, CACHE, BOOK, ROOT, ToolPlant, Mode, TRIALS, verify, check, table, data, filehash
import os
from collections import Counter

FIELDS='ticks nominal_errors matrix admitted rejected advances lock_violation proof_violation permit_violation fault_do flags flag_violation wrong_reason unknown'.split()
BITS='IN1_lock IN2_free IN3_id1 IN4_id2 IN5_closed IN6_vac IN7_open IN8_ball DI1_T1 DI2_T2 DI3_air DI4_permit'.split()
ERRORS='OK STOP POWER FIO AIR PERMIT LINK CMD CAMERA RANGE CAN REPLY DRIVE FEEDBACK TRACK HEAT RATE INPUT STAND TIMEOUT MATH STALE UART TIMING CLOCK CONFIG POSITION TORQUE'.split()
class Count(C.Structure):
    _fields_=[(k,C.c_uint32)for k in FIELDS]+[('one',C.c_uint32*12),('admitted_one',C.c_uint32*12),('errors',C.c_uint32*32)]
def test_host():
    check(__debug__,'enable Python tests')
    out=CACHE/'snapshot'
    tag=build.config(out,testing=True)
    dest=out/('probe.dll'if os.name=='nt'else 'probe.so')
    cc=[os.environ['ZIG'],'cc']if os.environ.get('ZIG')else [os.environ.get('CC','cc')]
    build.run([*cc,'-std=c11','-shared','-O2','-g0','-Wall','-Wextra','-Werror','-fPIC','-I.','-I',out,
          *build.SRC,out/'site.c',ROOT/'engineering/final_probe.c','-o',dest,'-lm'])
    lib=C.CDLL(str(dest))
    check(lib.counter_bytes()==C.sizeof(Count),'counter ABI')
    return lib,tag

class Scanner:
    def __init__(self,lib):
        self.lib=lib
        self.p=None
        self.stages={}
    def __getattr__(self,k):return getattr(self.lib,k)
    def step(self,f,d,flags):
        r=self.p.r
        if r.mode==Mode.EXECUTE:
            z=self.stages.setdefault(r.stage,Count())
            check(self.lib.scan_inputs(f,d,flags,C.byref(z))==0,'snapshot',r.tick,r.stage)
        self.lib.step(f,d,flags)

def main():
    verify()
    lib,tag=test_host()
    rows=[];tot=Counter();singles=Counter();admit=Counter();why=Counter()
    for name,(recipe,delta)in TRIALS.items():
        proxy=Scanner(lib);proxy.p=ToolPlant(proxy,tag)
        proxy.p.go(recipe,delta)
        proxy.p.reach()
        check(len(proxy.stages)==sum(i==recipe for i,j in BOOK),'coverage',name)
        for k,z in sorted(proxy.stages.items()):
            m=BOOK[recipe,k]
            record=dict(path=name,recipe=recipe,stage=k,action=m['action'],movement=m['path'],tool=m['on_wrist'])
            check(z.matrix==4096*z.ticks==z.admitted+z.rejected and z.flags==7*z.ticks,'counts')
            check(sum(z.errors)==z.rejected and sum(z.errors[len(ERRORS):])==0 and
                  all(n==z.ticks for n in z.one),'codes')
            for key in FIELDS:
                val=getattr(z,key);tot[key]+=val;record[key]=val
            for i,bit in enumerate(BITS):
                admit[bit]+=z.admitted_one[i];singles[bit]+=z.one[i]
                record[bit+'_accepted']=z.admitted_one[i]
            for j,t in enumerate(ERRORS):
                why[t]+=z.errors[j]
                if t in ('PERMIT','AIR','INPUT','STAND','TIMEOUT'):record[t+'_trips']=z.errors[j]
            rows.append(record)
        print(name,len(rows),tot['matrix'],flush=True)
    table('Control/InputsByStage.csv',rows)
    table('Control/InputBits.csv',[dict(signal=k,flips=singles[k],accepted=admit[k],trips=singles[k]-admit[k])for k in BITS])
    check(len(rows)==208 and not sum(tot[k]for k in ['nominal_errors','lock_violation','proof_violation',
          'permit_violation','fault_do','flag_violation','wrong_reason','unknown']),'invariant',tot)
    data('Control/Inputs.json',dict(stages=len(rows),totals=dict(tot),trips={k:v for k,v in why.items()if v},
        methods='Every pre-step EXECUTE state of four nominal virtual jobs is copied for every combination of eight FIO and four DI bits. Separately test all seven non-normal combinations of echo, power and stop flags on the nominal inputs. C tick() compiled with real functional sources and virtual configuration. A changed sample is discarded after one controller tick. The original job always sees nominal feedback.',
        scope='All BOOT, CONFIGURE and HOLD samples excluded from this matrix. Acceptance includes waits, phase-dependent transitions and redundant bits. One tick admission is not a diagnosis of physical safety or fault coverage over time. Relays, asynchronous sampling, undetectable aliasing, cable defects and mechanical outcomes are outside this model.',
        sources={p:filehash(ROOT/p)for p in ['engineering/final_probe.c','firmware/control.c','firmware/a350.h',
        'firmware/robot.c','firmware/drive.c','firmware/Recipe.csv','firmware/tests/bridge.c','firmware/tests/q26.py']}))
    print(dict(tot))

if __name__=='__main__':main()
