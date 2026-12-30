"""A350 one-shot inspection / teaching / offline replay / serial link."""
from pathlib import Path
import argparse,json,sys
from . import spec,loom
from .vision import inspect,read,write
from .teaching import frames,learn,replay,commissioned,holdout,measured_views
from .recipe import NAMES
from .fixtures import LAYOUTS
def dump(d):print(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False))
def parse(argv=None):
    p=argparse.ArgumentParser(prog="python -m a350",description="A350 / 所有命令默认离线，capture、watch、run、io12 --rx 及 trace --port 访问指定设备。")
    commands=p.add_subparsers(dest="action",required=True)
    from .balance import command
    command(commands)
    from .seating import command as seat_command
    seat_command(commands)
    from .dockfit import command as dock_command
    dock_command(commands)
    from .massfit import command as mass_command
    mass_command(commands)
    from .beamcheck import command as beam_command
    beam_command(commands)
    from .beamphoto import command as photo_command
    photo_command(commands)
    from .quote import command as quote_command
    quote_command(commands)
    from .linebook import command as wire_command
    wire_command(commands)
    from . import plug
    plug.command(commands)
    from .wristfit import command as wrist_command
    wrist_command(commands)
    from . import continuity
    continuity.command(commands)
    from . import cantrace
    cantrace.command(commands)
    from . import datum
    datum.command(commands)
    from . import make
    make.command(commands)
    from . import screw
    screw.command(commands)
    from . import stages
    stages.command(commands)
    from . import handbook as bench
    bench.command(commands)
    from . import precut
    precut.command(commands)
    from . import pad
    pad.command(commands)
    from . import jig45
    jig45.command(commands)
    from . import io12
    io12.command(commands)
    from . import assist
    assist.command(commands)
    from . import q26
    q26.command(commands)
    from . import fit26
    fit26.command(commands)
    from . import level26
    level26.command(commands)
    from . import supply26
    supply26.command(commands)
    loom.command(commands)
    from .yfit import command as tap_command
    tap_command(commands)
    d=commands.add_parser("demo",help="用合成图走完示教、识别和回放，保存到 build/demo")
    d.add_argument("--out",type=Path)
    d.add_argument("--fixture",choices=tuple(LAYOUTS),default="P1")
    d.add_argument('--head',choices=('E','baseline'),default='E',help='E 使用现版集成模型，baseline 读取原分项示例')
    d=commands.add_parser("capture",help="指定 Basler 序列号采图")
    d.add_argument("serial");d.add_argument("folder",type=Path);d.add_argument("--frames",type=int,default=5)
    d=commands.add_parser("calibrate",help="棋盘格多视角内参与空料槽基准")
    d.add_argument("--checker",nargs="+",required=True);d.add_argument("--empty",nargs="+",required=True)
    d.add_argument("--fixture",choices=tuple(LAYOUTS),default="P1")
    d.add_argument("--pitch",type=float,default=18.);d.add_argument("--save",required=True)
    d=commands.add_parser('board-reference',help='记录两工位 B99 有板及空框，或 C6 带盖及无盖样本')
    d.add_argument('cal');d.add_argument('--save',required=True)
    for key in ('pick','drop','empty-pick','empty-drop'):
        d.add_argument('--'+key,type=Path,required=True)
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
        if k=="inspect":d.add_argument("--after",type=int,choices=(0,*NAMES),default=0,help="0 入料，1 单 T1，2 单 T2，3 双件送达")
        d.add_argument("images",nargs="+")
        if k!="replay":d.add_argument("--save",required=k=="teach")
    d=commands.add_parser("watch",help="仅读 J7 状态，串口不发送")
    d.add_argument("port");d.add_argument("--count",type=int,default=10)
    d=commands.add_parser("run",help="受保护工位，现场固件，手动发起一轮")
    d.add_argument("port");d.add_argument("cal");d.add_argument("teach");d.add_argument("profile")
    d.add_argument("--log",required=True);d.add_argument("--start-one-cycle",action="store_true",required=True)
    return p.parse_args(argv)
def demo(out=None,fixture='P1',head='E'):
    if head not in ('E','baseline') or fixture not in LAYOUTS:raise ValueError('unknown optical example')
    out=out or spec.ROOT/'build'/('demo'if fixture=='P1'else fixture)
    src=spec.ROOT/'vision'/('example'if fixture=='P1'else fixture) if head=='baseline'else spec.ROOT/'vision'/'E'/fixture
    cal=read(src/"Synthetic.json")
    if cal.get('fixture','P1')!=fixture:raise ValueError('demo fixture mismatch')
    teach=learn(cal,frames([src/"Output.png"]))
    write(out/"Teaching.json",teach)
    plan,j=replay(cal,teach,frames([src/"Input.png"]))
    delivered=inspect(cal,frames([src/"Output.png"]),teach["destination"],after=3)
    assert j and plan["status"]=="ready"and delivered["status"]=="delivered"
    check=loom.check_job(j)
    if check['rejected']:raise ValueError((check['revision'],check['first']))
    j.write(out)
    log={"sample_set":head,"fixture":fixture,"dress":check,"mode":"synthetic","picked":plan,"delivered":delivered,"trajectory":str(out/"cycle.csv")}
    write(out/"Report.json",log)
    return log
