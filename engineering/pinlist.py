"""Shops use the cabinet-facing top view. Pin numbering is verified against both boards."""
from a350.wiring import *
from a350.spec import ROOT
from collections import Counter
from pathlib import Path
import csv,json,math
W=ROOT/'wiring';E=ROOT/'enclosure'
def read(path):
    with path.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def write(name,cols,rows):
    with (W/name).open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(cols.split());w.writerows(rows)
def boards():
    one=read(ROOT/'hardware/S2/Documents/Connector-Pinout.csv')
    two=read(ROOT/'hardware/FIO/Documents/Connector-Pinout.csv')
    a={('S2.'+p['接口'],int(p['焊盘号'])):p['工程网络']for p in one if p['用途类型']=='连接'and p['焊盘号'].isdigit()}
    a.update({('FIO.'+p['Ref'],int(p['Pin'])):p['Net']for p in two})
    return a
def specs(k):
    if k in ('H01','P04'):return 28,.75
    if k in ('P01','P02','P03'):return 20,1.76
    if k.startswith('C'):return 24,1.20
    return 24,1.14
def colours(k):
    if k[0]=='I':return ['棕','黑','蓝']
    if k[0]=='Y':return ['红','黑']
    if k[0]=='S':return ['白','黄','蓝']
    if k[0]=='C':return ['白','蓝','黑']
    if k=='P04':return ['黑','黄','白']
    if k[0]=='P':return ['红','黑']
    if k=='H01':return ['黑','红','橙','黄','蓝','白']
    return ['红','白','黄']
def expected(k):
    slug=k[0];i=int(k[1:])
    if slug=='C':return [f'CAN{i}H',f'CAN{i}L','GND']
    if slug=='S':return [f'IN{2*i-1}',f'IN{2*i}','DI_COM']
    if slug=='Y':return ['P24',f'RET{i}']
    if slug=='I':return ['P24',f'IN{i}','0VF']
    return dict(H01='GND VEX CS3_N SCK3 MOSI3 MISO3',H02='VLOAD OUT1 OUT2',
        H03='VLOAD OUT3 OUT4',P01='VIN GND',P02='VFIELD GND',P03='RAW24 0VF',P04='GND TX2 RX2')[k].split()
def contact(plug,k):
    if plug.startswith('SHR'):return 'SSH-003T-P0.2-H'
    if plug.startswith('PHR'):return 'SPH-004T-P0.5S' if k=='H01'else 'SPH-002T-P0.5S'
    if plug.startswith('XHP'):return 'SXH-001T-P0.6'
    return '端子夹持'
