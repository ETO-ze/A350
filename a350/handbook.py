"""Find a printed A350 C6 workshop page without network or third-party modules.

The same file runs at the root of the portable Bench archive.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,re,sys,unicodedata
AT=Path(__file__).resolve().parent
ROOT=AT if (AT/'assembly/Drive/Bench').is_dir()else AT.parent
KIT=Path('assembly/Drive/Bench')
PACK='A350-C6-Bench.pdf'
GROUPS={'op':'工序','bag':'料袋','bolt':'螺钉','part':'加工件','pin':'端点或线号',
        'step':'装配实体','page':'分册页','book':'整册页','sku':'采购号'}
HELP='C6 / Drive 01    断能试配、逐点核线和询价。试配记录另填，未确认锁止与防护前不得上电或带载。'
def check(ok,why):
    if not ok:raise ValueError('C6 | '+why)
def norm(a):
    s=unicodedata.normalize('NFKC',a.strip()).upper()
    return s.replace('‐','-').replace('‑','-').replace('–','-').replace('−','-')
def sha(f):
    h=hashlib.sha256()
    with Path(f).open('rb')as fp:
        for block in iter(lambda:fp.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def verify_all(base):
    base=Path(base).resolve()
    path=base/'SHA256SUMS.txt'
    check(path.is_file(),'整包校验请在解压的离线包中使用')
    names=set()
    for line in path.read_text('utf8').splitlines():
        key,_,name=line.partition('  ')
        check(re.fullmatch('[0-9a-f]{64}',key)and name and name not in names,'文件清单格式不符')
        f=(base/name).resolve()
        check(base in f.parents and f.is_file(),name+' 缺失或不在离线包内')
        check(sha(f)==key,name+' 内容有变化')
        names.add(name)
    check({PACK,'bench.py',(KIT/'Finder.json.gz').as_posix()}<=names,'文件清单不全')
    return {'说明':'离线包所列文件与随包校验值一致。新增文件不计入。','文件数':len(names)}
class Desk:
    def __init__(self,base=ROOT):
        base=Path(base)
        catalog=base/KIT
        self.stats=json.loads((catalog/'Finder.json').read_bytes())
        self.docs=json.loads((catalog/'Checks.json').read_bytes())
        check(self.stats['manual_sha256']==self.docs['sha256'],'装配册与索引不是同一版')
        raw=(catalog/'Finder.json.gz').read_bytes()
        check(hashlib.sha256(raw).hexdigest()==self.stats['records_sha256'],'查询索引损坏')
        self.db=json.loads(gzip.decompress(raw))
        self.keys=self.db['keys'];self.data=self.db['objects']
        self.pages=self.db['pages']
        check(len(self.pages)==580 and len(self.keys)==self.stats['keys'],'页号或编号缺失')
        self.pdf=base/PACK
        if not self.pdf.is_file():self.pdf=base/'build/release/Bench'/PACK
        if self.pdf.is_file():
            check(self.pdf.stat().st_size==self.docs['bytes'],'手册字节数不符，请执行 --verify')
    def find(self,want=None,role=None):
        if want is None:
            check(role is None,'请给出编号')
            return {'用途':HELP,'页数':len(self.pages),'查询号':len(self.keys),'类别':GROUPS,
                    '样例':['X41.01','CP02-7','K26.02','S086','O39','04/C88','B580','A62Q','ACT-RS03']}
        s=norm(want)
        if s.startswith('A350/'):
            check(want.strip()in self.db['labels'],'袋签配置、版号、料号或数量不符')
            s=self.db['labels'][want.strip()]
        if s.startswith('OP-'):
            check(role in (None,'op'),'工序前缀和类别不符')
            s=s[3:];role='op'
        if re.fullmatch(r'B\d{3}',s)and 1<=int(s[1:])<=580:
            loc='b'+str(int(s[1:]))
            choices=[loc]+self.keys.get(s,[])
        else:choices=self.keys.get(s,[])
        ans=[]
        for ref in choices:
            if ref.startswith('b'):
                k=int(ref[1:]);tag='book';t=self.pages[str(k)]
                text=t[0]+' '+t[1];brief=t[2];refs=[k]
            else:tag,text,brief,refs=self.data[int(ref)]
            if role and tag!=role:continue
            pages=[{'B':j,'图号':self.pages[str(j)][0],'名称':self.pages[str(j)][1],
                '位置':PACK+'#page='+str(j)}for j in refs]
            ans.append({'类别':tag,'名称':text,'说明':brief,'页':pages})
        check(ans,'没有精确命中，试用 X41.01、S086、H-D1-2、A62Q 或 B580')
        return {'用途':HELP,'编号':s,'结果':ans}
def summary(data):
    if '结果'not in data:return json.dumps(data,ensure_ascii=False,indent=2)
    t=[data['用途'],data['编号']+'    /    '+str(len(data['结果']))+' 组']
    for r in data['结果']:
        t.append('['+GROUPS[r['类别']]+']  '+r['名称'])
        if r['说明']:t.append('  '+r['说明'].replace('\n','\n  '))
        for p in r['页']:t.append(f"  B{p['B']:03}    {p['图号']:<9} {p['名称']}")
    return '\n'.join(t)
def opts(p):
    p.add_argument('key',nargs='?',help='例 X41.01、H-D1-2、K03、O39、S086、B186')
    p.add_argument('--kind',choices=tuple(GROUPS),help='只保留选定类别')
    p.add_argument('--verify',action='store_true',help='在解压后的离线包里核对随包文件')
    p.add_argument('--json',action='store_true',help='输出 JSON 数据')
def command(cmd):
    opts(cmd.add_parser('bench',help='用线号、零件、袋号或工序查 580 页工位册'))
def run(a):
    if a.verify:
        check(a.key is None and not a.kind,'整包校验时不带其他查询条件')
        return verify_all(ROOT)
    return Desk().find(a.key,a.kind)
def main():
    p=argparse.ArgumentParser(description=HELP)
    opts(p);a=p.parse_args()
    try:
        data=run(a)
        print(json.dumps(data,ensure_ascii=False,indent=2)if a.json else summary(data))
    except (KeyError,ValueError,OSError)as exc:
        print(str(exc),file=sys.stderr);return 2
    return 0
if __name__=='__main__':sys.exit(main())
