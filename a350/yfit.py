"""Offline dimensional fit of a cold Y11 coupon. No crimp or live-bus approval."""
import csv,hashlib,json,math
from pathlib import Path
from .spec import ROOT
from .wristfit import load
from . import pzero26

P=ROOT/'wiring'/'Taps'/'Y11'
VERSION='Q1-C / Y11-1'
SOURCES=('K17Y.step','K17Z.step','Knots.csv','Lengths.csv','Pairs.csv','Shell.csv',
         'Entry.csv','SolidFaces.csv','Cradle.json','Budget.csv','Installed.json','Motion.json')
def tag():
    h=hashlib.sha256(VERSION.encode())
    for k in SOURCES:
        f=P/k
        h.update(k.encode()+b'\0'+(f.read_bytes()if k.endswith('step')else f.read_text(encoding='utf-8-sig').encode()))
    return h.hexdigest()
def rows(file):
    with (P/(file+'.csv')).open(encoding='utf-8-sig',newline='')as f:return list(csv.reader(f))[1:]
def require(yes,field):
    if not yes:raise ValueError('Y11 样件表不完整或数据异常 '+field)
def scan(x,name):
    require(type(x)in (float,int)and 0.<=x<=10000. and math.isfinite(x),name)
    return float(x)
def command(commands):
    p=commands.add_parser('fit-tap',help='Q1-C Y11 首件冷态几何、封护及预裁余量')
    p.add_argument('--q26',action='store_true',help='采用 Q26.1 低位走线和预裁表')
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--design',action='store_true',help='读取名义尺寸和数模间距')
    group.add_argument('--batch',type=Path,metavar='JSON',help='代入实测上、下界')
    group.add_argument('--blank',type=Path,metavar='JSON',help='新建空白测量表')
def form(q26=False):
    def fields(s):return dict.fromkeys(s.split())
    return dict(version=pzero26.YCODE if q26 else VERSION,
        drawing_id=pzero26.tag(tag(),pzero26.YCODE)if q26 else tag(),job='',
        bounds=fields('uncertainty_mm path_error_mm fixed_error_mm crimp_axial_error_mm slot_axis_error_mm'),
        carrier=fields('slot_min slot_max pitch_min pin_min pin_max key_hole_min key_offset_max pin_height_min '
                       'pin_height_max lid_min screw_clearance_min screw_overhang_min screw_overhang_max'),
        routes=fields('single_min single_max pair_max power_max sleeve_to_M1_max inside_M1_max'),
        splices={p:fields('copper_sum_min_mm2 copper_sum_max_mm2 barrel_length_min barrel_length_max strip_min strip_max '
            'substrate_min substrate_max wrapped_min wrapped_max covered_min covered_max liner_each_min liner_each_max '
            'metal_tip_max')for p in 'HL'},
        extra_take_up_max_mm=fields('48-1 C01-A C01-B C01-S1'))
def run(a):
    q26=getattr(a,'q26',False)
    if a.blank:
        a.blank.parent.mkdir(parents=True,exist_ok=True)
        with a.blank.open('x',encoding='utf-8',newline='\n')as f:
            json.dump(form(q26),f,ensure_ascii=False,indent=2);f.write('\n')
        return dict(status='blank',file=str(a.blank))
    if a.batch:
        data=load(a.batch)
        require(type(data)is dict,'JSON')
        return screen(data,q26)
    return design(q26)
def design(q26=False):
    closest={}
    for name,col in [('Pairs',3),('Entry',3),('Shell',5)]:
        a=min(rows(name),key=lambda t:float(t[col]))
        closest[name]=dict(parts=a[:2],lower_mm=float(a[col]))
    info=form(q26)
    return dict(status='nominal_only',version=info['version'],drawing_id=info['drawing_id'],
        closest=closest,cradle=json.loads((P/'Cradle.json').read_text('utf-8')),
        free_mm=pzero26.remaining()if q26 else {k:min(float(t[11])for t in rows('Budget')if t[0]==k)for k in form()['extra_take_up_max_mm']},
        scope='数据来自已归档的模型。实物尺寸、压接、极性、绝缘、拉脱、支路总长及动态仍需实测。')
