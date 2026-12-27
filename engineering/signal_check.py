"""Check CR4 contact versions and the steady input budget from the actual board CSV."""
import csv
from a350.spec import ROOT
CP='wiring/Cabinet/'
def rows(path):
    with (ROOT/path).open(encoding='utf-8-sig',newline='')as stream:
        return list(csv.DictReader(stream))

def check():
    d={x['器件']:x for x in rows(CP+'DIN.csv')if x['代号']=='PLC'}
    expect={'KY1':'2966171','KY2':'2966171','K8':'2966265','KX':'2966265','K4':'2966265'}
    assert {k:x['料号'].split()[-1]for k,x in d.items()}==expect
    assert [float(d[k]['中线U_mm'])for k in expect]==[964.6,970.8,977.,983.2,989.4]
    issued={}
    for x in rows(CP+'Purchase.csv'):
        code=x['选型或规格'].split()[-1]
        if code in expect.values():
            ids=x['位号或锯切分组'].split()
            assert len(ids)==int(x['数量']) and not issued.keys()&set(ids)
            issued.update(dict.fromkeys(ids,code))
    assert issued==expect
    pairs={(r['A端'],r['B端']) for r in rows(CP+'WireList.csv')}
    assert {('KQ.14','KY1.11'),('KY1.14','KY2.11'),('KY2.14','BU+.1'),
            ('X41.07','K8.11'),('K8.14','KX.11'),('KX.12','BT.1'),
            ('DC12.OUT+','K4.11'),('K4.14','PD4.T1+'),('DC12.OUT-','PD4.T1-'),
            ('MT1.1','MT1.2'),('MT2.3','MT2.4')}<=pairs
    for j in range(3):
        assert (f'BT.{j+2}',f'MT.{1+2*j}')in pairs
    pins={(r['Ref'],int(r['Pin'])):r['Net'] for r in rows('hardware/FIO/Documents/Pin-Net.csv')}
    value={r['Designator']:r['MPN']for r in rows('hardware/FIO/Assembly/Placement.csv')}
    for n,x in [(3,'08'),(4,'11'),(5,'14'),(7,'20')]:
        base='IN'+str(n);split='IS'+str(n);led='IA'+str(n)
        assert ('X41.'+x,'MT.'+str({3:2,4:4,5:6,7:7}[n])) in pairs
        assert pins['J'+str(n),2]==base
        for j,a,b in [(1,base,split),(2,split,led)]:
            r='R'+str((n-1)*5+j)
            assert value[r]=='1206W4F1501T5E'
            assert (pins[r,1],pins[r,2])==(a,b)
    return d
def main():
    check()
    # Max steady through the two 1.5k 1% series resistors, with zero forward drop.
    channel=25.2/(2*1500*.99)*1000
    data=[]
    for name,signals,fixed,result in [
        ('T0 空盘',0,0,'无负载。不能靠负载电流证明有工具'),
        ('T2 仅编码',1,0,'编码输入'),
        ('T1 仅编码',1,20,'D-M9P 两只均供电，均无输出'),
        ('T1 单端反馈',2,20,'编码加单路闭或开'),
        ('T1 开闭同时',3,20,'反馈互斥异常，控制器拒绝'),
        ('双编码及双反馈',4,20,'多故障示例，可能超过镀金层条件，不能依靠固件切断故障电流')]:
        total=channel*signals+fixed
        data.append(['K8 / KX',name,25.2,signals,fixed,round(total,3),50,round(50-total,3),result])
    assert data[3][5]<37 and data[4][5]<50 and data[5][5]>50
    data.extend([['K4','PD4 触发',12,'','','实测',50,'','查触发端最小负载、接通峰值、抖动与输入极性'],
                 ['KY1 / KY2','V1 与 KX',25.2,'','','另核','','','功率型，参考 Station。核直流开断、感性负载和失电延迟']])
    with (ROOT/CP/'Signal.csv').open('w',encoding='utf-8-sig',newline='')as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow('触点 工况 电压_V 有效输入数 传感器上限_mA 静态估算上限_mA 镀金条件_mA 静态差值_mA 说明'.split())
        wr.writerows(data)
    print('CR4 matches the ordered contacts. Max model input mA',round(channel,4))
if __name__=='__main__':main()