def main(argv=None):
    a=parse(argv);k=a.action
    if k=="demo":d=demo(a.out,a.fixture,a.head)
    elif k=='dress':
        d=loom.screen(loom.load(a.cycle) if a.cycle else [a.pose])
        if a.save:
            if a.cycle and a.cycle.resolve()==a.save.resolve():raise ValueError('choose another path for JSON')
            write(a.save,d)
        dump(d)
        return 0 if d['status']=='within_screen' else 2
    elif k in ('beam-photo','beam-cal'):
        from . import beamphoto
        d=beamphoto.run(a)
        dump(d)
        return 2 if d.get('status')=='hold' else 0
    elif k=='q26':
        from . import q26
        return q26.execute(a)
    elif k=='assist':
        from . import assist
        return assist.execute(a)
    elif k=='io12':
        from . import io12
        return io12.execute(a)
    elif k=='jig45':
        from . import jig45
        return jig45.execute(a)
    elif k=='pad':
        from . import pad
        return pad.execute(a)
    elif k=='precut':
        from . import precut
        return precut.execute(a)
    elif k=='bench':
        from . import handbook as bench
        d=bench.run(a)
        if not a.json:print(bench.summary(d));return 0
    elif k=='stage':
        from . import stages
        d=stages.run(a)
    elif k=='screw':
        from . import screw
        d=screw.run(a)
    elif k=='make':
        from . import make
        d=make.run(a)
    elif k=='datum':
        from . import datum
        d=datum.run(a)
        dump(d)
        return 2 if d['status']=='hold' else 0
    elif k=='trace':
        from . import cantrace
        d=cantrace.run(a)
        dump(d)
        return 2 if d['status']=='hold' else 0
    elif k=='loom-check':
        from . import continuity
        d=continuity.run(a)
        dump(d)
        return 2 if d['status']=='hold' else 0
    elif k=='weigh':
        from . import beamcheck
        d=beamcheck.run(a)
        dump(d)
        return 2 if d['status']=='hold' else 0
    elif k=='fit-mass':
        from . import massfit
        d=massfit.run(a)
        dump(d)
        return 2 if d['status']=='hold' else 0
    elif k=='supply-q26':
        from . import supply26
        return supply26.run(a)
    elif k=='level-q26':
        from . import level26
        return level26.run(a)
    elif k=='fit-q26':
        from . import fit26
        return fit26.run(a)
    elif k=='fit-dock':
        from . import dockfit
        d=dockfit.run(a)
        dump(d)
        return 2 if d['status']=='hold' else 0
    elif k=='fit-tap':
        from . import yfit
        d=yfit.run(a)
        dump(d)
        return 2 if d['status']=='hold' else 0
    elif k=='fit-loom':
        from . import wristfit
        if a.blank:
            content=json.dumps(wristfit.form(trunk=a.trunk,q26=a.q26),indent=2,ensure_ascii=False)+'\n'
            a.blank.parent.mkdir(parents=True,exist_ok=True)
            with a.blank.open('x',encoding='utf8',newline='\n')as f:f.write(content)
            dump(dict(created=str(a.blank),status='blank'))
            return 0
        data=wristfit.load(a.batch) if a.batch else None
        if a.batch and data is None:raise ValueError('缺少样件数据')
        d=wristfit.screen(data,trunk=a.trunk,q26=a.q26)
        dump(d)
        return 2 if d['status']=='hold' else 0
    elif k=='pin':
        from .plug import run as pin_run
        d=pin_run(a)
    elif k=='wire':
        if a.q26:
            from .loom26 import query
            d=query(a.key,direct=a.direct,family=a.family)
        else:
            from .linebook import trace
            d=trace(a.key,direct=a.direct,family=a.family,drive=a.drive)
    elif k=='quote':
        from .quote import run as quote_run
        d=quote_run(a)
    elif k=='seat':
        from .seating import screen
        d=screen(a.name,a.pose,a.error,part=a.part,pocket=a.pocket)
        if a.save:write(a.save,d)
        dump(d)
        return 0 if d['status']=='clear' else 2
    elif k=='balance':
        from .balance import calculate
        d=calculate(a.setup,a.gross,a.load,a.x,a.y,a.error_g,a.error_mm)
        if a.save:write(a.save,d)
        dump(d)
        return 0 if d['status']=='within_screen'else 2
    elif k=="capture":
        from .camera import capture
        d=capture(a.serial,a.folder,a.frames)
    elif k=="calibrate":d=commissioned(a.checker,a.empty,a.pitch,a.fixture)
    elif k=="board-reference":
        from .boardcheck import commissioned_reference
        d=commissioned_reference(read(a.cal),{n:getattr(a,n)for n in ('pick','drop','empty_pick','empty_drop')})
        write(a.save,d)
        dump({'saved':str(a.save),'fixture':d['fixture'],'counts':{n:d['population'][n]['counts']for n in ('pick','drop')}})
        return 0
    elif k=="holdout":d=holdout(read(a.cal),a.measurements)
    elif k=="inspect":d=inspect(read(a.cal),frames(a.images),after=a.after)
    elif k=="teach":
        cal=read(a.cal)
        d=learn(cal,measured_views(cal,a.images))
    elif k=="replay":
        d,j=replay(read(a.cal),read(a.teach),frames(a.images),a.scale)
        if j:
            d['dress']=loom.check_job(j)
            if d['dress']['rejected']:
                d['status']='hold'
                write(a.out/'Report.json',d)
                dump(d)
                return 2
            j.write(a.out)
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
    dump({k:v for k,v in d.items()if k!="population"})
    return 0
if __name__=="__main__":
    try:sys.exit(main())
    except (ValueError,KeyError,RuntimeError,OSError,ImportError)as e:
        print("A350  |  "+str(e),file=sys.stderr);sys.exit(2)
