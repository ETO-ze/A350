"""Choose Drive BRep objects and label anchors for workshop images.
Offsets are presentation offsets only. A second view returns to STEP exactly.
"""
from .station_order import *
from .station_assign import extras,anchors
import numpy as np
from types import SimpleNamespace
from blender.finish import finish,COLORS
from .transfer_book import color
from fnmatch import fnmatchcase
def look(k,p):
    if k in p.screws:return 'Oxide'
    group=int(k[:2])
    n=name(k);t=k[3:]
    if group in (1,4)and '_'in t:
        code=t.split('_')[-1]
        code={'R01-V':'R01','A62Q':'A62','W01E':'W01','V02E':'V02','V03E':'V03','M01-AXIS-ONLY':'M01',
              'PB2L':'PB2','C61':'Basalt','P14':'PaleGold','C63':'Ruby','C62':'Lens','W03':'Flag','T13':'Copper',
              'QS-LS7':'Rubber','QS-LS8':'Rubber','Q61':'Champagne','Q62':'Ruby','Q63':'Rubber'}.get(code,code)
        return code if code in COLORS else finish(SimpleNamespace(code=code))
    if group==3:
        if n=='W30-F':return 'Table'
        if n.endswith(('-post','-end','-cap','-sleeve')):return 'Ash'
        if n.startswith(('T0','T1','CP')):return 'Nickel'
        return 'Basalt'
    if group==4:
        if t.startswith('Patch-'):
            if n.startswith(('S2-','FIO-')):
                return {'R':'Oxide','C':'Ceramic','U':'Silicon','L':'Ash','D':'PaleGold','J':'Ivory','X':'Steel'}.get(n.split('-')[1][0],'Nickel')
            return 'Ivory'if n.startswith('Plug-')else'Rubber'
        if n=='R01-V':return 'Basalt'
        if n=='CP01':return 'Steel'
        if n.startswith('CR'):return 'Nickel'
        if re.fullmatch('C[89][0-9]',n):return 'Polar'
        if n.startswith(('CS','KM','KY','K8','K4','KX')):return 'Basalt'
        if n.startswith(('BD','X51','B0','VM','FM')):return 'Ivory'
        if n in ('DSR','RD','DC12'):return 'Champagne'
        return 'Ash'
    if group==5:
        if n.startswith(('PLUG','MAN-CAP')):return 'Ink'
        if n.startswith(('MAN','V','CP02','CA','FL')):return 'Steel'
        if n.startswith(('EJ','PS')):return 'Polar'
        return 'Champagne'
    if group==7:
        colors=['8F2140','C58428','00655F','454957','285F9F','745196','147FB7','484A27']
        return '#'+colors[['V1','V2','V3','PS0','PS1','PS2','PS6A','PS6B'].index(n[3:])]
    if group in (2,6,9,10,12,13,15):return '#'+color(n)
    if group==8:
        if '-in'in n or 'cuff'in n:return 'PaleGold'
        if n.endswith('-face'):return 'Steel'
        if 'Guide'in n or 'keeper'in n:return 'Crimson'
        return '#'+color(n)
    if n.endswith(('K17Z','K23B'))or n in ('K19Y','K16Y'):return 'Ruby'
    if n in ('K17Y','K23A'):return 'Basalt'
    if '-W3-' in n or '-N3-' in n:return 'Nickel'
    if n.endswith('-H'):return 'PVC-B'
    if n.endswith('-L'):return 'Ivory'
    return 'Rubber'

