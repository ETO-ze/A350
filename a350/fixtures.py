"""Vision fixture keys, independent of the camera and CAD kernels."""
from dataclasses import dataclass
from . import spec as s

RIGHT={'S2':14,'FIO':15}
TAG_X=(-19.,29.)
C6_TAG=16
@dataclass(frozen=True)
class Layout:
    name:str
    witness:dict
    pieces:dict
    inputs:tuple
    outputs:tuple
    @property
    def allowed(self):
        return tuple(sorted([*s.MARKS,*self.witness,*self.pieces]))
    @property
    def pair(self):return tuple(k for k,v in self.pieces.items()if v[0]=='T1')

STANDARD=Layout("P1",s.WITNESS,s.PIECES,(31,32),(21,22))
def pcb(kind):
    return Layout('B99-'+kind,{33:s.WITNESS[31],23:s.WITNESS[21],
           22:s.WITNESS[22],32:s.WITNESS[32]},
           {13:('T1',12.,TAG_X[0],0.,32.8),RIGHT[kind]:('T1',12.,TAG_X[1],0.,32.8),12:s.PIECES[12]},
           (33,32),(23,22))
LAYOUTS={'P1':STANDARD,**{'B99-'+k:pcb(k)for k in RIGHT}}
LAYOUTS['C6']=Layout('C6',dict(LAYOUTS['B99-S2'].witness),
          {13:('T1',12.,TAG_X[0],0.,32.8),C6_TAG:('T1',12.,TAG_X[1],0.,32.8),12:s.PIECES[12]},
          (33,32),(23,22))
def fixture(cal):
    if not isinstance(cal,dict):raise ValueError('missing fixture information')
    key=cal.get('fixture','P1')
    if type(key)is not str or key not in LAYOUTS:raise ValueError('unknown carrier fixture')
    return LAYOUTS[key]