def build():
    cab=read(E/'CableBounds.csv');geom=json.loads((E/'Termination.json').read_text(encoding='utf8'))
    stubs={(d['id'],int(d['pin'])):d for d in read(W/'Rack/Fanout.csv')}
    pins=boards();T=terminals()
    assert len(T)==len(stubs)==44 and set(T)==set(stubs)
    wires=[];totals=[];bom=Counter();pluglist=[];label=[];stock=Counter()
    assert set(DUTY)==set(ENDS)==set(w['id']for w in cab)
    for row in sorted(cab,key=lambda v:v['id']):
        k,src,dst=row['id'],row['from'],row['to']
        ex=expected(k);target=ENDS[k];n=len(ex);bridge=k[0]=='H'
        assert len(target)==n
        area,od=specs(k)
        colors=colours(k)
        assert len(colors)==n
        slots=[slot for slot in geom['plugs'].values()if slot['cable']==k]
        for at,slot in geom['plugs'].items():
            if slot['cable']!=k:continue
            assert slot['n']==n
            housing=slot['housing'];term=contact(housing,k)
            bom[(housing,'JST 胶壳')]+=1;bom[(term,'JST 端子')]+=n
            pluglist.append([k,at,housing,term,n,area,od,slot['x'],slot['y']])
        on_board=geom['length_mm'][k]
        starts=[];endpoints=[]
        for j in range(1,n+1):
            assert pins[src,j]==ex[j-1],(src,k,j)
            token=(k,j);net=target[j-1]
            added=0.
            if bridge:
                assert pins[dst,j]==net,(dst,j)
                mate=dst+'.'+str(j);location='内部';plus='直序'
            elif token in T:
                t=T[token]
                mate=t['ref'];location=dst;plus='端子内侧'
                assert stubs[token]['terminal']==mate
                added=float(stubs[token]['length_mm'])
            else:
                mate=net;location=dst;plus='直出'
            starts.append(on_board+added);endpoints.append(mate)
        nominal=max(starts)
        if bridge:
            cut={'H01':145,'H02':170,'H03':190}[k]
            note='端到端上限 150 mm'if k=='H01'else '两端均压接'
        elif k=='P04':
            cut=235;note='到隔离串口 TTL 侧，按现场修整'
        elif k[0]=='C':
            cut='总线表';note='双绞线整线到首个分支，独立参考地'
        else:
            # Initial stock allowance includes insertion at both ends and modest dressing.
            cut=math.ceil((nominal+19.+nominal*.08)/5.)*5
            note='先做一根样线，实排后修整'
        if isinstance(cut,int):assert cut>nominal+10
        for j in range(1,n+1):
            token=(k,j);net=target[j-1];color=colors[j-1]
            wno=k+'-'+str(j)
            remarks=plus
            if net.startswith('PARK')or net=='DI_COM.TEST':remarks+='，外侧不接'
            if k[0]=='Y'and j==2:remarks+='，开关负端，禁止接地'
            if k=='P04':remarks+='，禁止接 VCC'
            wires.append([wno,DUTY[k],src+'.'+str(j),ex[j-1],color,area,od,location,endpoints[j-1],net,
                           round(starts[j-1],2),cut,remarks])
            if token in T:label.append([endpoints[j-1],wno,src+'.'+str(j),ex[j-1],color,net,T[token]['x'],T[token]['y']])
            if isinstance(cut,int):stock[(area,od,color)]+=cut
        pkg=geom['plugs'].get(src,{}).get('housing','KF350')
        endpoint=dst if bridge else T[k,1]['bank']if (k,1)in T else ('UART'if k=='P04'else 'BUS')
        totals.append([k,DUTY[k],src,pkg,n,area,od,location,endpoint,round(on_board,2),round(nominal,2),cut,note])
    assert len(wires)==len(set(i[0]for i in wires))==65
    assert len(label)==len(set(i[0]for i in label))==44
    assert len(pluglist)==21
    return wires,totals,sorted(label),sorted(pluglist),bom,stock
def main():
    wires,totals,labels,plugs,bom,stock=build()
    write('Cables.csv','束号 功能 板端 胶壳 芯数 AWG 单芯外径上限_mm 出口 接往 壳内及出口尾段_mm 最长路径_mm 首件毛坯_mm 下料说明',totals)
    write('Conductors.csv','线号 功能 起点 起点网络 颜色 AWG 外径上限_mm 出口 接入 对侧功能 路径_mm 首件毛坯_mm 备注',wires)
    write('Terminals.csv','端子号 线号 板上引脚 板端网络 颜色 外侧落点 中心X_mm 导轨Y_mm',labels)
    write('Mates.csv','束号 接口 线端胶壳 压接端子 端子数 AWG 绝缘外径上限_mm 中心X_mm 中心Y_mm',plugs)
    entries=[]
    for (name,desc),qty in sorted(bom.items()):
        entries.append([name,desc,qty,qty+max(2,math.ceil(qty*.2)),'件'])
    for (awg,od,color),mm in sorted(stock.items()):
        entries.append([str(awg)+' AWG',color+'，外径不超过 '+str(od),round(mm/1000,3),max(1,math.ceil(mm/800)),'m'])
    write('Harness-BOM.csv','物料 名称或绝缘色 净用量 推荐含备件 单位',entries+[
      ['PA66','2.5 × 100 扎带，锁头高 ≤4.1',12,18,'根'],['承托衬','EPDM 闭孔自粘软垫，分厚度现场配合',12,16,'片'],
      ['双端线标','热缩或旗签，匹配绝缘直径',130,144,'个']])
    print(len(totals),'bundles',len(wires),'cores',len(labels),'terminals',len(plugs),'plugs',sum(n for (q,v),n in bom.items() if '端子'in v),'contacts')
if __name__=='__main__':main()
