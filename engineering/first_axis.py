"""Two opposing mating faces per axis. Derived cable view is not a solder-side view."""
from urllib.parse import quote
from engineering.first_stock import Kit, TRIAL, save
from engineering.paper import Sheet, U, audit, BK, B, R, V, G, WT, L, T, WR, LG, PB
URL = 'https://github.com/RobStride/Product_Information/blob/500f0ff470bcde4050efdabd37adabc5b977c3c9/'
DF = (210., 297.)
PDF = TRIAL / 'A350-Drive-Axes.pdf'
INK = {'VBAT+': R, 'GND': BK, 'H': V, 'L': B}
PART = ['底座', '肩', '肘', '前臂', '腕俯仰', '工具旋转']


def draw_socket(q, data, x, y, cable):
    """All sites are seen looking straight INTO the plug, keeping the same up direction."""
    split = data['model'] == 'RS03'
    sign = -1 if cable else 1

    def shape(p):
        q.lines([(x + a*sign, y + b) for a, b in p], BK, .49, True, WT)

    if split:
        shape([(-31, -7), (-21, -7), (-21, -8.4), (-13, -8.4), (-13, -7),
               (-3, -7), (-3, 7), (-31, 7)])
        q.rect(x - 17*sign - 3, y - 7, 6, 2.2, G)
        shape([(4, -3), (8, -7), (32, -7), (32, 7), (8, 7), (4, 3)])
        coords = [(25, 0), (12, 0), (-23, .5), (-10, .5)]
        key = ('XT30  斜边朝右' if cable else 'XT30  斜边朝左')
        q.text(x + 18*sign, y+13, key, 8.4, BK, 'Bold', 'C')
        q.text(x - 17*sign, y+13, 'GH 1.25  键朝上', 8.4, BK, 'Bold', 'C')
    else:
        shape([(-25, -9), (25, -9), (25, 9), (-6, 9), (-6, 6.3),
               (-9, 6.3), (-9, 9), (-25, 9)])
        q.line(x + 10*sign, y-9, x + 10*sign, y+9, BK, .4)
        q.line(x - 7.5*sign, y+7.3, x - 7.5*sign, y+10.5, G, .8)
        q.text(x - 7.5*sign, y+14, '定位槽朝下', 8.6, BK, 'Bold', 'C')
        coords = [(-17, 0), (2, 0), (17.5, 4.25), (17.5, -4.25)]
    for (px, py), r in zip(coords, data['rows']):
        pin = r['pin']
        xx, yy = x+px*sign, y+py
        large = pin in ('VBAT+', 'GND')
        radius = 4.82 if large else 3.15
        q.circle(xx, yy, radius, INK[pin])
        q.text(xx, yy+(2.05 if large else 1.34),
               {'VBAT+':'+', 'GND':'−'}.get(pin, pin), 16 if large else 11, WT, 'Bold', 'C')
        side = '右' if xx > x else '左'
        if split:
            side = '右' if (px - (18 if large else -17))*sign > 0 else '左'
        else:
            side = '大脚'+side if large else side + ('上' if py < 0 else '下')
        assert side == r['cable_face' if cable else 'motor_face'], (r,side)


