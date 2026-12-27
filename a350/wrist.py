"""Q1. Customer routing request for a dual lead QC-11-SQ. Not a vendor drawing.

Units mm, degrees. Coordinates (u,d,v) in J6. STEP sent to the coupling
supplier instead uses Y=d-HUB. Retain the older P1 paths for reproducibility.
"""
from . import dress, spec as s
from dataclasses import dataclass

PORT5=10.50  # provisional: same offset as 1-3 on 9630-20-011 sheet 1
OD={'SL7':4.5,'SL8':4.5,'EM':6.5}
PLUG_R,PLUG_U=6.,95.
PLUG_LO,PLUG_HI=-78.,-30.
@dataclass(frozen=True)
class Lead:
    tag:str
    switch:str
    exit_d:float
    plug_d:float
    turn:float
    end:tuple
    @property
    def nodes(self):
        return ((34.1,self.exit_d,0.),(44.,self.exit_d,0.),
                (65.,self.plug_d,-7.),(PLUG_U,self.plug_d,-7.),
                (PLUG_U,self.plug_d,self.turn),self.end)
LEADS=(Lead('SL7','LS7',113.55,108.70,-119.,(49.,102.,-87.)),
       Lead('SL8','LS8',119.35,124.20,-124.,(47.,106.,-80.)))
def paths(q,F=None,*,only=None,n=10,port=PORT5,side=0.):
    data=dress.routes(q,F,only=only,n=n)
    for k,r in OD.items():
        if k in data:data[k].radius=r/2
    for lead in LEADS:
        if lead.tag not in data:continue
        c=data[lead.tag]
        c.p,c.bend=dress.round_path(lead.nodes,20.,n)
        c.ends=lead.switch+' ↔ M8 + '+lead.tag+' ↔ P6'
    if 'AH5' in data:
        c=data['AH5']
        c.p,c.bend=dress.round_path([(38.2,s.SEAM-port,0.),(65.,s.SEAM-port,0.),(64.,97.,9.)],20.,n)
    if side:
        for key in ['EM','ET']:
            if key not in data:continue
            c=data[key]
            pts=([(side,s.SEAM-8.6,-103.9),(side,s.SEAM-8.6,-154.),(60.,97.,-154.),(60.,97.,-62.)]
                 if key=='EM' else [(side,s.SEAM+8.6,-103.9),(side,s.SEAM+8.6,-145.),(0.,213.,-145.),(0.,213.,-74.)])
            c.p,c.bend=dress.round_path(pts,30. if key=='EM' else 27.,n)
    return data
