"""Read-only 99 mm PCB fixture lookup. Standard library, no device or network APIs."""
import argparse
import csv
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE/'hardware').is_dir() else HERE.parent
SOURCE = ROOT/'hardware/Flip99/Access'
LOCK = '20127cd1222bbc854026a7e389d50a861454bb34aae75782d5acfb7555ef434a'
FACE = {'Top':'正面','Bottom':'背面','Both':'双面'}
MODE = {'Both':'双框','Low':'单底框'}
SCOPE = '仅离线定位。正面和背面都以所见左下角为原点，北端向上，单位 mm。工作面坐标不可直接用于贴片机。'
GUIDE = 'hardware/Flip99/A350-Flip99-Populate.pdf'
FIXTURE = 'hardware/Flip99/A350-Flip99.pdf'
SCALE = 'hardware/Flip99/A350-Flip99-Scale.pdf'


def key(s):
    return unicodedata.normalize('NFKC',s.strip()).upper()


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def read(file):
    with file.open(encoding='utf-8-sig',newline='')as src:
        return list(csv.DictReader(src,strict=True))


class Catalog:
    def __init__(self,name,source=SOURCE):
        self.label={'S2':'S2','FIO':'FIO','FIO1':'FIO'}.get(key(name))
        require(self.label in ('S2','FIO'),'板名用 S2 或 FIO1')
        source=Path(source)
        digest=(source/'Files.json').read_bytes().replace(b'\r\n',b'\n')
        require(sha256(digest).hexdigest()==LOCK,'工装版本与查询工具不符')
        files=json.loads(digest)
        for rel,expected in files.items():
            if rel.startswith(('FIO/','S2/')) and not rel.startswith(self.label+'/'):
                continue
            raw=(source/rel).read_bytes()
            if rel.endswith('.json'):
                raw=raw.replace(b'\r\n',b'\n')
            require(sha256(raw).hexdigest()==expected,'资料变动，请从已核对的工程恢复 '+rel)
        # Match both the index and its generating board release.
        board=json.loads((source/'Checks.json').read_bytes())['boards'][self.label]
        root=source.parents[2]
        for rel,expected in board['source'].items():
            f=root/rel
            require(f.is_file() and sha256(f.read_bytes()).hexdigest()==expected,'板资料不完整或已变动 '+rel)
        self.info=board
        self.components={r['位号']:r for r in read(source/'Index.csv') if r['板']==self.label}
        self.points={r['焊盘']:r for r in read(source/self.label/'Approach.csv')}
        self.through={r['焊盘']:r for r in read(source/'Through.csv') if r['板']==self.label}
        require(self.points.keys()==self.through.keys(),'逐脚页码与通孔表不符')
        self.contacts={}
        self.groups=defaultdict(list)
        self.by_net=defaultdict(list)
        for r in read(source/self.label/'Pads.csv'):
            ref,pin=r['位号'],r['针']
            tag=ref+'.'+pin if ref else pin
            require(tag not in self.contacts,'重复焊盘 '+tag)
            self.contacts[tag]=r
            self.groups[ref].append(tag)
            self.by_net[r['网络']].append(tag)
        info=board['checks']
        require((len(self.components),len(self.contacts),len(self.points))==
                (info['components'],info['solder_pads']+info['unassigned_openings'],info['through_pads']),
                '位号、焊盘或通孔总数不一致')
        for k in self.components:
            self.groups[k].sort(key=lambda s:int(s.split('.')[1]))
            require(self.groups[k][0]==k+'.1','缺 1 脚 '+k)

    def pad(self,k,face=None):
        r=self.contacts[k]
        ref=r['位号']
        comp=self.components.get(ref)
        x,y=float(r['正视X']),float(r['正视Y'])
        view=face or r['工作面']
        require(view in ('Top','Bottom') and r['铜面'] in (view,'Both'),k+' 在该面无焊盘')
        work=r['工作面']
        page=int(comp['图页']) if comp else None
        item=dict(pad=k,net=r['网络'],kind=r['类型'],land_face=r['铜面'],part_face=comp['装件面'] if comp else None,
                  face=view,x_mm=x if view=='Top' else round(99.-x,5),y_mm=y,top_x_mm=x,top_y_mm=y,
                  work_face=work,work_x_mm=float(r['工作面X']),work_y_mm=float(r['工作面Y']),
                  drill_mm=float(r['孔径']or 0),slot_mm=float(r['槽总长']or 0),
                  copper_mm=[float(r['铜宽']),float(r['铜高'])],fixture=r['状态'],
                  fixture_gap_mm=float(r['工装余量_mm']),dual_gap_mm=float(r['双框直上余量_mm']),
                  page=page,row=int(comp['行号']) if comp else None,part=comp['MPN'] if comp else None,
                  lcsc=comp['料号'] if comp else None)
        item['scale_page']=(2 if self.label=='S2' else 4)+(view=='Bottom')
        item['dual_tight']=item['dual_gap_mm']<.1
        if k in self.points:
            where=self.through[k]
            item['rear_card']=dict(map_page=int(where['背视图']),page=int(where['逐脚图']),
                                   column=where['列'],row=int(where['行']))
            p=self.points[k]
            item['rear_gauge']=dict(contact_mm=[float(p['触点背视X']),float(p['触点背视Y'])],
                azimuth_deg=float(p['朝手柄方位_deg']),tilt_deg=float(p['离垂直_deg']),ring_mm=float(p['触点边距_mm']),
                clearance_mm=float(p['空间余量_mm']),assumed_max_tail_mm=float(p['全部脚高上限']))
        return item

    def lookup(self,token='',near=None,face=None,net=None):
        d=dict(board=self.label,scope=SCOPE,guide=GUIDE,fixture_guide=FIXTURE,scale_guide=SCALE)
        count=int(bool(token.strip()))+int(near is not None)+int(net is not None)
        require(count<=1,'只能提供位号、网络、坐标中的一种')
        require(face in (None,'Top','Bottom') and (near is None or face is not None),
                '坐标查询请同时给出 --near X Y 和 --face front 或 back')
        require(not face or count==1,'请给出位号、网络或坐标')
        def selected(ids):
            rows=[self.pad(s,face) for s in ids if not face or self.contacts[s]['铜面'] in (face,'Both')]
            require(rows,'该面无对应焊盘')
            return rows
        if near is not None:
            require(len(near)==2,'提供 X、Y 两个坐标')
            x,y=near
            require(all(math.isfinite(u) and 0<=u<=99 for u in near),'坐标范围为 0 至 99')
            choices=[]
            for k,r in self.contacts.items():
                if r['铜面'] not in (face,'Both'):
                    continue
                u,v=float(r['正视X']),float(r['正视Y'])
                if face=='Bottom':
                    u=round(99.-u,5)
                choices.append((math.hypot(u-x,v-y),k))
            values=[dict(**self.pad(k,face),centre_distance_mm=round(dist,6)) for dist,k in sorted(choices)[:3]]
            return dict(**d,status='nearest_centres',requested_mm=[x,y],rows=values)
        if net is not None:
            hit=[n for n in self.by_net if key(n)==key(net)]
            require(len(hit)==1,'没有唯一匹配的网络 '+net)
            return dict(**d,status='net',net=hit[0],rows=selected(self.by_net[hit[0]]))
        k=key(token)
        if not k:
            return dict(**d,status='board',checks=self.info['checks'],clearance=self.info['clearance'])
        if k in self.components:
            return dict(**d,status='reference',component=self.components[k],rows=selected(self.groups[k]))
        require(k in self.contacts,'未知位号或针号 '+k)
        return dict(**d,status='pad',component=self.components.get(self.contacts[k]['位号']),rows=[self.pad(k,face)])


