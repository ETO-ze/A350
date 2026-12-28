"""One schematic frame, two self-contained banks. No same-name off-page connections."""
from board import *
def design():
    d=circuit()
    positions={'J1':[240,790,0],'X1':[680,790,0],'J2':[240,390,0],'J3':[240,230,0],'X2':[680,310,0]}
    d['blocks']=[dict(title='A350   /   MT4       OFFLINE LOOM TEST',desc='Meter only. Fully isolate both ends of the harness. Keep A and B separate. Do not energise.',sheet=1,parts=list(positions))]
    d['sch']=dict(place=positions,frames={'1':[50,50,1550,1130]},wires=[],ports=[],flags=[])
    g=geometry(d)
    coords={c['ref']+'.'+p['num']:tuple(p['sheetAt'])for c in g['parts']for p in c['pins']}
    for n in sorted(set(p[-1]for p in pads.values())-{'NC'}):
        a,b=[coords[k]for k,v in pads.items()if v[-1]==n]
        assert abs(a[1]-b[1]) in (0,20) and a[0]<b[0],(a,b,n)
        via=[] if a[1]==b[1]else[(385,a[1]),(385,b[1])]
        d['sch']['wires'].append(dict(net=n,points=[a,*via,b],label=True))
    notes=[]
    def label(x,y,t,font=14):notes.append([x,y,t,font])
    label(115,999,'A     /     M1, M3, M4, M5, M6',21)
    label(845,940,'01    /    COMBINED     +     -     H     L',19)
    label(845,883,'XT30PB(2+2)-M       C3040128')
    label(845,842,'Look into J1. Key down, two signal pins on the right.')
    label(845,803,'Power left to right    +    -        Signals top to bottom    L    H')
    label(845,731,'Use the motor function numbers, not the mould marks.')
    label(845,691,'X1 and X2 are etched probe fields. No parts to fit.')
    label(845,651,'One bank per loom end. Bare unused holes stay clear.')
    label(115,516,'B     /     M2V   +   M2D',21)
    label(845,462,'02    /    TWO PLUGS      +     -     H     L',19)
    label(845,404,'XT30AW-M.G.Y       C19268026       /       bevel on left')
    label(845,364,'Power left to right    -    +      Use the locking version.')
    label(845,294,'BM02B-GHS-TBT       C161690       /       latch at the top')
    label(845,254,'J3 signal tails below body. From left    H    L')
    label(845,214,'Solder both tabs. Keep them electrically isolated.')
    label(845,145,'No supply, ground plane, LED or termination resistor.')
    dump(WORK/'notes.json',notes);dump(WORK/'coords.json',coords)
    return d
if __name__=='__main__':
    print(len(design()['sch']['wires']),'wires')
