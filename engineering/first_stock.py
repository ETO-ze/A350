"""Drive 01 roll allocation, witness sheets and explicit synthetic examples."""
import csv
import json
from pathlib import Path
from a350.precut import SCHEMA, Kit, REELS, FIT, TRIAL, table, require, TAILS


def save(name, header, rows, path=TRIAL):
    dest = path / (name + '.csv')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header.split() if isinstance(header, str) else header)
        for r in rows:
            assert len(r) == len(header.split() if isinstance(header, str) else header), r
            w.writerow(r)


def release():
    kit = Kit()
    p = kit.select('')['reels']
    assert all(x['state'] == 'mapped' for x in p)
    save('Reels', REELS, [[SCHEMA, x['line'], x['material'], '', '', '', '', ''] for x in p])
    save('Fit', FIT, [[SCHEMA, a['code'], z['wire'], a['line'], a['item'], '', '', '', '', '']
                      for a, z in kit.checks.values()])
    save('Rolls', 'LINE 物料 段数 图纸合计_mm 两端合计另留_mm 试配合计_mm 账面备料_mm 剩余损耗预算_mm',
         [[x['line'], x['material'], x['pieces'], x['nominal_mm'], x['tail_total_mm'],
           x['first_mm'], x['buy_mm'], x['budget_left_mm']] for x in p])
    rows = []
    for x in p:
        pos = 0
        for n, y in enumerate(x['reels'][0]['allocated'], 1):
            a = kit.items[y['item']]
            pos += y['first_mm']
            rows.append([x['line'], n, a['item'], a['code'], ' '.join(a['refs']),
                         a['nominal_mm'], a['service_mm'], a['tail_each_mm'], a['first_mm'],
                         x['buy_mm'] - pos, a['cut_page'], ' '.join('P' + u for u in a['wire_pages'].split()),
                         '配对独立单芯' if a['code'].startswith('48-') else kit.kit[a['code']]['领用']])
        assert pos == x['first_mm']
    save('Sequence', 'LINE 卷内序号 件号 下料号 连接号 原图毛坯_mm 已含维修_mm 每端暂加_mm 试配_mm 账余未扣损耗_mm 下料页 连接页 领用', rows)
    detail = []
    for a, z in kit.checks.values():
        detail.append([a['item'], a['line'], z['wire'], z['sign'], z['start'], z['end'], z['spec'],
                       z['reference_mm'], z['motion_mm'], z['shape_mm'], z['service_mm'], z['need_mm'],
                       a['nominal_mm'], a['tail_each_mm'], a['first_mm'], a['cut_page'], 'P' + a['wire_pages']])
    save('Legs', '件号 LINE 线号 标记 A端 B端 规格 基准含端部_mm 正差_mm 修形_mm 维修_mm 本芯预算_mm 原图毛坯_mm 每端暂加_mm 试配_mm 下料页 连接页', detail)
    save('Separate', '下料号 领用 原图值_mm 起点 终点 连接号 下料页 备注',
         [[a['code'], a['type'], a['length'], a['start'], a['end'], ' '.join(a['wires']), a['cut_page'], a['note']]
          for a in kit.keep.values()])
    e = TRIAL / 'Examples'
    # Clearly labelled mock inputs are kept outside blank field files.
    def roll(idx, n, amount, trim=10, reserve=30, loss=1):
        m = f'LINE-{idx:02d}'
        return [SCHEMA, m, kit.stock[m]['物料'], 'DEMO-' + n, amount, trim, reserve, loss]
    save('Pair', REELS, [roll(21, 'A', 3400), roll(21, 'B', 4600)], e)
    save('Broken', REELS, [roll(21, n, amount) for n, amount in [('C', 2900), ('D', 2900), ('E', 2200)]], e)
    groups = [['CN-13', 196.1, 3.2, .2], ['CN-18', 196.3, 3.2, .2]]
    def fit(v):
        return [[SCHEMA, 'C02-B', n, 'LINE-21', 'C02-B', 'DEMO-Y21', r, t, d, 295]
                for n, r, t, d in v]
    save('Witness', FIT, fit(groups), e)
    save('Longer', FIT, fit([groups[0], ['CN-18', 200.1, 4, .5]]), e)
    assert [kit.reels(table(e / f'{name}.csv', REELS))['status'] for name in ('Pair', 'Broken')] == ['stock_only', 'hold']
    assert [kit.measure(table(e / f'{name}.csv', FIT))['status'] for name in ('Witness', 'Longer')] == ['length_only', 'hold']
    print(len(detail), 'legs', len(rows), 'pieces', len(kit.keep), 'other', sum(x['first_mm'] for x in p), 'mm')


if __name__ == '__main__':
    release()
