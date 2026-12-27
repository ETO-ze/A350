"""A350 one-shot inspection / teaching / offline replay / serial link."""
from pathlib import Path
import argparse,json,sys
from . import spec
from .vision import inspect,read,write
from .teaching import frames,learn,replay,commissioned,holdout
from .recipe import NAMES
def dump(d):print(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False))
def parse(argv=None):
    p=argparse.ArgumentParser(prog="python -m a350",description="A350 / 所有命令默认离线，capture、watch、run 访问指定设备。")
    commands=p.add_subparsers(dest="action",required=True)
    d=commands.add_parser("demo",help="用合成图走完示教、识别和回放，保存到 build/demo")
    d.add_argument("--out",type=Path,default=spec.ROOT/"build"/"demo")
    d=commands.add_parser("capture",help="指定 Basler 序列号采图")
    d.add_argument("serial");d.add_argument("folder",type=Path);d.add_argument("--frames",type=int,default=5)
    d=commands.add_parser("calibrate",help="棋盘格多视角内参与空料槽基准")
    d.add_argument("--checker",nargs="+",required=True);d.add_argument("--empty",nargs="+",required=True)
    d.add_argument("--pitch",type=float,default=18.);d.add_argument("--save",required=True)
    d=commands.add_parser("holdout",help="独立测量对照")
    d.add_argument("cal");d.add_argument("measurements");d.add_argument("--save",required=True)
    for k,desc in [("inspect","检查一组照片的占位和工件姿态"),
                   ("teach","从放好基准工件的出料位记录目标"),
                   ("replay","用新图和已教目标重算轨迹")]:
        d=commands.add_parser(k,help=desc)
        d.add_argument("cal")
        if k=="replay":
            d.add_argument("teach");d.add_argument("--out",type=Path,required=True)
            d.add_argument("--scale",type=int,choices=range(2,9),default=2)
        if k=="inspect":d.add_argument("--after",type=int,choices=NAMES,default=0)
        d.add_argument("images",nargs="+")
        if k!="replay":d.add_argument("--save",required=k=="teach")
    d=commands.add_parser("watch",help="仅读 J7 状态，串口不发送")
    d.add_argument("port");d.add_argument("--count",type=int,default=10)
    d=commands.add_parser("run",help="受保护工位，现场固件，手动发起一轮")
    d.add_argument("port");d.add_argument("cal");d.add_argument("teach");d.add_argument("profile")
    d.add_argument("--log",required=True);d.add_argument("--start-one-cycle",action="store_true",required=True)
    return p.parse_args(argv)
def demo(out):
    src=spec.ROOT/"vision"/"example"
    cal=read(src/"Synthetic.json")
    teach=learn(cal,frames([src/"Output.png"]))
    write(out/"Teaching.json",teach)
    plan,j=replay(cal,teach,frames([src/"Input.png"]))
    delivered=inspect(cal,frames([src/"Output.png"]),after=3)
    assert j and plan["status"]=="ready"and delivered["status"]=="delivered"
    j.write(out)
    log={"mode":"synthetic","picked":plan,"delivered":delivered,"trajectory":str(out/"cycle.csv")}
    write(out/"Report.json",log)
    return log
def main(argv=None):
    a=parse(argv);k=a.action
    if k=="demo":d=demo(a.out)
    elif k=="capture":
        from .camera import capture
        d=capture(a.serial,a.folder,a.frames)
    elif k=="calibrate":d=commissioned(a.checker,a.empty,a.pitch)
    elif k=="holdout":d=holdout(read(a.cal),a.measurements)
    elif k=="inspect":d=inspect(read(a.cal),frames(a.images),after=a.after)
    elif k=="teach":d=learn(read(a.cal),frames(a.images))
    elif k=="replay":
        d,j=replay(read(a.cal),read(a.teach),frames(a.images),a.scale)
        if j:j.write(a.out)
        write(a.out/"Report.json",d)
    elif k=="watch":
        from .live import watch
        for r in watch(a.port,a.count):print(json.dumps(r,ensure_ascii=False),flush=True)
        return 0
    else:
        from .live import run
        d=run(a.port,read(a.cal),read(a.teach),read(a.profile),a.log)
        if d.get("status")!="delivered":dump(d);return 2
    if getattr(a,"save",None):write(a.save,d)
    dump(d)
    return 0
if __name__=="__main__":
    try:sys.exit(main())
    except (ValueError,KeyError,RuntimeError,OSError,ImportError)as e:
        print("A350  |  "+str(e),file=sys.stderr);sys.exit(2)