def summary(r):
    out=['F99  /  '+r['board']+'  '+r['scope']]
    if r['status']=='board':
        b=r['checks']
        out.append(f"{b['components']} 个元件，{b['solder_pads']} 焊盘，含 {b['through_pads']} 个通孔焊盘，"
                   f"{b['rear_smd_pads']} 个背面贴片焊盘。")
        blocked=r['clearance']['two_plate_vertical_blocked']
        if blocked:
            out.append('直上量规与上框冲突，优先单底框作业    '+'  '.join(blocked))
            out.append('J7.4 的双框余量仅 0.00468 mm，也先用单底框。')
        return '\n'.join(out)
    if r.get('component'):
        p=r['component']
        out.append(f"{p['位号']}  {p['参数']}  {p['MPN']}  {p['料号']}  {p['封装']}    从{FACE[p['装件面']]}放件")
        if p['原图提示']:
            out.append(p['原图提示'])
    if r['status']=='nearest_centres':
        out.append('按该面中心距离列最近三个位置，无自动吸附。请核对实物位号、1 脚和方位。')
    for v in r['rows']:
        a=f"  {v['pad']}  {v['net']}    {FACE[v['face']]} ({v['x_mm']:g}, {v['y_mm']:g})"
        if 'centre_distance_mm' in v:
            a+=f"  距中心 {v['centre_distance_mm']:g}"
        if v['work_face']!=v['face']:
            a+=f"    核线面在{FACE[v['work_face']]} ({v['work_x_mm']:g}, {v['work_y_mm']:g})"
        if v['drill_mm']:
            a+=f"    孔径 {v['drill_mm']:g}"
            if v['slot_mm']:
                a+=f"  槽长 {v['slot_mm']:g}"
        if v['page']:
            a+=f"    AP{v['page']:02d} 第 {v['row']} 行"
        else:
            a+='    工程散点，无元件位号'
        if v.get('rear_card'):
            c=v['rear_card']
            a+=f"    F99 {c['page']}  {c['column']}列 {c['row']} 行"
        if v['dual_tight']:
            a+='    先用单底框'
        out.append(a)
    if any('rear_gauge' in v for v in r['rows']):
        out.append('坐标是孔或槽的中心。JSON 中的焊环触点仅用于理想量规检查。')
        for n in sorted({v['rear_card']['page'] for v in r['rows'] if 'rear_card' in v}):
            out.append(FIXTURE+'#page='+str(n))
    if r.get('component'):
        out.append(GUIDE+'#page='+r['component']['图页'])
    return '\n'.join(out)


