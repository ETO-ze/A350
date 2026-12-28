"""Build offline tests, two receive-only variants, or a unit-specific controller.

Run from the repository root. Live builds require a complete local measurement
file. No tool here downloads or flashes an image, opens a COM port or powers a drive.
"""
import json,math,os,sys,shutil,subprocess,zlib,struct,hashlib,argparse
from pathlib import Path
from .recipes import generate,ROOT,floats
from a350 import spec
DEV=ROOT.parent/"build"/"controller"
PIN=ROOT.parent/"hardware"/"S2"/"BringUp"/"board_pins.h"
SRC=("control.c","drive.c","robot.c")
LIMIT_I=[16,43,57,16,16,16]
LIMIT_T=[14,60,36,14,14,5.5]
DEF={"unit":"MEASURE FIRST","scale":4,"independent_protection_tested":False,
    "support_at_park_tested":False,"drives_timeout_tested":False,"tool_proof_tested":False,
    "axes":[dict(id=k+1,model=v,serial="",fw="",zero_rad=None,sign=None,
                 current_limit_A=None,torque_limit_Nm=None,range_rad=None)
            for k,v in enumerate(spec.MODELS)]}

def validate(d):
    if not isinstance(d,dict) or set(DEF)!=set(d):raise ValueError("site schema")
    if not isinstance(d["unit"],str) or d["unit"] in ("",DEF["unit"],"test-only"):
        raise ValueError("unique unit identifier required")
    for key in DEF:
        if key.endswith("_tested") and d[key] is not True:raise ValueError(key)
    if type(d["scale"])is not int or not 2<=d["scale"]<=8:raise ValueError("time scale")
    axes=d["axes"]
    if not isinstance(axes,list)or len(axes)!=6:raise ValueError("six axes")
    for i,a in enumerate(axes):
        if set(a)!=set(DEF["axes"][i]) or a["id"]!=i+1 or a["model"]!=spec.MODELS[i]:
            raise ValueError(f"axis J{i+1} address/model mismatch")
        if not all(isinstance(a[k],str)and a[k].strip()for k in ["serial","fw"]):
            raise ValueError(f"axis J{i+1} provenance")
        for k in ["zero_rad","sign","torque_limit_Nm","current_limit_A","range_rad"]:
            if type(a[k]) not in (int,float) or not math.isfinite(a[k]):
                raise ValueError(f"J{i+1} missing {k}")
        if not (abs(a["zero_rad"])<=6.29 and a["sign"]in (-1,1) and a["range_rad"]==12.57
                and 0<a["current_limit_A"]<LIMIT_I[i]and 0<a["torque_limit_Nm"]<LIMIT_T[i]):
            raise ValueError(f"axis J{i+1} limits, zero, scale or polarity invalid")
    if len({a["serial"]for a in axes})!=6:raise ValueError("duplicate serial")
    return d
def virtual():
    # Sign alternation and non-zero offsets exercise both directions of conversion.
    return dict(unit="test-only",scale=2,axes=[dict(zero_rad=x/20-.2,sign=1 if x%2==0 else -1,
        torque_limit_Nm=spec.REFERENCE_NM[x],current_limit_A=5.) for x in range(6)])
def config(out,site=None,*,testing=False,table=False):
    h=generate(out,table)
    if testing:site=virtual()
    if site and not testing:validate(site)
    s=site or dict(axes=[dict(sign=1,zero_rad=0,current_limit_A=0,torque_limit_Nm=0)]*6,scale=4)
    check=json.dumps(s,sort_keys=True,separators=(",",":")).encode()+h.encode()
    for path in (PIN,*(ROOT/k for k in (*SRC,"a350.h","board.c","g474.ld","build.py"))):
        check+=path.read_bytes().replace(b"\r\n",b"\n")
    tag=zlib.crc32(check) if site else 0
    sitebody=[floats([a[k] for a in s["axes"]])for k in
        ("zero_rad","sign","torque_limit_Nm","current_limit_A")]
    sitebody += [f"0x{tag:08x}u",str(int(bool(site))),str(s["scale"])]
    c='#include "a350.h"\nconst Site site={\n    '+",\n    ".join(sitebody)+"\n};\n"
    (out/"site.c").write_text(c,encoding="ascii",newline="\n")
    return tag

