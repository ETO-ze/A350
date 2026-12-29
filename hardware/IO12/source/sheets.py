"""Four native schematic frames. Each key and load is wired to its actual pins."""
from board import *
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
    def line(*path,lab=False):lines.append((path,ox,oy,lab))
    def label(x,y,t,size=12):notes.append([x+ox,y+oy,t,size])
    def bank(k,n,x,y,a,b,pol=0):
        # Equal parallel resistors. The first branch joins on the centre line.
        for i in range(n):
            z=y+(0,70,-70)[i]
            r='R'+str(k+i);p(r,x,z,pol)
            line((a,y),(a,z),r+'.'+('2'if pol else'1'))
            line(r+'.'+('1'if pol else'2'),(b,z),(b,y))
    ox=oy=0
    for section in (0,1):
        block('SENSOR KEYS    /    '+['S1 TO S4','S5 TO S8'][section],
            'XH3 to FIO1.   Each field supply has its own indicator.   Press to connect P to I through 1.10 k.   Use switch diagonals 1 and 3.   Solder 2 and 4 but do not route.')
        for i in range(section*4,section*4+4):
            y=980-(i%4)*250;j=i+1;k=4*i+1
            label(65,y+96,'S'+str(j)+'     /     '+['LOCK AIR','UNLOCK AIR','TOOL CODE A','TOOL CODE B','JAW CLOSED','VACUUM OK','JAW OPEN','LATCH PROOF'][i],15)
            label(1150,y+96,f'D{j}    /    P{j} TO Z{j}    -    SUPPLY ONLY',13)
            p(f'J{j}',145,y+20,180)
            line(f'J{j}.1',(360,y),lab=True)
            bank(k+1,3,520,y,360,680)
            p(f'S{j}',830,y-10)
            line((680,y),f'S{j}.1',lab=True)
            p(f'R{k}',1150,y);p(f'D{j}',1400,y);p(f'D{8+j}',1400,y-80)
            line(f'R{k}.2',(1270,y),f'D{j}.1',lab=True)
            line((1270,y),(1270,y-80),f'D{j+8}.1')
            line(f'D{j+8}.2',(1530,y-80),(1530,y),f'D{j}.2',lab=True)
    block('PILOT KEYS    /    TEST SUPPLY    /    RETURN LOOM',
        'Float the test supply.   External fuse and current limit.   Remove all actuators.   Disconnect S2 J20, J21 and J22.   Keep IO12 J9 away from the S2 to FIO1 shift cable.')
    label(65,1080,'03A     /     DRIVE THE FIO1 OPTO INPUTS',15)
    for i in range(4):
        j=i+9;k=33+7*i
        y=940-i*200
        p(f'S{j}',205,y-10)
        line(f'S{j}.3',(380,y),lab=True)
        bank(k,3,510,y,380,640,180)
        line((640,y),(715,y),'N:LOW'+str(i+1),lab=True)
        label(770,y-5,'PILOT  '+str(i+1))
    for i in range(2):
        p(f'J{10+i}',1060,940-i*200)
        label(1240,960-i*200,f'PH3     /     FIO1 J{10+i}',14)
        label(1240,910-i*200,['S9 unlock    /    S10 open','S11 vacuum    /    S12 lamp'][i])
    label(950,600,'03B     /     S2 RETURN ONLY',15)
    p('J9',1060,460)
    label(1240,520,'XH6    /    split into two PH3',14)
    label(1240,470,'1, 2, 3    to    J25.1, 2, 3')
    label(1240,430,'4, 5, 6    to    J26.1, 2, 3')
    label(1240,390,'3 and 6 are both T0.')
    label(65,240,'03C     /     24 V DC    +/- 5 %',15)
    p('J16',170,170,180);p('D25',400,160,180);p('C1',630,110,270)
    p('R61',870,160);p('D26',1140,160);p('D27',1140,60)
    line('J16.1','D25.2',lab=True)
    line('D25.1',(630,160),'R61.1',lab=True)
    line('C1.1',(630,160))
    line('C1.2',(630,60),(490,60),'N:T0',lab=True)
    line('R61.2',(1010,160),'D26.1',lab=True)
    line((1010,160),(1010,60),'D27.1')
    line('D27.2',(1260,60),(1260,160),'D26.2',lab=True)
    label(1340,147,'D25    /    reverse block')
    label(1340,100,'D26    /    ready')
    block('FEEDBACK    /    SIMULATED LOADS',
        'PH2 to FIO1.   A green LED and EL817(C) sense each low-side switch.   Field and test returns are separated.   Test at room temperature.   No solenoids, motors or pneumatics.')
    for i in range(4):
        y=1000-i*250;j=i+1;k=33+7*i
        r=lambda h:f'R{k+h}'
        a,b,u,ld,sh=r(5),r(6),f'U{j}',f'D{17+i}',f'D{21+i}'
        label(65,y+80,f'RETURN {j}      /      FIO1 J{j+11}  TO  S2 J{25+i//2}.{1+i%2}',15)
        p(f'J{j+11}',130,y+10,180);p(a,420,y);p(b,420,y-90)
        p(ld,690,y);p(sh,690,y-90)
        p(u,960,y-10)
        line(f'J{j+11}.1',(300,y),a+'.1',lab=True)
        line((300,y),(300,y-90),b+'.1')
        line(a+'.2',(560,y),ld+'.1',lab=True)
        line((560,y),(560,y-90),sh+'.1')
        line(ld+'.2',u+'.1',lab=True)
        line(u+'.2',(840,y-20),(840,y-90),sh+'.2',lab=True)
        line(b+'.2',(500,y-90),(500,y-150),(840,y-150),(840,y-90))
        bank(k+3,2,1300,y,1160,1440,180)
        line(u+'.4',(1160,y),lab=True)
        line((1440,y),(1530,y),'N:T24',lab=True)
    assert set(pos)==set(parts),set(parts)-set(pos)
    d['blocks']=blocks
    d['sch']={'place':pos,'frames':frames,'wires':[],'ports':[],'flags':[]}
    g=geometry(d)
    coords={c['ref']+'.'+p['num']:tuple(p['sheetAt'])for c in g['parts']for p in c['pins']}
    used=set();tips=[]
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
        if isinstance(path[-1],str) and path[-1].startswith('N:'):tips.append(pts[-1])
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
    dump(WORK/'tips.json',tips)
    dump(WORK/'notes.json',notes);dump(WORK/'coords.json',coords)
    return d
if __name__=='__main__':
    d=design()
    print('wires',len(d['sch']['wires']),'flags',len(d['sch']['flags']))
    dump(WORK/'sheets.json',d)