class Picture:
    def __init__(self,k,title,eye,model):
        self.k=k;self.title=title;self.eye=list(eye);self.groups=[];self.model=model;self.taken=set()
    def add(self,tag,v,*patterns):
        matches=[]
        for spec in patterns:
            if spec.startswith('!'):
                found=[spec[1:]]
            elif spec.startswith('@'):found=self.model.steps[spec[1:]].new
            elif spec[0]==':':found=[s for s,r in self.model.screws.items()if r[0]=='S'+spec[1:].zfill(3)]
            elif spec.startswith('$'):
                group=spec[1:3]+'/'
                found=[s for s in self.model.assigned if s.startswith(group)and fnmatchcase(name(s),spec[4:])]
            else:found=[s for s in self.model.assigned if fnmatchcase(s,spec)]
            assert found,(self.k,spec)
            for f in found:
                if f not in self.taken:
                    matches.append(f);self.taken.add(f)
        if matches:self.groups.append(dict(tag=tag,xyz=list(v),bodies=matches))
        elif tag:raise ValueError((self.k,tag))
    def std(self,n,skip=(),rotate=None,extras=None,override=None):
        v=STANDARD[n-1]
        M=np.array(rotate)if rotate is not None else np.eye(3)
        self.eye=list(M@v['direction'])
        for r in v['groups']:
            label=r['tag']
            if label in skip:continue
            patterns=[]
            for k in r['objects']:
                if n==13 and k.startswith('K16.'):continue
                group=4 if n>20 else 1
                key=f'{group:02}/'+k
                if group==4:key='04/Patch-'+k
                if k=='R01':key='04/R01-V'
                if key=='04/R01-V':patterns.append(key)
                else:patterns.append(key+'_*')
            if not patterns:continue
            if extras and label in extras:patterns.extend(extras[label])
            if override and label in override:label=override[label]
            self.add(label,M@r['offset'],*patterns)
        return self
    def dump(self):
        return dict(no=self.k,title=self.title,eye=self.eye,groups=self.groups)