def screen(a,q26=False):
    original=form(q26)
    def validate(x,t,label):
        if type(t)is dict:
            require(type(x)is dict and x.keys()==t.keys(),label)
            for k,v in t.items():validate(x[k],v,label+'/'+k)
        elif t is None:scan(x,label)
        elif t:require(x==t,label)
        else:
            require(type(x)is str and 1<=len(x.strip())<=100 and x.upper().strip()not in ('DESIGN','NOMINAL'),label)
    validate(a,original,'Y11')
    findings=[]
    def expect(ok,where):
        if not ok:findings.append(where)
    # One absolute bound per linear dimension. Placement errors are additional
    # upper bounds (include measuring them). Copper areas use supplier limits.
    b=a['bounds'];e=b['uncertainty_mm'];c=a['carrier'];w=a['routes']
    require(all(x>0 for x in b.values()),'误差界需要正值')
    for d in (c,w,*a['splices'].values()):
        for k,v in d.items():
            k2=k.replace('_min','_max')
            if k2!=k and k2 in d:require(v<=d[k2],k+' > '+k2)
            if not k.endswith('mm2') and '_min'in k:require(v>e,k+' 下界')
    r=b['path_error_mm'];f=b['fixed_error_mm'];z=b['crimp_axial_error_mm']
    expect(c['slot_min']-e>0 and c['pitch_min']-e>c['slot_max']+e,'两槽没有隔筋余量')
    expect(c['pin_min']-e>=2.5 and c['key_hole_min']-c['pin_max']-2*e>2*(c['key_offset_max']+e),'定位柱直径或配合')
    expect(c['pin_height_max']+e<c['lid_min']-e,'定位柱超出压盖')
    expect(c['screw_clearance_min']-e>0,'螺栓装配间隙')
    expect(c['screw_overhang_min']-e>=1. and c['screw_overhang_max']+e<=2.5,'螺尾伸出试样范围')
    expect(w['single_min']-e>=.96 and w['single_max']+e<=1.44,'TF21 适用外径')
    for k,mm in [('single_max',1.20),('pair_max',2.60),('power_max',2.30)]:
        expect(w[k]>0 and w[k]+e<=mm+1.e-10,k+' 超过轨迹外径')
    expect(w['single_max']<=w['pair_max'] and w['pair_max']+e>=2*(w['single_min']-e),'线对与单芯外径矛盾')
    expect(w['sleeve_to_M1_max']>=80. and w['inside_M1_max']>0,'支线数据不完整')
    stub=7.+z+w['sleeve_to_M1_max']+w['inside_M1_max']+2*e
    expect(stub<300.,'M1 至收发器支线达到项目上限')
    margins={}
    for p,u in a['splices'].items():
        def test(ok,why):expect(ok,p+' '+why)
        test(.51<=u['copper_sum_min_mm2']<=u['copper_sum_max_mm2']<=1.50,'41975 合计铜截面')
        test(u['strip_min']-u['barrel_length_max']-2*e>=1.14 and
             u['strip_max']-u['barrel_length_min']+2*e<=2.16,'剥线相对长度，需线束厂另核工艺')
        test(u['metal_tip_max']>=u['barrel_length_min']*.5 and u['metal_tip_max']+e+z<=4.2,'金属中心到线头预算')
        test(u['substrate_min']-e>=1.60 and u['substrate_max']+e<=3.4,'TA42 全段底材外径')
        top=u['wrapped_max']+e
        test(u['wrapped_max']>u['substrate_max'] and top<=5.3+1.e-10,'含胶及凸起成品外径')
        test(u['covered_max']+e+2*z<=14. and u['covered_min']-e-2*z>=12.8,'轴向包络或支承覆盖不足')
        test(u['barrel_length_max']+2*e<u['covered_min'] and u['strip_max']+2*e<u['covered_min'],'压接区长于封护')
        test(c['pin_height_min']-e>top*.5+b['slot_axis_error_mm'],'反装先压到护套')
        clearance=(c['slot_min']-e-top)*.5-u['liner_each_max']-e-b['slot_axis_error_mm']
        test(clearance>=0,'衬层或偏差占满槽口')
        margins[p]=dict(radial_free_min_mm=round(clearance,5),radial_free_max_mm=round(
            (c['slot_max']+2*e-u['wrapped_min'])*.5-u['liner_each_min']+e+b['slot_axis_error_mm'],5))
    # Do not credit smaller OD. The measured displacement bound covers
    # both sides of a joint and the surrounding lines in P0 and P1.
    geo=design(q26);distances={};free={}
    for k,m in geo['closest'].items():
        debit=(f+r if k=='Shell'else 2*r)
        gap=m['lower_mm']-debit
        distances[k]=round(gap,6)
        expect(gap>0,k+' 剩余中心定位余量')
    for k,h in a['extra_take_up_max_mm'].items():
        free[k]=round(geo['free_mm'][k]-h-e-.001,5)
        expect(free[k]>=0,k+' 预裁不足')
    return dict(status='hold'if findings else'within_dimensional_screen',version=original['version'],
        drawing_id=a['drawing_id'],job=a['job'],slot=margins,stub_max_mm=round(stub,5),
        after_error_mm=distances,cut_free_mm=free,findings=findings,
        limits='仅几何及材料窗口。独立验证分叉端面、止移、压接截面和高度、拉脱、绝缘、极性、终端、设备协议及动态。无通电或投产许可。')
