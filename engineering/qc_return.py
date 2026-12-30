"""Offline intake of supplier return data. Never authorises purchase or use.

Run in an isolated local working folder on files received from a trusted
supplier. No PDFs are displayed or included in the repository. The PDF
check resolves page references, it cannot verify page content or signatures.
"""
from pathlib import Path
import csv,json,re,argparse,sys
from decimal import Decimal,InvalidOperation
from dataclasses import dataclass,field
from .qc_request import NAMES,RF,HEAD,fields,sha,write,read

@dataclass
class Report:
    issues:list=field(default_factory=list)
    files:dict=field(default_factory=dict)
    checks:list=field(default_factory=list)
    fit:list=field(default_factory=list)
    overlaps:list=field(default_factory=list)
    probes:list=field(default_factory=list)
    pairs:int=0
    narrow:int=0
    customer:int=0
    received:int=0
    def add(self,tag,key,msg):
        self.issues.append([tag,key,msg])
    def record(self,p):
        self.files[p.name]={'bytes':p.stat().st_size,'sha256':sha(p)}
    def summary(self):
        return dict(status='HOLD'if self.issues else'MANUAL_REVIEW',order=False,motion=False,
            scope='Q1-C 几何和填表预检。未读懂、认证或批准供应商文件。非连续退离、气密、锁合、电气或强度验证。',
            fields=len(self.checks),issues=len(self.issues),attachments=self.files,
            customer_solids=self.customer,returned_solids=self.received,
            broad_pairs=self.pairs,boolean_pairs=self.narrow,intersections=len(self.overlaps),
            max_ignored_common_mm3=.001,withdrawal_mm=[0,.5,2,5,10,16])
    def output(self,out):
        out=Path(out)
        out.mkdir(parents=True,exist_ok=False)
        write(out/'Issues.csv',['类别','项目','原因'],self.issues)
        write(out/'Fields.csv',['ID','结果','页码已解析'],self.checks)
        write(out/'Bodies.csv','group solid Xmin Ymin Zmin Xmax Ymax Zmax mm3'.split(),self.fit)
        write(out/'Common.csv','position part_a part_b mm3'.split(),self.overlaps)
        write(out/'Witness.csv','group test observed_mm3 min_mm3'.split(),self.probes)
        (out/'Result.json').write_text(json.dumps(self.summary(),ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def local(root,name):
    if not name or name in ('.','..')or re.search(r'[<>:/\\|?*"\x00-\x1f]',name):
        raise ValueError('必须是本目录文件名')
    p=root/name
    if p.is_symlink() or not p.is_file() or p.resolve().parent!=root.resolve() or p.stat().st_size==0:
        raise ValueError('缺少非空本地文件或不是普通文件')
    return p

def number(v):
    if len(v)>32 or not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)',v,re.ASCII):
        raise ValueError('请填有限的十进制数，使用小数点，不写单位')
    return Decimal(v)

def page(p):
    import fitz
    with fitz.open(str(p),filetype='pdf')as doc:
        if not doc.is_pdf or doc.needs_pass or doc.page_count<1:
            raise ValueError('依据文件不是可读 PDF')
        return doc.page_count

def intake(root,r,*,schema=None):
    try:
        form=local(root,'Return.csv')
        r.record(form)
        lines=read(form)
    except (ValueError,OSError,csv.Error):
        r.add('FORM','Return','缺少或无法读取 UTF-8 的 Return.csv');return
    if not lines or lines[0]!=HEAD:
        r.add('FORM','Return','列名或列序与模板不同');return
    partial={};index={f.key:f for f in (fields() if schema is None else schema)}
    for i,line in enumerate(lines[1:],2):
        if len(line)!=len(HEAD)or line[0]not in index:
            r.add('FORM',str(i),'列数不符或 ID 未知');continue
        key=line[0]
        if key in partial:r.add('FORM',key,'重复行');continue
        if index[key].fixed()!=line[:6]:
            r.add('FORM',key,'客户设计输入列被改变');continue
        partial[key]=[v.strip()for v in line[6:]]
    cache={};vals={}
    for key,f in index.items():
        n=len(r.issues);ok=0
        if key not in partial:
            r.add('FORM',key,'缺少项目')
        else:
            v,a,b,pdf,p,remark=partial[key]
            try:
                if f.kind!='三值'and (a or b):raise ValueError('此项不用填上下限')
                if f.kind=='三值':
                    x,lo,hi=map(number,(v,a,b))
                    if not lo<=x<=hi:raise ValueError('名义值应在保证区间内')
                    if key not in ('S7X','S7Y','S7Z','S8X','S8Y','S8Z','EMX','EMY','EMZ','ETX','ETY','ETZ')and lo<=0:
                        raise ValueError('长度下界应为正数')
                    vals[key]=x,lo,hi
                    if x!=Decimal(f.target):
                        r.add('REFIT',key,'与试排的名义值不同，按来料重算')
                    if key=='STEM'and hi>=16:r.add('TRAVEL',key,'超出当前 16 mm 退离条件')
                    if key=='PIN'and hi>=4:r.add('REFIT',key,'定位销可能触底')
                    if key=='M4'and 25-lo>7:r.add('REFIT',key,'M4×25 名义螺长减夹持下界超过 7')
                    if key=='M5'and lo<8:r.add('REFIT',key,'M5 有效牙深下界不够，须重新实配螺长')
                    if key=='SQD'and hi>12:r.add('REFIT',key,'重做 Q63 和夹紧试验')
                    if key=='SQL'and hi>48:r.add('REFIT',key,'复查对插位置、夹口和自由线长')
                elif f.kind=='数值':
                    x=number(v)
                    if x<=0:raise ValueError('质量应为正数')
                    if x>Decimal(f.target):r.add('LOAD',key,'超初始质量预算，须重新核算')
                elif f.kind=='确认':
                    if v not in ('Y','N'):raise ValueError('请用 Y 或 N 回复')
                    if v=='N':r.add('REFIT',key,'存在不能满足的要求，需改设计')
                elif f.kind=='文字':
                    if v.upper()in ('Y','N','NA','N/A','TBD','NONE','-','无','待定','待确认')or len(v)<2:
                        raise ValueError('缺少实质文字说明')
                    if key=='CODE'and not re.fullmatch(r'9120-011M-000-000-SQ-[0-9A-Za-z-]+',v):
                        r.add('REFIT',key,'回填完整 SQ 主盘型号或按替代型复核')
                    elif key=='CODE'and v.upper().endswith(('YYYY','XXXX','TBD')):
                        raise ValueError('请填写原厂分配的版本')
            except (ValueError,InvalidOperation)as e:
                r.add('VALUE',key,str(e))
            try:
                doc=local(root,pdf)
                if doc.suffix.lower()!='.pdf' or not re.fullmatch('[1-9][0-9]{0,5}',p):
                    raise ValueError
                if pdf not in cache:
                    cache[pdf]=page(doc)
                    r.record(doc)
                if int(p)>cache[pdf]:raise ValueError
                ok=1
            except (ValueError,OSError,RuntimeError):
                r.add('PDF',key,'请给出同目录中可读 PDF 和有效物理页码，以 1 起算')
        r.checks.append([key,'待处理'if n!=len(r.issues)else'已填',ok])
    if {'SIP','MAIN','SEAM'}<=set(vals):
        x=vals['SIP'];y=vals['MAIN'];z=vals['SEAM']
        if x[0]+y[0]!=z[0] or x[1]+y[1]>z[2] or x[2]+y[2]<z[1]:
            r.add('CHAIN','SEAM','SIP、主盘及总高名义值不相加或保证区间不相交')

    return vals

def check(root):
    root=Path(root).resolve()
    r=Report()
    intake(root,r)
    sources={}
    for key in NAMES:
        try:
            src=local(root,key+'.step')
            r.record(src);sources[key]=src
        except (ValueError,OSError):r.add('STEP',key,'缺少非空 STEP 文件')
    if len(sources)==len(NAMES):
        try:
            from .qc_solid import inspect
            inspect(sources,r)
        except Exception as e:
            r.add('CAD','STEP','模型检查未完成，详见本机输出。'+type(e).__name__)
            print(str(e),file=sys.stderr)
    return r
def main():
    ap=argparse.ArgumentParser(description='快换接口回件检查。新建输出目录，永不写入原件。')
    ap.add_argument('folder',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    if not a.folder.is_dir():ap.error('未找到回件目录')
    if a.out.exists():ap.error('请指定新目录，不覆盖旧结果')
    if a.out.resolve().is_relative_to(a.folder.resolve()):ap.error('结果请另存至来件目录以外')
    r=check(a.folder)
    r.output(a.out)
    print(json.dumps(r.summary(),ensure_ascii=False,indent=2))
    sys.exit(2 if r.issues else 0)
if __name__=='__main__':main()