def run(args):
    subprocess.run([str(i)for i in args],cwd=ROOT,check=True)
def compiler():
    return os.environ.get("ARM_GCC")or shutil.which("arm-none-eabi-gcc")or "arm-none-eabi-gcc"
def host():
    out=DEV/"plant";tag=config(out,testing=True)
    dest=out/("plant.dll"if os.name=="nt"else "plant.so")
    cmd=[os.environ["ZIG"],"cc"]if os.environ.get("ZIG")else [os.environ.get("CC","cc")]
    run([*cmd,"-std=c11","-shared","-O2","-g0","-Wall","-Wextra","-Werror",
         "-fPIC","-I.","-I",out,*SRC,out/"site.c","tests/bridge.c","-o",dest,"-lm"])
    return dest,tag
def target(site=None,*,testing=False,table=False,trace=False):
    if trace and (testing or site is not None):raise ValueError("trace accepts no motion profile")
    if site is not None and not site:raise ValueError("empty site profile")
    mode="trace"if trace else "lab"if site is None else "unit"
    if testing:mode="emulation"
    out=DEV/mode;tag=config(out,site,testing=testing,table=table)
    outname={"emulation":"nondeploy","unit":f"A350-{tag:08x}","lab":"A350-ReadOnly","trace":"A350-Trace"}[mode]
    passive=mode in ("lab","trace")
    dest=out if not passive else ROOT/"bin"
    dest.mkdir(exist_ok=True,parents=True)
    elf=dest/(outname+".elf");image=dest/(outname+".bin")
    cc=compiler()
    tools=cc.removesuffix(".exe").removesuffix("gcc")
    run([cc,"-mcpu=cortex-m4","-mthumb","-mfpu=fpv4-sp-d16","-mfloat-abi=hard",
         "-std=gnu11","-Os","-g0","-ffunction-sections","-fdata-sections",
         "-ffreestanding","-fno-unwind-tables","-Wall","-Wextra","-Werror","-Wdouble-promotion",
         "-I.","-I",out,"-I",PIN.parent,"-DA350_ACTIVE="+str(int(not passive)),"-DA350_TRACE="+str(int(trace)),
         "-DA350_TEST_IMAGE="+str(int(testing)),
         "-nostartfiles","--specs=nano.specs","--specs=nosys.specs","-Tg474.ld",
         "-Wl,--gc-sections","-Wl,--build-id=none","-Wl,-Map,"+str(out/"image.map"),
         "board.c",*SRC,*(["trace.c"]if trace else []),out/"site.c","-lm","-lc","-lnosys","-o",elf])
    run([tools+"objcopy","-O","binary",elf,image])
    run([tools+"size",elf])
    b=image.read_bytes()
    sp,pc=struct.unpack_from("<II",b)
    assert sp==0x20010000 and pc&1 and 0x08000201<=pc<0x08000000+len(b)<0x08080000
    meta={"model":"STM32G474VET6","profile":mode,"recipe_tag":f"{tag:08x}",
          "flash_base":"0x08000000","image_bytes":len(b),
          "sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in (elf,image)}}
    if trace:meta.update(protocol=2,bytes_per_record=252,period_ms=40,can_tx=False,uart_rx=False)
    if site:meta.update(unit=site["unit"],scale=site["scale"])
    (dest/(outname+".json")).write_text(json.dumps(meta,indent=2)+"\n",encoding="ascii",newline="\n")
    print(outname,len(b),"bytes")
    return image,tag

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument("--trace",action="store_true",help="listen-only CAN window logger with J7 transmit only")
    g.add_argument("--site",type=Path,help="local measurements for a specific machine")
    g.add_argument("--host",action="store_true",help="build the host test library only")
    p.add_argument("--tables",action="store_true",help="rebuild Recipe.csv and measurement template")
    a=p.parse_args()
    if a.tables:(ROOT/"Site.blank.json").write_text(json.dumps(DEF,indent=2)+"\n",encoding="ascii",newline="\n")
    if a.host:print(host())
    else:
        profile=validate(json.loads(a.site.read_text(encoding="utf-8-sig")))if a.site else None
        target(profile,table=a.tables,trace=a.trace)
