"""Blank forms and paired height measurements for the Q26Z bridge.
Cold fixture only. Does not open any serial, camera, CAN or network path.
"""
from __future__ import annotations
import csv,hashlib,json,math,re
from decimal import Decimal as D
from pathlib import Path
from . import fit26

BASE=fit26.BASE/'Level'
FORMAT='Q26Z-1'
SCOPE='只核静态调高和试配尺寸。接合后还要核抬升、实际感应和断电顺序。工具锁定、带载和上机另验。'
HEAD=fit26.HEAD


def tag():
    h=hashlib.sha256((FORMAT+' '+fit26.identity()).encode('ascii'))
    for p in [BASE/'Q26Z.step',BASE/'Q26R7.step',BASE/'Q26R9.step',fit26.BASE/'STEP/Q26E.step']:
        h.update(p.read_bytes().replace(b'\r\n',b'\n').split(b'\nDATA;\n',1)[-1])
    return h.hexdigest()[:18]


def form():
    def row(name,msg,ref,unit='mm'):
        return [name,msg,unit,ref,'','']
    yield row('LOT','日期、批次、T1 和 T2 配对编号',FORMAT+'-'+tag(),'文本')
    yield row('REF','量具和标定记录编号','校准有效','文本')
    for k,side in [('T1','左'),('T2','右')]:
        def r(name,text,x='',unit='mm'):return row(k+'.'+name,side+'座  '+text,x,unit)
        yield r('H','Z 在测孔处的标定厚度','10.00')
        for j in (1,2,3):
            yield r('D'+str(j),'Z 顶到检测头，独立落座 '+str(j),'11.30')
            yield r('P'+str(j),'钢靶相对接触面的向下突出，复测 '+str(j),'0.40')
        yield r('U','对 D−H−P 合并绝对误差的保守上界，含就位、倾斜等','>0')
        yield r('A','靶中心到横向最近遮挡或边缘的最小距离','5.10')
        yield r('B','靶中心到纵向最近遮挡或边缘的最小距离','6.00')
        yield r('DX','探头对靶横向最大偏差，含误差','≤1.00')
        yield r('DY','探头对靶纵向最大偏差，含误差','≤1.00')
        yield r('YAW','标准靶相对实物的最大转角，含误差','≤0.25','°')
        yield r('HW','探头实物最大半径','4.00')
        yield r('HR','探头轴线到两颗凸头最近边缘的最小距离，含误差','5.10')
        yield r('HT','顶螺母最高点到两颗凸头最低点最小轴向净距，含误差','1.30')