def fields(p):
    p.add_argument('board',help='S2 或 FIO1')
    p.add_argument('ref',nargs='?',default='',help='位号或焊盘，例如 J6.13')
    p.add_argument('--near',nargs=2,type=float,metavar=('X','Y'),help='从该面左下角量起，按中心距离列三个候选')
    p.add_argument('--face',choices=('front','back'),help='按所见面筛选和显示，北向上。查坐标时必填')
    p.add_argument('--net',help='查同一网络上的焊盘')
    p.add_argument('--json',action='store_true')


def command(sub):
    fields(sub.add_parser('pad',help='查 S2 和 FIO1 的装件面、翻面坐标、焊盘和图页'))


def execute(a):
    try:
        d=Catalog(a.board).lookup(a.ref,a.near,{None:None,'front':'Top','back':'Bottom'}[a.face],a.net)
        print(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False) if a.json else summary(d))
        return 0
    except (ValueError,KeyError,OSError,csv.Error,ArithmeticError)as exc:
        if a.json:
            print(json.dumps(dict(status='error',error=str(exc)),ensure_ascii=False),file=sys.stderr)
        else:
            print('pad | '+str(exc),file=sys.stderr)
        return 2


if __name__=='__main__':
    p=argparse.ArgumentParser(description=SCOPE)
    fields(p)
    sys.exit(execute(p.parse_args()))
