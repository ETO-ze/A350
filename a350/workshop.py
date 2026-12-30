"""Q26 field commands, pure Python. No transport, vision stack or machine I/O."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from .spec import ROOT
from . import fit26,level26,loom26,q26,supply26

FORMS={
    '01-ATI.csv':'mechanical/Interface/Q26/RFQ/Return.csv',
    '02-C6.csv':'mechanical/C6/Record.csv',
    '03-Cuts.csv':'mechanical/Interface/Q26/Build/CutRecord.csv',
    '04-Pieces.csv':'mechanical/Interface/Q26/Gauge/Record.csv',
    '05-Level.csv':'level-q26 --blank',
    '06-Pair.csv':'fit-q26 --blank',
}
NOTE="""A350   /   C6 · Q26.1    首件工作副本

01  ATI 供应商认可图与书面答复。设计假设不填入实测列。
02  C6 实物公差、装料和托梁。垫片按实际测量调整。
03  线管下料。在实物上确认弯曲与插拔余量。备料值不作裁线指令。
04  散件首检底稿。保留量具、原始证据和基准说明。
05  左右座调高，可选 Q26N。在独立断电、无压和已支承的台架进行。
06  Q26 来料与配套记录。只核散件时可用 fit-q26 --bench --read。
    若用 05 的 --to-fit 生表，写到新文件再补其他项目，不能覆盖 06。

电气表必须绑定样件和仪表。先按图纸核实测量对象与完全断开条件，再分开运行
python -S -m a350.workshop q26 board --serial 样件号 --meter 仪表号 --blank 新文件路径
样件和仪表号用实物的英文或数字标识。cable、joined、t2 各用自己的独立新表。

这组表的初始摘要只为辨认空白表版本。对实测值不作签署。不要填入仿真和示例读数。
此工具不连接机器。表内任何结果均不批准上电、采购、加压、承载或动作。
"""


def new_forms(dst):
    dst=Path(dst)
    # Read and validate source data before creating the new directory.
    content={k:(ROOT/v).read_bytes()for k,v in FORMS.items()if v.endswith('.csv')}
    identity={'level':level26.tag(),'pair':fit26.identity()}
    if not all(content.values()):raise ValueError('源表为空')
    dst.mkdir(parents=True,exist_ok=False)
    for name,raw in content.items():
        with (dst/name).open('xb')as f:f.write(raw)
    level26.save(dst/'05-Level.csv',level26.form())
    fit26.template(dst/'06-Pair.csv')
    with (dst/'00-Start.txt').open('x',encoding='utf-8-sig',newline='\n')as f:f.write(NOTE)
    record=dict(revision='Q26.1',purpose='empty_templates_only',design=identity,offline=True,
        order=False,motion=False,measured=False,forms=[
          dict(name=k,source=v,initial_sha256=hashlib.sha256((dst/k).read_bytes()).hexdigest())
          for k,v in FORMS.items()])
    with (dst/'Blank.json').open('x',encoding='utf-8',newline='\n')as f:
        json.dump(record,f,ensure_ascii=False,indent=2)
        f.write('\n')
    return record


def main(argv=None):
    cli=argparse.ArgumentParser(prog='python -S -m a350.workshop',
        description='A350 Q26.1 首件准备。仅本地文件，使用 Python 标准库。')
    commands=cli.add_subparsers(dest='action',required=True)
    p=commands.add_parser('new',help='在新目录准备一套空白首件表，已有目录不改动')
    p.add_argument('folder',type=Path)
    c=commands.add_parser('wire',help='按 Q26.1 查针、管路、端接或备料号，返回 JSON')
    c.add_argument('key',help='如 YT1.J2.2、MT1.3、SL7')
    c.add_argument('--q26',action='store_true',help=argparse.SUPPRESS)
    c.add_argument('--direct',action='store_true')
    c.add_argument('--family',choices=('IN','CP','PE','AIR'))
    for module in (q26,fit26,level26,supply26):module.command(commands)
    args=cli.parse_args(argv)
    try:
        if args.action=='wire':
            obj=loom26.query(args.key,direct=args.direct,family=args.family)
        elif args.action=='new':
            obj=new_forms(args.folder)
        else:
            return {'q26':q26.execute,'fit-q26':fit26.run,'level-q26':level26.run,
                    'supply-q26':supply26.run}[args.action](args)
        print(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2))
        return 0
    except (OSError,ValueError,KeyError,RuntimeError,csv.Error,ArithmeticError)as exc:
        print('A350 Q26  |  '+str(exc),file=sys.stderr)
        return 2


if __name__=='__main__':sys.exit(main())
