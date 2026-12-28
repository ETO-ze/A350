"""Bin screws by bench and common approach, one fastener SKU per page."""
from dataclasses import dataclass
from collections import Counter,defaultdict
import numpy as np
from .screw_list import Station,rows

ORDER=[
 ('钢架与台面','F-T OP-W1 OP-W2 F-S'),
 ('旋转底座','OP-B1 OP-B2 OP-B3 OP-B4 OP-B5 OP-B5C OP-B6 OP-B7 OP-B8 OP-B9'),
 ('关节与腕架','OP-H1 OP-H2 OP-H3 OP-H4 OP-R1 OP-R2 OP-R3 OP-R4 OP-R5 OP-R6 OP-R7 OP-F1 OP-F2 OP-F3 OP-F4 OP-F5 OP-F6'),
 ('腕端配作','OP-Q1 OP-F7 OP-Q2'),
 ('随臂导向与分接','OP-L1 OP-L2 OP-L3 OP-L5 OP-L6 Y11-C Y12-C Y22-C'),
 ('停放座与工具','OP-D1 OP-D2 OP-D3 OP-G1 OP-G2 OP-G3 OP-G4 OP-U1 OP-U2 OP-U3 OP-U5'),
 ('工件与视觉','OP-N1 OP-C1 OP-C2 OP-V1 OP-V2 OP-V3 OP-V4 OP-V5 OP-V6 OP-V7 OP-V8'),
 ('分仓控制盒','OP-E1 OP-E2 OP-E3 OP-E5 OP-E7 OP-E8 OP-E9'),
 ('台下导向与吊夹','H-P H-V H-L'),
 ('配电板与背装','CP-R CP-D CP-F CP-E F-CP01'),
 ('配气板与背装','CP-B CP-A F-CP02 CP-T')]
TITLE={
 'OP-R2':'滚转输入连接盘','OP-B3':'回转输入连接','OP-B5C':'分体底罩','OP-B9':'随动线座',
 'OP-W1':'工作面背部支柱','OP-W2':'上层台面与十二根支柱','F-T':'承台穿栓与套管','F-S':'下层台面与十二根支柱',
 'OP-L6':'台面与肩部线夹','OP-L1':'腕端线夹','OP-L3':'上臂压板与线夹',
 'OP-D3':'停放座上台','OP-G3':'T1 左右钩指','OP-Q2':'双尾线盖板','OP-Q1':'双尾线座',
 'OP-V8':'相机架线夹','OP-F5':'末轴支架 A62Q','OP-F7':'快换主盘安装接口','OP-N1':'双工位定位座',
 'OP-E5':'S2 与 FIO1 板上固定','OP-E1':'底板和短隔柱','OP-E3':'端子托盘和四角加高座',
 'CP-B':'气路板反面预装','CP-A':'气路板正面器件','CP-F':'配电板器件','CP-D':'配电板线槽底板','CP-R':'配电板导轨',
 'F-CP02':'挂装配气板','F-CP01':'挂装配电板','H-L':'相机吊夹下盖','H-V':'相机吊夹座','H-P':'穿台导向半块'}

@dataclass
class Batch:
    index:int
    sector:int
    name:str
    op:str
    title:str
    screws:list
    @property
    def code(self):return f'S{self.index:03d}'
    @property
    def first(self):return self.screws[0]
    @property
    def sku(self):return self.first.sku
    @property
    def n(self):return self.first.axis
    @property
    def ids(self):return [t.step for t in self.screws]
    @property
    def stock(self):return Counter(k for t in self.screws for k in t.tags())
    @property
    def label(self):
        t=self.first
        return f'M{t.m:g}×{t.L:g}'
    @property
    def quantity(self):return len(self.screws)
    @property
    def notice(self):return any(t.held for t in self.screws)
    @property
    def codes(self):return sorted({k for t in self.screws for k in t.linked})
def part(t):
    if t.op in ('OP-D3','OP-N1'):return t.start.split('-')[1]if t.op=='OP-N1'else t.start
    if t.op in ('OP-L1','OP-L3','OP-V8'):return t.base
    if t.op=='OP-L6':return 'K19Y'if t.base=='K19Y'else t.start
    if t.op=='CP-D':return ('A'if t.start in ('C81','C82')else'B'if t.start in ('C83','C84','C85')else'C'if t.start in ('C86','C87','C88')else'D')
    if t.op=='CP-R':return 'L'if t.start in ('CR1','CR2','CR3')else'R'
    if t.op=='F-T':return 'L'if t.seat[0]<0 else'R'
    if t.op=='H-P':return 'P'if t.base=='H01'else'D'if t.base=='H02'else'V'
    return ''
def grouped(a):
    batches=[]
    for sector,(name,order)in enumerate(ORDER,1):
        for op in order.split():
            cut=defaultdict(list)
            for t in a.install.values():
                if t.op==op:cut[(t.sku,tuple(np.round(t.axis,5)),part(t))].append(t)
            assert cut,op
            for i,lst in enumerate(cut.values(),1):
                assert len(lst)<=12,(op,len(lst))
                title=TITLE.get(op,lst[0].title)
                if len(cut)>1:title+='    '+str(i)+' / '+str(len(cut))
                batch=Batch(len(batches)+1,sector,name,op,title,lst)
                for j,t in enumerate(lst,1):
                    t.section=batch.code;t.item=j
                batches.append(batch)
    assert [len({t.op for t in b.screws}) for b in batches]==[1]*len(batches)
    assert Counter(k for b in batches for k in b.ids)==Counter(a.ax.keys())
    return batches
if __name__=='__main__':
    a=Station().run()
    b=grouped(a)
    print(len(b),Counter(g.name for g in b),Counter(g.quantity for g in b))
