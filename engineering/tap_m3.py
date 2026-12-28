"""The last two power wires and the terminated CAN pair on G2 stop at M3."""
from .tap_base import TOP
from .tap_paths import F as ALL,trim,design
from a350.dress import apply
import numpy as np
P=TOP/'M3'
GROUP='G2'
F=ALL[2]
PORT=np.array([-12.93,209.93,49.11])
MIN_POWER=20.
MIN_PAIR=25.
REMOVED=()
ALIAS=('C01-C',)
CUTS={'AX-05':-19,'AX-06':-19,'C01-C':-18}
def tools():return []
def placed():return []
def bus(k):
    assert k=='C01-C'
    return 2.6
def label(k):return 'M3-'+k
def joins():return [(k,label(k))for k in CUTS]
def replace(g):return {k:trim(g[k],0,j)for k,j in CUTS.items()}
def outlet(k):
    assert k in [v for u,v in joins()]
    return apply(F,PORT),-F[:3,2],'M3',3.25
if __name__=='__main__':
    import sys
    P.mkdir(exist_ok=True)
    design(sys.modules[__name__],'write'in sys.argv)
