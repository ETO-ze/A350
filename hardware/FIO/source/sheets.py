"""Four readable functional frames on one physical page. All terminations use native pin geometry."""
from board import *
from collections import defaultdict
PW,PH=1710,1210
def design():
    d=circuit();blocks=[];frames={};pos={};lines=[];notes=[]
    def snap(x):return 10*((x+5)//10)
    def block(tag,summary):
        nonlocal ox,oy
        i=len(blocks)
        ox,oy=60+(i%2)*(PW+60),60+(1-i//2)*(PH+60)
        frames[str(i+1)]=[ox,oy,ox+PW,oy+PH]
        blocks.append(dict(title=f'0{i+1}    /    {tag}',desc=summary,sheet=1,parts=[]))
    def p(ref,x,y,a=0):
        assert ref in parts and ref not in pos,ref
        pos[ref]=[snap(x)+ox,snap(y)+oy,a]
        blocks[-1]['parts'].append(ref)
    def line(*path,lab=False):
        lines.append((path,ox,oy,lab))
    def label(x,y,t,size=12):notes.append([x+ox,y+oy,t,size])
    ox=oy=0
    for section in [0,1]:
        block('FIELD INPUTS    /    '+['I1 TO I4','I5 TO I8'][section],
            'JST XH   /   pin 1 = P24, pin 2 = input, pin 3 = 0VF.   PNP or dry contacts.   Active low on the 3.3 V logic side.   24 V field circuits only.')
        for i in range(section*4,section*4+4):
            y=1020-(i%4)*249;j=i+1;k=5*i+1
            label(65,y+57,'IN '+str(j)+'     /     '+['LOCK AIR','UNLOCK AIR','TOOL CODE A','TOOL CODE B','JAW CLOSED','VACUUM OK','JAW OPEN','LATCH PROOF'][i],15)
            label(1385,y+57,'S'+str(j)+'   /   LOW = ACTIVE')
            p(f'J{j}',122,y,180)
            p(f'R{k}',345,y);p(f'R{k+1}',495,y)
            p(f'R{k+2}',650,y-60,90);p(f'D{j}',785,y-60,270)
            p(f'U{j}',955,y-10)
            line(f'J{j}.2',f'R{k}.1',lab=True);line(f'R{k}.2',f'R{k+1}.1')
            line(f'R{k+1}.2',(650,y),(785,y),f'U{j}.1',lab=True)
            line(f'R{k+2}.1',(650,y-120),(785,y-120),(875,y-120),(875,y-20),f'U{j}.2',lab=True)
            line(f'R{k+2}.2',(650,y));line(f'D{j}.1',(785,y));line(f'D{j}.2',(785,y-120))
            p(f'R{k+3}',1210,y);p(f'R{k+4}',1350,y-110);p(f'D{j+8}',1200,y-110,180)
            pos[f'R{k+3}'][2]=180
            pos[f'R{k+4}'][2]=180
            line(f'U{j}.4',(1100,y),f'R{k+3}.2',lab=True)
            line((1100,y),(1100,y-110),f'D{j+8}.2')
            line(f'D{j+8}.1',f'R{k+4}.2')
    block('S2 INTERFACE    /    FIELD POWER',
        'Keep the S2 pilot supplies separate on this card.  Both originate at S2 J20.  Power isolated peripherals from J16 through an external DC fuse.')
    label(60,1080,'03A    /    SPI3   -   3V3 ONLY',15)
    label(935,1080,'03B    /    INPUT REGISTER',15)
    p('J9',175,916)
    for i in range(4):
        y=1020-i*85
        p(f'R{41+i}',510,y)
        if i!=3:p(f'R{45+i}',720,y,180)
        if i!=3:line(f'R{41+i}.2',f'R{45+i}.2',lab=True)
    p('U9',1150,894);p('C1',1430,964);p('C2',1430,834,270)
    line('U9.16','C1.1',lab=True)
    label(65,777,'J9  /  S2 J9 pin for pin')
    label(65,750,'PH6 to SH6   |   max 150 mm')
    label(935,745,'Sample QH before each rising edge. Read H to A, then echo the challenge.')
    label(935,718,'Pin 7 unused. Load active low. Inhibit tied to logic ground.')
    label(60,645,'03C    /    SINK COMMANDS     -     NO COIL CURRENT THROUGH S2',15)
    for i in (0,1):
        x=170+i*746
        p('J'+str(i+10),x,535)
        label(x+135,548,'S2 J'+str(i+21)+'    /    24 V pilot')
        label(x+135,512,['OUT1  unlock     /     OUT2  open','OUT3  vacuum     /     OUT4  light'][i])
    label(60,412,'03D    /    PROTECTED 24 V    -    EXTERNAL FUSE REQUIRED',15)
    p('J16',155,295,180)
    p('D33',383,285,180);p('D34',572,219,270)
    p('C3',743,219,270);p('C4',904,219,270)
    p('R72',1090,285);p('D35',1260,285)
    line('J16.1','D33.2',lab=True)
    line('D33.1',(572,285),(743,285),(904,285),'R72.1',lab=True)
    line('R72.2','D35.1')
    for r,x in [('D34',572),('C3',743),('C4',904)]:
        line((x,285),r+'.1')
        line(r+'.2',(x,150))
    line((572,150),(743,150),(904,150),'N:0VF',lab=True)
    label(1100,183,'D33   /   reverse supply block')
    label(1100,158,'D34   /   unidirectional transient clamp')
    label(1100,133,'C3    /   positive lead to P24')
    block('VALVES    /    24 V LOW SIDE',
      'PH2   /   pin 1 = P24, pin 2 = switched return.   200 mA per circuit.   No PWM.   D25 to D28 freewheel across the load.   Allow for release time.')
    for i in range(4):
        j=i+1;k=48+6*i
        y=1020-251*i
        label(55,y+58,'OUT '+str(j)+'    /    '+['UNLOCK','OPEN','VACUUM','LIGHT'][i],15)
        p(f'R{k}',152,y);p(f'R{k+1}',278,y)
        p(f'R{k+2}',395,y-63,90)
        p(f'D{17+i}',512,y-63,270)
        p(f'U{10+i}',660,y-10)
        line(f'R{k}.2',f'R{k+1}.1')
        line(f'R{k+1}.2',(395,y),(512,y),f'U{10+i}.1',lab=True)
        line(f'R{k+2}.2',(395,y))
        line(f'D{17+i}.1',(512,y))
        line(f'D{17+i}.2',(512,y-122))
        line(f'R{k+2}.1',(395,y-122),(512,y-122),(582,y-122),(582,y-20),f'U{10+i}.2',lab=True)
        p(f'R{k+3}',813,y-20)
        p(f'R{k+4}',913,y-95,270);p(f'D{21+i}',1008,y-95,270)
        p(f'Q{j}',1144,y-20)
        line(f'U{10+i}.3',f'R{k+3}.1',lab=True)
        line(f'R{k+3}.2',(913,y-20),(1008,y-20),(1080,y-20),(1080,y-30),f'Q{j}.1',lab=True)
        line(f'R{k+4}.1',(913,y-20))
        line(f'D{21+i}.1',(1008,y-20))
        p(f'J{12+i}',1573,y)
        p(f'D{25+i}',1368,y+25,270)
        line(f'Q{j}.2',(1292,y-10),(1368,y-10),f'J{12+i}.2',lab=True)
        line(f'D{25+i}.2',(1368,y-10))
        p(f'R{k+5}',1560,y-123,180);p(f'D{29+i}',1410,y-123,180)
        line(f'R{k+5}.2',f'D{29+i}.1')
        line(f'D{29+i}.2',(1292,y-123),(1292,y-10))
    assert set(pos)==set(parts),set(parts)-set(pos)
    d['blocks']=blocks
    d['sch']={'place':pos,'frames':frames,'wires':[],'ports':[],'flags':[]}
    g=geometry(d)
    coords={c['ref']+'.'+p['num']:tuple(p['sheetAt'])for c in g['parts']for p in c['pins']}
    used=set()
    for path,x,y,lab in lines:
        nets=set((pads[r][-1] if not r.startswith('N:')else r[2:])for r in path if isinstance(r,str))
        if len(nets)!=1:raise ValueError((path,nets))
        n=nets.pop()
        pts=[]
        for r in path:
            if isinstance(r,str) and r.startswith('N:'):continue
            if isinstance(r,str):pt=coords[r];used.add(r)
            else:pt=(snap(r[0])+x,snap(r[1])+y)
            if pts and pts[-1]==pt:continue
            if pts and pts[-1][0]!=pt[0] and pts[-1][1]!=pt[1]:raise ValueError((n,path,pts,pt))
            pts.append(pt)
        d['sch']['wires'].append({'net':n,'points':pts,'label':lab})
    for pin,(x,y)in coords.items():
        n=pads[pin][-1]
        if pin in used or n=='NC':continue
        r=pin.split('.')[0]
        a,b,angle=pos[r]
        if x==a:
            tip=(x,y+(15 if y>b else -15))
            assert n in d['powers'],(pin,n)
            d['sch']['flags'].append({'net':n,'at':tip,'kind':'down' if n in (G,Z) else 'up'})
            lab=False
        else:tip=(x+(30 if x>a else -30),y);lab=True
        d['sch']['wires'].append({'net':n,'points':[(x,y),tip],'label':lab})
    dump(WORK/'notes.json',notes);dump(WORK/'coords.json',coords)
    return d
if __name__=='__main__':
    d=design()
    print('wires',len(d['sch']['wires']),'flags',len(d['sch']['flags']))
    dump(WORK/'sheets.json',d)
