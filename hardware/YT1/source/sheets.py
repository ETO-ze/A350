"""Wire view, not a pin-side mating view. Only J1.1 and J1.2 form a tool code."""
from board import *
def design():
    d=circuit()
    d['blocks']=[dict(title='A350     /     YT1     +     Q26',desc='Passive tool ID and 24 V sensor return.    De-energize and restrain the mechanism before unplugging.    One sheet.    No valves or motion enable.',sheet=1,parts=list(parts))]
    d['sch']={'place':{'J1':[340,740,180],'J2':[1270,760,0],'J3':[1270,530,0]},
        'frames':{'1':[60,60,1770,1270]},'wires':[],'ports':[],'flags':[]}
    g=geometry(d)
    at={c['ref']+'.'+p['num']:tuple(p['sheetAt'])for c in g['parts']for p in c['pins']}
    assert at['J1.1'][1]>at['J1.8'][1]
    tips=[]
    def wire(a,b,*knees,show=True):
        pts=[at[a],*knees,at[b]]
        n=pads[a][-1]
        assert n==pads[b][-1] and all(p[0]==q[0] or p[1]==q[1]for p,q in zip(pts,pts[1:]))
        d['sch']['wires'].append({'net':n,'points':pts,'label':show})
    def end(k,s):
        p=at[k]
        q=(p[0]+s,p[1])
        tips.append(q)
        d['sch']['wires'].append({'net':pads[k][-1],'points':[p,q],'label':True})
    wire('J1.1','J1.2',(530,810),(530,790))
    wire('J1.6','J2.2',(850,710),(850,760))
    wire('J1.7','J3.2',(850,690),(850,540))
    for j in ('5','8'):end('J1.'+j,155)
    for j in ('2','3'):
        for n in ('1','3'):end('J'+j+'.'+n,-125)
    dump(WORK/'tips.json',tips)
    dump(WORK/'notes.json',[
        [175,1100,'A350       /       YT1     +     Q26',31],
        [175,1042,'T1     /     TOOL ID   +   GRIPPER POSITION',19],
        [1040,1042,'02     /     SWITCHES     +     24 VDC',19],
        [175,950,'01     /     J1    +    ET       PA 8',16],
        [175,915,'M8   1..8     TO     J1   1..8     BY NUMBER',13],
        [625,837,'ID1     /     1 AND 2',14],
        [625,808,'Short on this board only',12],
        [630,636,'TS24    Switched sensor +',12],
        [630,611,'TS0      Sensor return',12],
        [1040,880,'J2      CLOSED      /      T1-C     PNP       +       PA 3',16],
        [1040,645,'J3      OPEN          /      T1-O     PNP       +       PA 4',16],
        [1390,765,'1 BU     2 BK     3 BN',12],
        [1390,533,'1 BU     2 BK     3 BN',12],
        [1390,503,'4 EMPTY',12],
        [175,385,'03     /     HARNESS MAP',18],
        [175,337,'J1  01 WH      02 BN      03 GN      04 YE      05 GY      06 PK      07 BU      08 RD      /      Phoenix 1404178 only',14],
        [175,290,'J1.3 and J1.4 stay separate. Do not jumper.   Check J2 and J3 with sensors unplugged.   No polarity conversion.',13],
        [175,191,'A350     /     YT1  R1      +      Q26        34 x 30 mm       FR-4       1.6 mm       2 layers       /       J1 faces away from the jaws',14]])
    dump(WORK/'coords.json',at)
    return d
if __name__=='__main__':design()
