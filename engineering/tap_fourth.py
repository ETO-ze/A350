"""Length and motion budget with a freely shifting entrance and exit at Y21."""
import numpy as np
from .tap_y21 import P
from .tap_forms import Fourth,PIN,blocks
from .tap_length import ranges,HEAD
from .tap_base import save
from .tap_bill import issue,lengths,detail,read_runs
from .tap_drive import trunk,FIRST,save_part,checked_arms,conductor_check
from a350.vision import write
from . import tap_y21
from .flex_pack import read

def growth():
    keys=['AX-%02d'%j for j in range(7,13)]
    service=['AHLOCK','AHUNLOCK','AH3','AH4','AH5','EM','SL7','SL8']
    data=ranges('P2',['C02',*keys,*service])
    data+=ranges('P3',keys[2:]+service)
    data+=ranges('P3',keys[:2],hi=PIN['AX-07'])
    limits=Fourth().charts
    v,_=blocks('P3')
    off=v[:,1]!=0.
    d=limits['a']['slide'](v[:,0])
    d[off]=limits['b']['slide'](v[off,1])
    for i,k in enumerate(['C02-A','C02-B']):
        params={'lo':PIN[k]}if i else{'hi':PIN[k]}
        row,=ranges('P3',['C02'],shift=d[:,i],**params)
        row[1]=k
        data.append(row)
    save('Growth',HEAD,data,P)
def increments():
    d={(tag,k):float(x[5])for tag,k,*x in read(P/'Growth.csv')[1:]}
    return {k:d['P2',k]+d['P3',k]for t,k in d if t=='P3'and not k.startswith('C02')}|{'C02-A':d['P2','C02']+d['P3','C02-A'],'C02-B':d['P3','C02-B']}
def four(a):
    z=lengths('Y21')
    runs=read_runs()
    g=increments()
    for k in ['AX-07','AX-08']:
        yield detail(k,'',a[k].measured+z['M4-'+k],p0=runs[k].length(),growth=g[k],flex=1)
    for h in 'HL':
        yield detail('C02-A',h,a['C02-A'].measured,z['Y21-A-'+h],1,g['C02-A'],p0=runs['C02'].length(),flex=1)
        yield detail('C02-S1',h,z['C02-S1'],z['Y21-S-'+h],1)
def main():
    import sys
    if not 'cached'in sys.argv:growth()
    a=trunk((*FIRST,tap_y21))
    parts={k:a[k] for k in tap_y21.CUTS}
    if 'cached' not in sys.argv or {'step','verify'}.intersection(sys.argv):
        report=save_part(P,'Y21-Trunk',parts,'step'in sys.argv)
        checks=conductor_check((*FIRST,tap_y21),a,checked_arms((*FIRST,tap_y21)),P,'All')
        write(P/'Match.json',dict(replacement=list(parts),**report,**checks,
            scope='W01 with updated bus 1. Four M4 parent runs replaced. No M5 or M6 exits included here.'))
    rows=list(four(a))
    for h in 'HL':
        # The Y22 end gets a separate 10 mm provisional breakout allowance
        # here only. The complete kit charges both actual ends instead.
        rows.append(detail('C02-B',h,a['C02-B'].measured,lengths('Y21')['Y21-B-'+h],1,increments()['C02-B'],flex=11))
    issue(rows,P)
    save('Extras','条目 数量 单位 规格或来源',
        [('K23A',1,'件','双槽座，PA12 SLS'),('K23B',1,'件','上盖，PA12 SLS'),
         ('K23C',1,'件','护瓦，PA12 SLS'),('118-00137',2,'条','T18LOS-AS 候选，头部尺寸试装确认'),
         ('41975',2,'压点','TE 候选，铜线截面积和工装与线厂确认'),
         ('309-10160',2,'段','TF21 候选，入端增厚'),('318-40400',2,'段','TA42 候选，包胶后总长上限 14'),
         ('Y21-FIT',1,'套','主束软衬及两处封护衬片，按实物配作。损耗另计')],P)
if __name__=='__main__':main()