STANDARD=json.loads((ST/'Views.json').read_bytes())
zero=(0,0,0)
def make():
    plan=load();views={};support={};pal={};meta={}
    def sheet(i,eye=(1.,-1.5,1.2),title=None):
        v=Picture(i,title or plan.pages[i][0],eye,plan)
        views[i]=v
        return v
    v=sheet(1,(-.87,-1.92,.97))
    v.add('W30-F',(0,0,178),'03/W30-F')
    v.add('F16',(0,0,150),'03/T??-sleeve')
    v.add('T01–16',(0,0,212),'03/T??-upper','03/T??-nut')
    v.add('',(0,0,82),'03/T??-lower',':1',':2')
    v.add('CP01',zero,'03/DC-*');v.add('CP02',zero,'03/Air-*')
    v.add('F',zero,'@FS0')
    v=sheet(2,(-.9,-1.96,1.03))
    v.add('W30-F',(0,0,-135),'03/W30-F')
    v.add('W21',zero,'01/W21-*_W21')
    v.add('W01E',(0,0,129),'01/W01_W01E')
    v.add('W22',(0,0,208),'01/W22-*_W22')
    v.add('',(0,0,305),':4');v.add('',(0,0,74),':3');v.add('',(0,0,-204),':5')
    v=sheet(3).std(3)
    v=sheet(4).std(2)
    v=sheet(5).std(6)
    v=sheet(6).std(7)
    v=sheet(7).std(8)
    v=sheet(8).std(9)
    v=sheet(9).std(10)
    v=sheet(10,(-1.34,-.86,-1.03))
    v.add('J6',(0,0,38),'01/J6*','01/M6_*')
    v.add('A61',(0,0,-12),'01/A61_A61')
    v.add('A62Q',(0,-20,30),'01/A62_A62Q')
    v.add('F5',(0,-20,58),':31')
    v.add('F6',(0,0,-44),':32')
    v=sheet(11,(1.35,-1.76,-.76))
    v.add('A61',(0,0,25),'01/A61_A61')
    v.add('A62Q',(0,0,25),'01/A62_A62Q',':31')
    v.add('Q61',(32,0,-7),'01/Q61_Q61')
    v.add('Q1',(32,0,-40),':33')
    v.add('M01',zero,'01/M01_M01*','01/SIP*')
    v.add('F7',(0,0,-24),':34')
    v.add('QC-M',(0,0,-65),'01/QC-M*','01/MC-*')
    v.add('M8',(0,-32,-65),'01/M8M*')
    v=sheet(12,(-1.3,-1.9,1.45))
    v.add('K21',(0,0,24),'01/K21-*_K21')
    v.add('W22',zero,'01/W22-*_W22')
    v.add('L5',(0,0,68),':41')
    v.add('K01',zero,'01/K01_K01','01/K03_K03')
    v.add('K02',zero,'01/K02_K02')
    v.add('',zero,'@B1','@B2','@B3','@B4','@B5')
    v=sheet(13,(1.06,-2.57,1.08))
    v.add('K17',(0,0,0),'01/K17-1_K17')
    v.add('K18',(0,0,28),'01/K18-*_K18')
    v.add('K17Y',zero,'11/K17Y')
    v.add('K17Z',(0,0,29),'11/K17Z')
    v.add('K19Y',(17,-31,0),'14/K19Y')
    v.add('Y12',(24,-70,0),'14/Y12-K17Z')
    v.add('A13',zero,'01/A13_A13')
    v.add('',(0,0,70),':43',':44')
    v.add('',(0,0,57),':45','11/*-W3-*')
    v.add('',zero,'11/*-N3-*','11/Y11-?','14/*-N3-*')
    v.add('',(17,-31,0),'14/Y12-?')
    v.add('',(35,-98,0),':42',':46','14/*-W3-*')
    v=sheet(14,(-1.78,-.92,1.1))
    v.add('K15',zero,'01/K15_K15')
    v.add('K16Y',(-37,0,0),'17/K16Y')
    v.add('K17Z',(-65,16,10),'17/Y22-K17Z')
    v.add('A42',zero,'01/A42_A42')
    v.add('K23A',zero,'16/K23A')
    v.add('K23B',(-14,-10,19),'16/K23B')
    v.add('K23C',(0,0,-24),'16/K23C')
    v.add('',zero,'16/Y21-?')
    v.add('',(-37,0,0),'17/Y22-?','17/*-N3-*')
    v.add('',(-103,22,17),':47','17/*-W3-*')
    v.add('',(-78,0,0),':38')
    v=sheet(15,(1.5,-.85,-1.2))
    v.add('A62Q',zero,'01/A62_A62Q')
    v.add('K26',(0,0,-48),'01/K26_K26')
    v.add('Q61',zero,'01/Q61_Q61')
    v.add('Q62',(57,0,0),'01/Q62_Q62')
    v.add('Q63',(29,0,0),'01/Q63-*','01/QS-*')
    v.add('',(91,0,0),':35');v.add('',(0,0,-81),':37')
    v.add('',zero,'01/QN3-*')
    v.add('K24',(0,0,-52),'01/K24_K24')
    v.add('A54',zero,'01/A54_A54')
    v.add('',(0,0,-88),':36')
    v=sheet(16,(.71,-1.33,1.74))
    v.add('WB1',(0,0,38),'01/Nest-T1*WB1')
    v.add('W12',(0,0,38),'01/Nest-T2*W12')
    v.add('W03',(0,0,83),'01/Mark*_W03')
    v.add('',(0,0,103),':63',':64')
    v.add('W01E',zero,'01/W01_W01E')
    v.add('',zero,'01/Mark?_W02')
    v=sheet(17).std(16,override={'V02':'V02E','V03':'V03E'})
    v=sheet(18).std(17,override={'V03':'V03E'})
    v.add('V09',(0,0,74),'01/V09_V09')
    v.add('V10',(0,0,113),'01/V10_V10')
    v.add('',(0,0,140),':76',':77')
    v=sheet(19,(.68,-1.8,-1.69))
    v.add('H01',(0,0,0),'08/Guide-P0-?')
    v.add('H11',(0,0,-25),'08/Guide-P0-?-*')
    v.add('H02',zero,'08/Guide-D?-?')
    v.add('H12',(0,0,-25),'08/Guide-D?-?-*')
    v.add('',(0,0,-45),'08/H-P0-?-face','08/H-D?-?-face')
    v.add('HS4',(0,0,-78),':85',':86')
    panel=[[1,0,0],[0,0,-1],[0,1,0]]
    v=sheet(20).std(22,rotate=panel,override={'R01':'R01-V'})
    v=sheet(21).std(23,rotate=panel,extras={'S2':['04/Patch-S2-*'],'FIO':['04/Patch-FIO-*']})
    v=sheet(22,(-.86,-1.82,1.55))
    v.add('E11',zero,'04/Patch-E11_E11')
    v.add('E12',zero,'04/Patch-E12_E12')
    v.add('E21',(0,-37,0),'04/Patch-Lens-*')
    v.add('E22',(0,-76,0),'04/Patch-Trim-*_E22')
    v.add('',(0,-104,0),':82',':83')
    v.add('W03',(0,70,0),'04/Patch-M3washer-*')
    v.add('N03',(0,115,0),'04/Patch-Nut-*')
    v=sheet(23,(.94,-2.35,1.08))
    v.add('CP01',(0,90,0),'04/CP01')
    v.add('CR1–6',zero,'04/CR?')
    v.add('C81–90',(0,-71,0),'04/C8?','04/C90')
    v.add('RD',(0,-45,0),'04/RD')
    v.add('DSR',(0,-45,0),'04/DSR')
    v.add('',(0,-128,0),'@PR','@PD','@PF')
    v=sheet(24,(.64,-2.6,.65))
    v.add('R01-V',(0,-128,0),'04/R01-V')
    v.add('S2',(0,-128,0),'04/Patch-S2*')
    v.add('FIO',(0,-128,0),'04/Patch-FIO*')
    v.add('CR7',(0,-52,0),'04/CR7-*')
    v.add('',(0,-128,0),'@E1','@E2','@E3','@E4','@E5','@E6')
    v.add('',(0,-196,0),':99')
    v.add('X51',zero,'04/X51*')
    v.add('CR4',zero,'04/CR4','04/K*')
    v.add('PS24',zero,'04/PS24')
    v.add('',zero,'@PR','@PD','@PF','@PN')
    v=sheet(25,(-2.05,-.96,.72))
    v.add('CP02',(82,0,0),'05/CP02')
    v.add('CA4',(-83,0,0),'05/CA4-*')
    v.add('CA7',zero,'05/CA7-*')
    v.add('MAN',(-32,0,0),'05/MAN*')
    v.add('V1–3',(-35,0,0),'05/V?')
    v.add('PS',(-44,0,0),'05/PS*')
    v.add('',(156,0,0),':101',':102')
    v.add('',(-96,0,0),':103',':104')
    v.add('',(-148,0,0),'05/PLUG-*')
    v.add('',zero,'05/CA1-*')
    v=sheet(26,(-1.94,-1.22,.52))
    v.add('EJ3 / 4',(-35,0,0),'05/EJ?')
    v.add('CA2',zero,'05/CA2-*')
    v.add('FL3 / 4',(-66,0,0),'05/FL?')
    v.add('FL-B',zero,'05/FL?-B')
    v.add('TV3 / 4',(-57,0,0),'05/TV?')
    v.add('CA6',zero,'05/CA6-*')
    v.add('',(-123,0,0),':105',':106',':108')
    v=sheet(27,(-1.76,-2.2,.84))
    v.add('CP01',(0,-344,0),'04/CP01')
    v.add('CP02',(-287,0,0),'05/CP02')
    v.add('F15',zero,'03/CP0?-?-post')
    v.add('CA7',(-287,0,0),'05/CA7-TE',':102')
    v.add('TE',(-516,0,0),'@FN')
    v.add('',(0,-344,0),'@PR','@PD','@PF','@PE','@PN','@E1','@E2','@E3','@E4','@E5','@E6')
    v.add('',(-287,0,0),'@AB','@AM','@AV','@AF','@AJ','@AT','@AC')
    v.add('',(-402,0,0),'@FA')
    v.add('',(0,-509,0),'@FD')
    v.add('F',zero,'@FS0','03/W30-F')
    v=sheet(28,(-2.2,-.49,.61))
    v.add('TE',zero,'05/TE')
    v.add('MAN',zero,'05/MAN')
    v.add('V1',zero,'05/V1')
    v.add('EJ4',zero,'05/EJ4')
    v.add('TV3',zero,'05/TV3')
    v.add('AA',zero,'06/AA*')
    v.add('AV',zero,'06/AV*')
    v.add('',zero,'06/AP*','06/AE*','@AB','@AM','@AV','@AF','@AJ','@AT','@AC','@FA','@FN')
    v=sheet(29,(-.78,-1.98,1.08))
    v.add('E11',(0,-112,0),'@E7')
    v.add('E12',(0,-112,0),'@E8')
    v.add('E9',(0,-185,0),'@E9')
    v.add('S2',zero,'04/Patch-S2*')
    v.add('FIO',zero,'04/Patch-FIO*')
    v.add('X41',zero,'04/Patch-X41*')
    v.add('R01-V',zero,'04/R01-V')
    v.add('',zero,'@E1','@E2','@E3','@E4','@E5','@E6')
    v=sheet(30).std(18)
    v.add('T13',(-11,0,-66),'01/T13-L*')
    v.add('',(11,0,-66),'01/T13-R*')
    v=sheet(31).std(19,skip=('接头','AT3','AT4','M8'))
    v=sheet(32,(-1.48,-2.05,-.68))
    v.add('AT3',(-44,0,0),'01/AT3_*')
    v.add('AT4',(44,0,0),'01/AT4_*')
    v.add('ZP16',(0,0,-32),'01/pad*')
    v.add('T23',(0,0,-12),'01/T23*')
    v.add('T22',zero,'01/T22*')
    v.add('M8',zero,'01/T2-M8*')
    v.add('',zero,'@U1','@U2','@U3','@U4','@U5','@U6')
    v=sheet(33,(1.2,-2.02,1.16))
    v.add('PB1',(0,0,-32),'01/PB1_PB1')
    v.add('C61',zero,'01/C61_C61')
    v.add('P14',(0,0,22),'01/P14*')
    v.add('C62',(0,0,47),'01/C62_C62')
    v.add('C63',(0,0,66),'01/C63*')
    v.add('PB2L',(0,0,104),'01/PB2L_*')
    v.add('PB3',(0,0,140),'01/PB3_*')
    v.add('',(0,0,74),':66')
    v.add('',(0,0,86),':67','01/PN3*')
    v.add('',(0,0,135),':65','01/ID*')
    v=sheet(34,(-1.08,-1.84,.86))
    for tag,key in [('T2','01/T2-QC_QC-T'),('C6','01/PB2L_PB2L'),('J3','01/J3S_RS06-S'),('CP01','04/CP01'),('CP02','05/CP02'),('V02E','01/V02_V02E')]:
        v.add(tag,zero,key,*(['01/PB1_PB1','01/PB3_PB3','01/C61_C61']if tag=='C6'else []))
    v.add('',zero,*['!'+k for k in plan.assigned if int(k[:2])not in (9,10,12,13)and 'CLEARANCE'not in k and 'IO_UNUSED'not in k])
    # Three isolated, overlaid tool trials. The checking cylinders have no BOM line.
    tests={t[2]:t for t in read(OUT/'Clearance.csv') if t[3]=='gauge'}
    for j,(title,zone,action,eye)in enumerate([
        ('穿台主束和工具座','P0 D1 D2','HP0 HD',(.67,-1.75,-.85)),
        ('相机与环光穿台口','V','HV',(1.31,-1.88,-.58)),
        ('腕端留直段','K26','LK LQ',(.84,-1.62,-.72))],35):
        v=sheet(j,eye,title)
        for w in action.split():
            v.add('K24'if w=='LK'else'K26'if w=='LQ'else w,zero,'@'+w)
        if j==37:v.add('Q61',zero,'@Q1','@F5','01/A54_A54')
        for spot,base,*t in read(OUT/'Rests.csv'):
            if spot not in zone.split():continue
            k='TAIL/'+base
            pal[k]='#'+color(base[3:]);support[k]=list(map(float,t))
            v.add('',zero,'!'+k)
        for w in action.split():
            for b in plan.steps[w].bolts:
                r=plan.screws[b];t=tests[r[3]];k='CHECK/'+r[3]
                n=np.array(r[23:26],float)
                pos=np.array(r[20:23],float)+n*((3 if j==37 else 4)+.01)
                pal[k]='#07978E';support[k]=[*pos,*n,float(t[5])-.01,float(t[4])]
                v.add('',zero,'!'+k)
    # Each missing operation has a matched detail. Scene 47 keeps the
    # long conductors in one continuous, uncluttered camera view.
    v=sheet(38,title='O35  右座与检测柱').std(4)
    v=sheet(39,title='O36  两片罩与台面四孔').std(5)
    v=sheet(40,(-.56,-1.74,.85),'O37  从 P0 穿出到第一分接')
    v.add('P0',zero,'08/Guide-P0*')
    v.add('AH',zero,'09/AH*')
    v.add('AX',zero,'09/AX-*')
    v.add('C01-A',zero,'11/P0-C01-A')
    v.add('C02',zero,'09/C02')
    v.add('EM',zero,'09/EM')
    v.add('',zero,'09/SL*')
    v.add('K17Y',zero,'11/K17Y','11/K17Z','11/Y11*')
    v.add('K17',zero,'01/K17-1_*','01/K18-*_K18')
    v=sheet(41,title='O38  上臂两侧的护甲与线夹').std(13,skip=['A42','K15','K16'])
    v=sheet(42,(1.06,-2.16,-.83),'O39  主盘尾线和 M8')
    v.add('M8',(0,-17,0),'@LM')
    v.add('M8M',zero,'01/M8M_*')
    v.add('EM',(0,-17,0),'02/EM')
    v.add('K26',zero,'01/K26_*')
    v.add('Q62',zero,'01/Q62_*')
    v.add('Q61',zero,'01/Q61_*')
    v.add('LS7',zero,'01/QS-LS7*','02/QSL7')
    v.add('LS8',zero,'01/QS-LS8*','02/QSL8')
    v.add('',zero,'@Q2','@F8','01/A62_A62Q')
    v=sheet(43,(.87,-1.8,-1.04),'O40  视觉口与两只吊夹')
    v.add('H03',zero,'08/Guide-V-N','08/Guide-V-S')
    v.add('H13',zero,'08/Guide-V-*-in*')
    v.add('V1',zero,'08/CAM-USB')
    v.add('V2',zero,'08/LDR-24')
    v.add('H04',zero,'08/V1-keeper-1')
    v.add('H05',zero,'08/V2-keeper-1')
    v.add('H06',(0,0,-21),'08/V1-keeper-2','08/V2-keeper-2')
    v.add('',zero,'08/V?-cuff-1')
    v.add('',(0,0,-21),'08/V?-cuff-2')
    v.add('',(0,0,-20),':87',':88','08/H-V-*-face','08/J-V?-?-face')
    v.add('',(0,0,-55),':89','08/J-V?-L?-face')
    v=sheet(44,(-2.9,.97,.46),'O41  CP02 的八只电缆座')
    for i in range(1,9):
        d=112 if i<=4 else -112
        v.add('CA3-'+str(i),(-56,d,0),'05/CA3-'+str(i))
        v.add('',(-154,d,0),'05/SH-CA3-0'+str(i))
    v.add('CP02',zero,'05/CP02')
    v.add('CA7',zero,'05/CA7-TE')
    v.add('',zero,'@AB','@AM','@AV','@AF','@AJ','@AT')
    v=sheet(45,(-1.48,-2.22,1.04),'O42  两块柜板之间的八路')
    for k in ('V1','V2','V3','PS0','PS1','PS2','PS6A','PS6B'):
        v.add(k,zero,'07/HA-'+k)
    v.add('CA3-L',zero,'04/CA3-L*')
    v.add('CA3',zero,'05/CA3-*')
    v.add('TE',zero,'05/TE')
    v.add('',zero,'05/PS*','05/V1','05/V2','05/V3')
    v=sheet(46,(-.76,-1.76,-.95),'O43  两吸盘与 P03 对位')
    v.add('P03',(212,-299,15),'@UT')
    v.add('T23',zero,'01/T23_T23')
    v.add('ZP 左',zero,'01/pad-1_ZP16')
    v.add('ZP 右',zero,'01/pad-2_ZP16')
    v.add('T21',zero,'01/T21_T21')
    v.add('AT3',zero,'01/AT3_AT3')
    v.add('AT4',zero,'01/AT4_AT4')
    v.add('',zero,'@U1','@U2','@U3','@U4','@U5','@U6')
    v=sheet(47,(1.66,-1.04,.65),'O44  两路主干与六个电机端')
    v.add('Y11',zero,'11/K17*','11/Y11*')
    v.add('Y12',zero,'14/K19Y','14/Y12-K17Z','14/Y12-?')
    v.add('Y21',zero,'16/K23*','16/Y21-?')
    v.add('Y22',zero,'17/K16Y','17/Y22-K17Z','17/Y22-?')
    v.add('M2V',zero,'01/M2V_*');v.add('M2D',zero,'01/M2D_*')
    for j in (1,3,4,5,6):v.add('M'+str(j),zero,'01/M'+str(j)+'_*')
    v.add('M3 端',zero,'15/*')
    v.add('',zero,'10/*','11/C*','11/AX-*','12/*','13/*','14/*','16/*','17/*')
    unique=sorted(set.union(*(w.taken for w in views.values())))
    print('views',len(views),'sources',len(unique),flush=True)
    for k in unique:
        if k in support:continue
        pal[k]=look(k,plan)
        w=plan.steps[plan.assigned[k]]
        meta[k]=[w.key, w.card,plan.screws[k][0]if k in plan.screws else '']
    TMP.mkdir(parents=True,exist_ok=True)
    doc=dict(views=[v.dump()for v in views.values()],colors=pal,work=meta,probes=support,
             step=json.loads((DR/'Readback.json').read_bytes())['step_sha256'])
    (TMP/'views.json').write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    return doc
if __name__=='__main__':make()