def card(q, i, y, data):
    model, name = data['model'], data['axis']
    page = 10 if model in ('RS00', 'RS03') else 11
    url = URL + quote(f'产品资料/CAN2.0/{model}/{model}使用说明书261023.pdf') + '#page=' + str(page)
    q.rect(12, y, 186, 128, WT, L, .14)
    q.rect(12, y, 21, 13, R)
    q.text(22.5, y+9.2, name, 20, WT, 'Mono', 'C')
    q.text(37, y+8.7, PART[i-1] + '    /    ' + model, 14, BK, 'Bold')
    q.text(100, y+8.45, '样束号', 8.5, T)
    q.line(112, y+8.9, 140, y+8.9, L)
    q.text(194, y+8.4, f'A350   /   C6    AX  0{i}', 10.5, R, 'Mono', 'R')
    q.line(12, y+13, 198, y+13, BK, .4)
    q.text(105, y+19.5, '两图均正对插合面，保持上方不变。若看到出线或焊杯，请转到另一面再核对。', 10.1, R, 'Bold', 'C')
    for j, x in enumerate((59.5, 150.5)):
        q.rect(x-43.5, y+22.2, 87, 39, LG if not j else WR)
        q.text(x, y+28.4, ('电机插座    /    原厂图示', '线端母头    /    左右镜像推导')[j], 10.35, BK, 'Bold', 'C')
        draw_socket(q, data, x, y+43.2, bool(j))
    q.text(16, y+67, 'J 为 MT4 焊盘，X 为测孔。表中起点指最后一段，柜端须连同分支核查。', 9.2, BK, 'Bold')
    q.text(194, y+67, f'{model}  手册 261023    /    PDF 第 {page} 页', 8.5, B, 'Bold', 'R')
    q.c.linkURL(url, (145*U,(297-y-69)*U,194*U,(297-y-62)*U), relative=0, thickness=0)
    rows = [[r[c] for c in ['pin','wire','source','end','item','cabinet','test_pad','test_point']]+[''] for r in data['rows']]
    q.tbl(16, y+70, (17,18,19,27,22,24,18,19,14),
          '功能 末段 起点 电机侧 件号 柜端 J焊盘 X测孔 核对'.split(),
          rows, h=8.35, size=9.55, font='Mono', box=True, em=(0,7), align=set(range(9)), pad=1.2)
    q.text(16, y+117.7, '只测脱离全部设备和电源的无源样束。按实物针号逐芯核对通断与异网短路，严禁带电插拔。', 9.1, R, 'Bold')
    q.text(16, y+124, '图形仅示方向，J / X 号只属于 MT4。', 8.4, T)
    for x, a, w in [(87, '记录号', 39), (146, '日期 / 经手人', 48)]:
        t = q.text(x, y+124, a, 8.4, T)
        q.line(x+t+1.5, y+124.5, x+w, y+124.5, L)


def build():
    kit = Kit()
    q = Sheet(PDF, '六轴样束    /    端面与测孔', 'AX', DF)
    rows = []
    for i in range(1, 7):
        data = kit.motor(i)
        if i % 2:
            if i > 1:
                q.c.showPage()
            q.num += 1
            q.pages.append(f'M{i}    /    M{i+1}')
            tag = 'axis'+str(i)
            q.c.bookmarkPage(tag)
            q.c.addOutlineEntry(q.pages[-1], tag)
            q.line(12, 148.5, 198, 148.5, L, .16, (2, 2))
            q.rect(78,145,54,7,WT)
            q.text(105,149.55, '单面打印    /    沿灰色外框裁开', 8.8, T, 'Cn', 'C')
        card(q, i, (11 if i % 2 else 158), data)
        for r in data['rows']:
            rows.append([data['axis'],data['model'],r['socket'],r['pin'],r['motor_face'],
                         r['cable_face'],r['wire'],r['source'],r['end'],r['item'],r['material'],
                         r['cabinet'],' '.join(r['segments']),r['test_pad'],r['test_point'],r['ipc'],
                         f'AX0{i}',r['card']])
    save('Axis', '轴号 电机 接口 功能 电机座正视 线端插合面正视 末段 末段起点 末段终点 件号 物料 柜端 串经线号 MT4焊盘 MT4测孔 MT4网络 卡片 下料页', rows)
    q.save()
    assert audit(PDF, DF) == 3
    import fitz
    with fitz.open(PDF) as doc:
        for i,p in enumerate(doc):
            assert len(p.get_links()) == 2
            for j in (0,1):
                y = (158 if j else 11)
                text = p.get_text(clip=fitz.Rect(11*U, y*U, 199*U, (y+128)*U))
                for row in rows[(2*i+j)*4:(2*i+j+1)*4]:
                    assert all(row[k] in text for k in (0,1,3,6,7,8,9,11,13,14)), row
                assert text.count('MT4') >= 2


if __name__ == '__main__':
    build()