def save(path,rows):
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('x',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([HEAD,*rows])


def parse(path):
    path=Path(path)
    if path.stat().st_size>120000:raise ValueError('文件过大')
    source={r[0]:r[:4]for r in form()}
    try:
        with path.open(encoding='utf-8-sig',newline='')as f:
            lines=csv.reader(f,strict=True)
            if next(lines,None)!=HEAD:raise ValueError('表头不符')
            values={}
            for row in lines:
                if len(row)!=6 or row[0]in values or source.get(row[0])!=row[:4]:
                    raise ValueError('模板、设计参考、ID 或版次不符')
                key=row[0]
                x=row[4].strip()
                if row[2]=='文本':
                    if (not 2<=len(x)<=128 or x.upper()in ('NA','N/A','NONE','TBD','空白','示例','未填','待定')
                        or x[0]in '=+-@'or any(ord(c)<32 for c in x)):
                        raise ValueError('缺少可识别的编号 '+key)
                    values[key]=x
                elif re.fullmatch(r'(?:\d{1,3}(?:\.\d{1,6})?|\.\d{1,6})',x,re.ASCII):
                    values[key]=D(x)
                else:raise ValueError('需要非负十进制数 '+key)
    except csv.Error as e:raise ValueError('CSV 格式异常')from e
    if values.keys()!=source.keys():raise ValueError('记录缺行')
    return values


def check(values):
    issues=[]
    out=dict(tools={},serial=values['LOT'],meter=values['REF'],scope=SCOPE,template=tag(),offline=True,
             order=False,motion=False,issues=issues)
    for k in fit26.TOOLS:
        def v(a):return values[k+'.'+a]
        def check_if(ok,key,msg):
            if not ok:issues.append([k+'.'+key,msg])
        h=v('H')
        u=v('U')
        dep=[v('D'+str(j))for j in (1,2,3)]
        proj=[v('P'+str(j))for j in (1,2,3)]
        check_if(D('9.98')<=h<=D('10.02'),'H','复核调高桥平行度和标定厚度')
        check_if(u>0,'U','必须计入实际合并误差')
        check_if(min(proj)>0 and min(dep)>h,'D','测头和钢片两组读数都取正值')
        # Extremes need not be paired by acquisition time.
        gap=[min(dep)-h-max(proj)-u,max(dep)-h-min(proj)+u]
        check_if(D('.65')<=gap[0]<=gap[1]<=D('1.15'),'GAP','静距超界，调整后重新测量')
        check_if(v('YAW')<=D('.25')and max(v('DX'),v('DY'))<=1,'DX','对中或旋角偏差超出估算范围')
        theta=math.radians(float(v('YAW')))
        half=D(math.ceil(4e6*(abs(math.cos(theta))+abs(math.sin(theta)))))/10**6
        mx=v('A')-v('DX')-half
        my=v('B')-v('DY')-half
        check_if(D(0)<v('A')<=D('10.2')and D(0)<v('B')<=6 and min(mx,my)>0,'A',
                 '8×8 参考区域可能被螺钉遮挡或越边，复核钢片和头部')
        clearance=v('HR')-v('HW')
        check_if(D('3.8')<=v('HW')<=D('4.1')and D(0)<v('HR')<=D('7.1')and clearance>0,
                 'HR','探头与凸头局部余量不足或外形读数不符')
        check_if(v('HT')>D('.15'),'HT','检修时下移 0.15 的余量不足')
        out['tools'][k]=dict(gap_mm=gap,projected_lift_budget_mm=D('1.60')-gap[1],
             clear_patch_margin_mm=[mx,my],sensor_to_head_mm=clearance,nut_after_lower_mm=v('HT')-D('.15'),
             in_tuning_band=D('.75')<=gap[0]and gap[1]<=D('.85'))
    out['record_id']=hashlib.sha256(json.dumps({k:str(v)for k,v in values.items()},sort_keys=True).encode()).hexdigest()[:20]
    out['status']='hold'if issues else'cold_review'
    return out


def copy_gaps(d,dest):
    if d['issues']or d['status']!='cold_review':raise ValueError('有未满足项目，保留原表')
    # Start a new form with just the two bounded gaps. No arbitrary lab
    # strings, spreadsheet formulae, or hypothetical dimensions are copied.
    rows=list(fit26.form())
    bounds={key+'.GAP.'+side:format(t,'f')for key,v in d['tools'].items()
            for side,t in zip(('LO','HI'),v['gap_mm'])}
    for r in rows:
        if r[0]in bounds:
            r[4]=bounds[r[0]]
            r[5]='Q26Z '+d['record_id']+'  复核配对号'
    assert sum(bool(row[4])for row in rows)==4
    save(dest,rows)


def command(cmd):
    p=cmd.add_parser('level-q26',help='用 Q26Z 离线核算左右两只 D04 的静距和钢靶余量')
    g=p.add_mutually_exclusive_group()
    g.add_argument('--blank',type=Path,help='生成新调高记录')
    g.add_argument('--read',type=Path,help='读取已填的 Q26Z CSV')
    p.add_argument('--to-fit',type=Path,help='仅将 4 个静距边界写入一份新的 fit-q26 空表')
    p.add_argument('--json',action='store_true')


def run(a):
    try:
        if a.to_fit and not a.read:raise ValueError('--to-fit 需要 --read')
        if a.read:
            d=check(parse(a.read))
            if a.to_fit and d['status']=='cold_review':
                copy_gaps(d,a.to_fit)
                d['new_fit_form']=str(a.to_fit)
        else:
            d=dict(status='design_only',scope=SCOPE,template=tag(),rows=len(list(form())),
                   nominal_gap_mm=.90,initial_target_mm=.80,offline=True,motion=False,order=False)
            if a.blank:save(a.blank,form());d['saved']=str(a.blank)
    except (ValueError,OSError)as e:
        print(str(e));return 2
    if a.json:print(json.dumps(fit26.numbers(d),indent=2,ensure_ascii=False,allow_nan=False))
    else:
        print('Q26Z',d['status'],d['template'])
        if 'record_id'in d:print('记录摘要',d['record_id'])
        for key,v in d.get('tools',{}).items():
            print(key,'静距上下界 mm',*[format(q,'f')for q in v['gap_mm']],
                  '锁紧抬升预算 mm',format(v['projected_lift_budget_mm'],'f'))
        for key,s in d.get('issues',[]):print(key,s)
        if 'saved'in d:print(d['saved'])
        if 'new_fit_form'in d:print('已生成待补全的新表',d['new_fit_form'])
        print(SCOPE)
    return 3 if d['status']=='hold'else 0
