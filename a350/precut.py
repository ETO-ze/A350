"""Drive 01 first-off loom. Only plan continuous loose stock, never output final trim.

No IO to controllers or cutting machines. Also runs standalone in the Trial kit.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE / 'assembly/Drive').is_dir() else HERE.parent
BASE = ROOT / 'assembly/Drive'
TRIAL = BASE / 'Trial'
# Lengths are millimetres. Extra handling tails are optional shop assumptions,
# per end, taken from the existing scrap budget. They never extend the drawing.
TAILS = {'LINE-18': 25, 'LINE-21': 25, 'LINE-22': 50, 'LINE-24': 50, 'LINE-25': 50}
FIXED = {'EM', 'SL7', 'SL8', 'CAM-USB', 'LDR-24', 'D1', 'D2'}
SIDES = {'ET', 'DSC', 'DSO'}
SCHEMA = 'C6-Drive01-F1'
REELS = ('版次', 'LINE', '物料', '卷号', '实测整段_mm', '两端废段合计_mm', '另留试件等_mm', '每件损耗上界_mm')
FIT = ('版次', '下料号', '线号', 'LINE', '件号', '试配样号', '实量基准含端部_mm',
       '正向运动增量_mm', '单侧总上差_mm', '实有毛坯_mm')
SCOPE = '仅供断能首件试配，单位 mm。两端试配段不增加装机长度。无定尺、剥线或加工指令。'


def require(ok, why):
    if not ok:
        raise ValueError('F1 | ' + why)


def norm(k):
    return unicodedata.normalize('NFKC', k.strip()).upper().replace('‐', '-').replace('‑', '-').replace('–', '-').replace('−', '-')


def table(path, names=()):
    with Path(path).open('r', encoding='utf-8-sig', newline='') as fp:
        reader = csv.DictReader(fp, strict=True)
        headers = reader.fieldnames or []
        require(len(set(headers)) == len(headers) and (not names or tuple(headers) == names),
                f'{Path(path).name} 表头或版本不符')
        rows = list(reader)
    require(0 < len(rows) <= 1000, f'{Path(path).name} 无记录或行数过多')
    for i, r in enumerate(rows, 2):
        require(None not in r and None not in r.values(), f'{Path(path).name} 第 {i} 行列数不符')
        if names:
            require(r['版次'] == SCHEMA, f'第 {i} 行版次不符')
    return rows


def index(rows, field):
    out = {r[field]: r for r in rows}
    require('' not in out and len(out) == len(rows), field + ' 重复或缺失')
    return out


def ident(value, field):
    require(bool(re.fullmatch(r'[\w][\w./-]{0,59}', value)), '缺失或无效的' + field)
    return norm(value)


def number(r, field, *, zero=False, whole=False):
    v = r[field]
    valid = r'[0-9]{1,7}' if whole else r'[0-9]{1,7}(?:\.[0-9]{1,4})?'
    require(bool(re.fullmatch(valid, v)), f'{field} 缺失或格式不符，卷料用整数，实样至多 4 位小数')
    n = int(v) if whole else Decimal(v)
    require(n > 0 or zero, field + ' 必须大于 0')
    return n


def item_id(code, line):
    if code.startswith('48-'):
        return code + {'LINE-24': '/R', 'LINE-25': '/B'}[line]
    return code


def to_mm(v):
    return float(round(v, 4))


class Kit:
    def __init__(self, root=ROOT):
        self.base = Path(root) / 'assembly/Drive'
        self.files = {}
        self.items, self.checks, self.keep = {}, {}, {}
        self.bundles = defaultdict(list)
        self.stock = index(self.read('Stock'), '行')
        self.cuts = index(self.read('Cut'), '下料号')
        self.kit = index(self.read('Pins/Cut'), '下料号')
        self.lines = index(self.read('Lines'), '线号')
        self.budget = self.read('Budget')
        self.wrist = index(self.read('Uncut'), '线名')
        self.trim = index(self.read('../../wiring/Wrist/Trim'), '线名')
        require(len(self.cuts) == 140 and self.cuts.keys() == self.kit.keys()
                and len(self.lines) == 273 and len(self.budget) == 32, 'Drive 01 表格版本不一致')
        require(set(self.stock) == {f'LINE-{n:02d}' for n in range(1, 26)}, '备料行不全')
        self.build()
        self.ref = self.identity()

    def identity(self):
        cards = ''.join(name + '\n' + self.files[name] + '\n' for name in sorted(self.files))
        return hashlib.sha256(cards.encode()).hexdigest()

    def read(self, name):
        p = (self.base / (name + '.csv')).resolve()
        data = p.read_bytes().replace(b'\r\n', b'\n')
        self.files[p.relative_to(self.base.parent.parent.resolve()).as_posix()] = hashlib.sha256(data).hexdigest()
        return table(p)

    def detail(self, k, lines, sources):
        c = self.cuts[k]
        out = []
        for n in lines:
            z = self.lines[n]
            col = z['规格或延长芯色']
            if c['依据'] == 'Budget':
                if k.startswith('48-'):
                    source = sources[n]
                    sign = {'18 AWG 红': '+', '18 AWG 黑': '-'}[col]
                    require(z['B端'].endswith('VBAT+' if sign == '+' else '.GND'), n + ' 电源极性冲突')
                else:
                    sign = {'白': 'H', '蓝': 'L'}[col[-1]]
                    source = sources[k + '/' + sign]
                    require(sign in z['B端'] and col.startswith('26' if k == 'C01-S2' else '24'),
                            n + ' 配对端点或线规冲突')
                need = Decimal(source['需量_mm'])
                bend = Decimal(source['修形_mm'])
                delta = Decimal(source['运动增加含余量_mm'])
                require(source['下料号'] == k and source['新毛坯_mm'] == c['每根或每对毛坯_mm']
                        and source['维修预留_mm'] == c['维修预留_mm'], '分段预算不符 ' + k)
                used = sum(Decimal(a) for a in list(source.values())[3:11])
                require(abs(need - used) < Decimal('0.001'), n + ' 分段求和不符')
            elif c['依据'] == 'Uncut':
                source = self.wrist[k]
                t = self.trim[k]
                need = Decimal(source['修正总需_mm'])
                bend = Decimal(t['修形'])
                delta = Decimal(source['复算正偏置_mm'])
                sign = '管' if n == k else '成品'
                require(source['保留料长_mm'] == c['每根或每对毛坯_mm']
                        and t['原预留'] == c['维修预留_mm'] and
                        abs(need - Decimal(t['计算长度']) - Decimal(source['追加预算_mm'])) < Decimal('0.001'),
                        '腕部预算不符 ' + k)
            else:
                continue
            service = int(c['维修预留_mm'])
            require(0 < need <= int(c['每根或每对毛坯_mm']), '原料长不足 ' + k)
            out.append(dict(wire=n, sign=sign, start=z['A端'], end=z['B端'], spec=col,
                            reference_mm=to_mm(need - service - bend - delta),
                            motion_mm=to_mm(delta), shape_mm=to_mm(bend),
                            service_mm=service, need_mm=to_mm(need)))
        return out

    def build(self):
        sources = {r['线名'] + ('/' + r['极性'] if r['极性'] else ''): r for r in self.budget}
        require(len(sources) == 32, '芯线预算重号')
        for k, p in self.kit.items():
            c = self.cuts[k]
            lines = p['连接号'].split()
            ids = p['LINE'].split()
            require(c['形式'] == p['形式'] and c['每根或每对毛坯_mm'] == p['长度_mm']
                    and p['维修预留已计_mm'] == c['维修预留_mm'], k + ' 版本或预留不符')
            require(len(set(lines)) == len(lines) > 0 and all(self.lines[j]['备料键'] == k
                    and self.lines[j]['按键查长度_mm'] == ('现场' if p['领用'] == '护套 1'
                         and self.lines[j]['域'] == 'PE' else p['长度_mm']) for j in lines), k + ' 对应连接号不符')
            if not ids:
                expect = '成品 1' if k in FIXED else '尾线 1' if k in SIDES else '插头内' if k == 'ET2' else '?'
                require(p['领用'] == expect, k + ' 禁止混用卷料和成品')
                self.keep[k] = dict(code=k, type=expect, length=p['长度_mm'], wires=lines,
                                    start=c['起点'], end=c['终点'], note=c['备注'],
                                    cut_page='P' + p['下料页'], wire_pages=p['对应连接页'])
                continue
            require(p['形式'] == '毛坯' and len(ids) == (2 if k.startswith('48-') else 1), k + ' 件数不符')
            if k.startswith('48-'):
                require(ids == ['LINE-24', 'LINE-25'] and len(lines) == 2, k + ' 红黑缺件')
            if c['依据'] == 'Budget' and not k.startswith('48-'):
                require(len(lines) == 2 and ids == [('LINE-18' if k == 'C01-S2' else 'LINE-21')],
                        k + ' 双绞对料号或件数错误')
            for m in ids:
                used = lines if len(ids) == 1 else [n for n in lines if self.lines[n]['规格或延长芯色'][-1] == self.stock[m]['物料'][-1]]
                require(len(used) == 1 or (len(ids) == 1 and len(used) in (2, 3)), '按卷拆分失败 ' + k)
                row = item_id(k, m)
                detail = self.detail(k, used, sources)
                if len(detail) == 2:
                    require({r['sign'] for r in detail} == {'H', 'L'}, '双绞对缺芯 ' + k)
                nominal = int(p['长度_mm'])
                tail = TAILS[m] if detail else 0
                a = dict(item=row, code=k, line=m, material=self.stock[m]['物料'],
                         refs=used, start=c['起点'], end=c['终点'], nominal_mm=nominal,
                         service_mm=int(c['维修预留_mm']), tail_each_mm=tail, first_mm=nominal + 2 * tail,
                         cut_page='P' + p['下料页'], wire_pages=p['对应连接页'],
                         note=c['备注'], detail=detail)
                require(row not in self.items, '重复领用 ' + row)
                self.items[row] = a
                self.bundles[m].append(row)
                for z in detail:
                    require(z['wire'] not in self.checks, '实样线号重复')
                    self.checks[z['wire']] = (a, z)
        require(set(self.keep) == FIXED | SIDES | {'ET2'} and len(self.items) == 135
                and len(self.checks) == 37 and len({a['code'] for a, _ in self.checks.values()}) == 21,
                'Drive 01 实物计数不符')
        for m, r in self.stock.items():
            which = [self.items[t] for t in self.bundles[m]]
            require([a['code'] for a in which] == r['对应下料'].split()
                    and len(which) == int(r['件数']) and
                    sum(a['nominal_mm'] for a in which) == int(r['本整机需求_mm']), m + ' 料单求和或顺序不符')

    def motor(self, axis):
        """Join the last loose ends to MT4, using the delivered IPC-D-356 netlist."""
        root = self.base.parent.parent / 'hardware/MT4'
        loom, ipc = root / 'Test/Terminals.csv', root / 'Fabrication/A350-MT4.ipc'
        for file, value in ((loom, '70a6a8ced0f6c6d4a500a89abc153ba632d961108d08785cd2f5b960a26925f3'),
                            (ipc, '772f1c812a63b02d6710cdb5ce0f62e12b786108479bf72ac9a761f6afd6adea')):
            require(hashlib.sha256(file.read_bytes()).hexdigest() == value, file.name + ' 已变动，请复核工装版本')
        require(type(axis) is int and 1 <= axis <= 6, '轴号应为 M1 至 M6')
        target = 'M' + str(axis)
        model = ['RS00', 'RS03', 'RS06', 'RS00', 'RS00', 'RS05'][axis-1]
        pattern = r'^3[12]7(\S+)\s+([JX]\d+)\s*-(\d+) '
        nets = {}
        for row in ipc.read_text(encoding='utf-8-sig').splitlines():
            z = re.match(pattern, row)
            if z:
                net, con, pad = z.groups()
                key = con + '.' + pad
                require(key not in nets, 'MT4 重复焊盘 ' + key)
                nets[key] = net
        require(len(nets) == 18 and nets['J3.3'] == nets['J3.4'] == 'N/C', 'MT4 固定耳位置异常')
        entries = [u for u in table(loom) if u['MT4_label'].startswith(target + '/')]
        require(len(entries) == 4, '缺少端点 ' + target)
        output = []
        for i, r in enumerate(entries):
            path = r['source_segments'].split()
            wire = path[-1]
            part, last = self.checks[wire]
            pad, port = r['contact'], r['MT4_label'].split('/')[1]
            pin = ['VBAT+', 'GND', 'H', 'L'][i]
            group = 'B' if axis == 2 else 'A'
            net = group + '_' + ['POS', 'NEG', 'H', 'L'][i]
            require(nets[pad] == nets[port] == net and r['loom_end'] == last['end']
                    and last['end'].endswith('.' + pin) and self.lines[path[0]]['A端'] == r['cabinet'],
                    wire + ' 起终点、测孔或网表不一致')
            for left, right in zip(path, path[1:]):
                require(self.lines[left]['B端'].split('.')[0] == self.lines[right]['A端'].split('.')[0],
                        '分接点中断 ' + right)
            if axis == 2:
                motor = ['右', '左', '左', '右'][i]
                mate = ['左', '右', '右', '左'][i]
                port_name = '电源' if i < 2 else '信号'
            else:
                motor = ['大脚左', '大脚右', '右下', '右上'][i]
                mate = ['大脚右', '大脚左', '左下', '左上'][i]
                port_name = '组合'
            output.append(dict(pin=pin, socket=port_name, motor_face=motor, cable_face=mate,
                              test_pad=pad, test_point=port, ipc=net, wire=wire, source=last['start'],
                              end=last['end'], cabinet=r['cabinet'], segments=path, item=part['item'],
                              material=part['line'], card=part['cut_page'], nominal_mm=part['nominal_mm'],
                              first_mm=part['first_mm']))
        return dict(status='pin_lookup', axis=target, model=model, rows=output,
                    orientation='电源按电机座斜边向左，信号按主键向上，两个接口分开核对' if axis == 2
                    else '电机座与线端插合面都保持定位槽朝下',
                    note='只查已完全脱离设备和电源的无源样束。J 和 X 是 MT4 标记，实物端子以订购件和通断实测核对。')

    def select(self, raw):
        k = norm(raw)
        if re.fullmatch(r'M[1-6]', k):
            return self.motor(int(k[1]))
        if k in self.keep:
            return {'status': 'separate', 'part': self.keep[k]}
        if k in self.stock:
            return {'status': 'estimate', 'reels': [self.plan(k)]}
        if not k:
            return {'status': 'estimate', 'reels': [self.plan(m) for m in self.stock]}
        hit = [a for a in self.items.values() if k in (a['item'], a['code'], *a['refs'])]
        require(hit, f'没有找到 {k}，输入如 C02-B、CN-13、48-5、LINE-21')
        return {'status': 'lookup', 'items': hit}

    def plan(self, m, actual=None):
        which = [self.items[t] for t in self.bundles[m]]
        r = self.stock[m]
        nominal = sum(x['nominal_mm'] for x in which)
        first = sum(x['first_mm'] for x in which)
        buy = int(Decimal(r['含损耗备料_m']) * 1000)
        d = dict(line=m, material=r['物料'], pieces=len(which), nominal_mm=nominal, first_mm=first,
                 tail_total_mm=first-nominal, buy_mm=buy, budget_left_mm=buy-first)
        if actual is None:
            rolls = [dict(reel='账面整卷', length_mm=buy, scrap_mm=0, reserved_mm=0, loss_mm=0, usable_mm=buy)]
        else:
            rolls = sorted(actual, key=lambda x: x['reel'])
        pieces = sorted(which, key=lambda x: (-x['first_mm'], x['item']))
        result, why = distribute(pieces, rolls)
        d['state'] = why
        d['reels'] = []
        for i, reel in enumerate(rolls):
            seq = []
            for n, j in enumerate(result or ()):
                if j == i:
                    part = pieces[n]
                    seq.append(dict(item=part['item'], first_mm=part['first_mm']))
            taken = sum(x['first_mm'] + reel['loss_mm'] for x in seq)
            d['reels'].append(dict(**reel, allocated=seq,
                                    left_mm=reel['usable_mm'] - taken if result else None))
        d['usable_total_mm'] = sum(x['usable_mm'] for x in rolls)
        d['min_shortfall_mm'] = max(0, first + len(pieces)*min(x['loss_mm'] for x in rolls) - d['usable_total_mm'])
        return d

    def reels(self, rows):
        ids = set()
        by = defaultdict(list)
        for r in rows:
            m = r['LINE']
            require(m in self.stock and self.stock[m]['物料'] == r['物料'], m + ' 物料不匹配')
            if all(r[k] == '' for k in REELS[3:]):
                continue
            label = ident(r['卷号'], '卷号')
            require(label not in ids, '卷号重复 ' + label)
            ids.add(label)
            raw, scrap, reserved, loss = [number(r, v, zero=v != REELS[4], whole=True) for v in REELS[4:]]
            require(raw > scrap + reserved, label + ' 没有连续可用段')
            by[m].append(dict(reel=label, length_mm=raw, scrap_mm=scrap, reserved_mm=reserved,
                              loss_mm=loss, usable_mm=raw - scrap - reserved))
        require(by and all(len(ls) <= 64 for ls in by.values()), '每行物料可核 1 至 64 个连续段')
        keys = {'LINE-24', 'LINE-25'}
        require(not set(by) & keys or keys <= set(by), '关节红黑卷请同时填报')
        out = [self.plan(m, by[m]) for m in sorted(by)]
        return {'status': 'hold' if any(p['state'] != 'mapped' for p in out) else 'stock_only',
                'reported_lines': len(out), 'unreported_lines': sorted(set(self.stock)-set(by)),
                'reels': out}

    def measure(self, rows):
        by = defaultdict(list)
        seen, serials = set(), {}
        for r in rows:
            wire = r['线号']
            require(wire in self.checks and wire not in seen, '实测线号重复或不在首件表 ' + wire)
            a, z = self.checks[wire]
            k = a['code']
            require((r['下料号'], r['LINE'], r['件号']) == (k, a['line'], a['item']), '芯线或物料错配 ' + wire)
            if all(r[field] == '' for field in FIT[5:]):
                continue
            seen.add(wire)
            sample = ident(r['试配样号'], '试配样号')
            require(serials.setdefault(sample, k) == k, '同一样号用于不同下料号 ' + sample)
            raw, motion, err, held = [number(r, v, zero=v == FIT[7]) for v in FIT[6:]]
            ref, delta, extra, service, need = [Decimal(str(z[f])) for f in
                ('reference_mm', 'motion_mm', 'shape_mm', 'service_mm', 'need_mm')]
            # Never credit a shorter reference leg against an increase in motion, or vice versa.
            calc = max(ref, raw) + max(delta, motion) + err + extra + service
            require(calc >= need, '预算回退')
            by[k].append(dict(wire=wire, sign=z['sign'], item=a['item'], sample=sample, held=held,
                              need=calc, nominal=a['nominal_mm'], base=raw, movement=motion, err=err))
        require(by, '无实测样件')
        result = []
        for k, group in sorted(by.items()):
            require({v['wire'] for v in group} == set(self.kit[k]['连接号'].split()), k + ' 须按对录全两芯')
            require(len({v['sample'] for v in group}) == 1, k + ' 须为同一试配样号')
            items = {v['item'] for v in group}
            require(len(items) > 1 or len({v['held'] for v in group}) == 1, k + ' 同一对的实有长度不一致')
            # Power is procured as two equal singles. Preserve the longer leg for both.
            largest = max(v['need'] for v in group)
            least = min(v['held'] for v in group)
            nominal = group[0]['nominal']
            state = 'too_short' if least < largest else 'review_change' if nominal < largest else 'length_only'
            result.append(dict(code=k, sample=group[0]['sample'], state=state,
                               controlling=[v['wire'] for v in group if v['need'] == largest],
                               nominal_mm=nominal, measured_need_mm=to_mm(largest),
                               nominal_left_mm=to_mm(nominal-largest), sample_left_mm=to_mm(least-largest),
                               legs=[dict(wire=v['wire'], item=v['item'], need_mm=to_mm(v['need']),
                                          available_mm=to_mm(v['held']), left_to_pair_mm=to_mm(v['held']-largest))
                                     for v in group]))
        return {'status': 'hold' if any(x['state'] != 'length_only' for x in result) else 'length_only',
                'measured_codes': len(by), 'unmeasured_codes': sorted({a['code'] for a, _ in self.checks.values()} - set(by)),
                'samples': result}


def distribute(pieces, rolls, limit=120000):
    """Assign each unbroken piece to one roll. Exact backtracking with a hard fail-closed limit."""
    capacity = [x['usable_mm'] for x in rolls]
    costs = [x['loss_mm'] for x in rolls]
    need = [x['first_mm'] for x in pieces]
    cheapest = min(costs)
    if sum(need) + cheapest * len(need) > sum(capacity):
        return None, 'insufficient'
    if max(need) > max(x-y for x, y in zip(capacity, costs)):
        return None, 'fragmented'
    visited = set()
    stack = []
    def solve(i):
        if i == len(need):
            return True
        if len(visited) >= limit:
            raise OverflowError
        key = (i, tuple(sorted(zip(costs, capacity))))
        if key in visited:
            return False
        visited.add(key)
        if sum(need[i:]) + cheapest * (len(need)-i) > sum(capacity):
            return False
        choices = sorted((costs[j], v - need[i] - costs[j], j) for j, v in enumerate(capacity)
                         if v >= need[i] + costs[j])
        done = set()
        for cost, after, j in choices:
            if (cost, after) in done:
                continue
            done.add((cost, after))
            capacity[j] = after
            stack.append(j)
            if solve(i + 1):
                return True
            stack.pop()
            capacity[j] += need[i] + cost
        return False
    try:
        if solve(0):
            return tuple(stack), 'mapped'
    except OverflowError:
        return None, 'unresolved'
    return None, 'fragmented'


def fields(p):
    p.add_argument('key', nargs='?', default='', help='下料号、芯号、件号、LINE 号或 M1 至 M6')
    g = p.add_mutually_exclusive_group()
    g.add_argument('--reels', type=Path, help='实测连续段表，按 LINE 整组分料')
    g.add_argument('--fit', type=Path, help='首件实量表，按下料号整组复核')
    p.add_argument('--json', action='store_true')


def command(commands):
    fields(commands.add_parser('precut', help='Drive 01 首件试配毛坯与连续卷料核算'))


def run(a):
    kit = Kit()
    require(kit.ref == '087dc9c8f7ec5a36304c465baef4227c584222bc6c10b033592e532715584c0c',
            '源表已更动，请核对 Drive 01 基准后重建本工具')
    require(not (a.key and (a.reels or a.fit)), '输入表已指定范围，不能同时指定下料号')
    d = kit.reels(table(a.reels, REELS)) if a.reels else (
        kit.measure(table(a.fit, FIT)) if a.fit else kit.select(a.key))
    return dict(revision=SCHEMA, scope=SCOPE, **d)


LABELS = {'mapped': '逐段可排', 'insufficient': '总长不足', 'fragmented': '分段或损耗限制，无整段解',
          'unresolved': '未求得分配，待手核', 'length_only': '长度预算内', 'review_change': '超图纸毛坯，须复核',
          'too_short': '现有试样偏短'}


def summary(d, full=True):
    s = [SCHEMA + '  |  ' + SCOPE]
    if d['status'] == 'pin_lookup':
        s.append(f"{d['axis']}  {d['model']}    {d['orientation']}")
        for r in d['rows']:
            s.append(f"  {r['socket']} {r['pin']}  电机座 {r['motor_face']}  线端对插面 {r['cable_face']}"
                     f"    {r['wire']}  {r['source']} → {r['end']}    MT4 {r['test_pad']} → {r['test_point']}")
        s.append(d['note'])
    if d['status'] == 'separate':
        x = d['part']
        msg = {'成品 1': '整件另领，禁止按卷料切', '插头内': '插头内配作', '尾线 1': '专用尾线另领，先核实实物'}[x['type']]
        s += [f"{x['code']}  {msg}   {x['length']}   {x['cut_page']}  {x['start']} → {x['end']}", x['note']]
    for x in d.get('items', []):
        t = x['tail_each_mm']
        s.append(f"{x['item']}  {x['line']}  {x['material']}  {x['start']} → {x['end']}  {x['cut_page']}")
        s.append(f"  图纸毛坯 {x['nominal_mm']}（已含维修 {x['service_mm']}）  " +
                 (f"试配每端另留 {t}，首件暂取 {x['first_mm']}" if t else '仍按原图配作'))
        for z in x['detail']:
            s.append(f"  {z['wire']} {z['sign']}  {z['start']} → {z['end']}  展开 {z['need_mm']:.4f}"
                     f"  已含正差 {z['motion_mm']:.4f}、修形 {z['shape_mm']:g}、维修 {z['service_mm']}")
        if not x['detail']:
            s.append('  ' + '  '.join(x['refs']))
        s.append('  ' + x['note'])
    if 'reels' in d:
        sim = d['status'] == 'estimate'
        s.append('按账面整卷估算，未扣实际废段、试件或切损' if sim else
                 f"仅核已报的 {d['reported_lines']}/25 组，余长已扣废段、另留和每件损耗上界")
        for p in d['reels']:
            s.append(f"{p['line']}  {p['material']}  ×{p['pieces']}  图纸 {p['nominal_mm']}  试配 {p['first_mm']}"
                     + (f"  备 {p['buy_mm']}  账余 {p['budget_left_mm']}" if sim else
                        f"  可用 {p['usable_total_mm']}  {LABELS[p['state']]}"
                        + (f"  至少缺 {p['min_shortfall_mm']}" if p['min_shortfall_mm'] else '')))
            if full:
                for t in p['reels']:
                    if t['left_mm'] is None:
                        continue
                    seq = '  '.join(f"{v['item']} × {v['first_mm']}" for v in t['allocated'])
                    s.append(f"  {t['reel']}    {seq or '未分配'}    余 {t['left_mm']}")
    if 'samples' in d:
        s.append(f"仅复核已填的 {d['measured_codes']}/21 组，成对按长芯。超原毛坯须另核干涉、负载和线材。")
        for p in d['samples']:
            s.append(f"{p['code']}  {p['sample']}  {'/'.join(p['controlling'])}  需 {p['measured_need_mm']:.4f}"
                     f"  图纸余 {p['nominal_left_mm']:+.4f}  实样余 {p['sample_left_mm']:+.4f}  {LABELS[p['state']]}")
    return '\n'.join(s)


def execute(a):
    try:
        d = run(a)
        print(json.dumps(d, indent=2, ensure_ascii=False, allow_nan=False) if a.json else
              summary(d, bool(a.key or a.reels)))
        return 2 if d['status'] == 'hold' else 0
    except (ValueError, KeyError, OSError, csv.Error, ArithmeticError) as exc:
        print(f'precut | {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=SCOPE)
    fields(parser)
    sys.exit(execute(parser.parse_args()))
