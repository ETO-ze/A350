"""Window, reactive practicals and exterior for A350 at night.

A separate visual set, never merged into mechanical outputs. Millimetres.
All lights and materials are procedural. No library, HDRI or external texture.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from electronics import Body
import random
import numpy as np
from math import sqrt,tau

# A millimetre is .01 Blender unit. Near wall is at -2.25 m.
WALL=-2250.
SIDE=2000.
DARK=(.009,.016,.031,1.)
COOL=(.55,.73,1.)
WARM=(1.,.63,.32)
WHITE=(1.,.94,.86)
TONE={
    'Bolt':'676969','Black':'12171a','Heat':'312c2b','Fibre':'232527',
    'Night':'111c26','Sheet':'343638','Grid':'20242a','Vinyl':'525860',
    'Alu':'8e9399','Pine':'a27b55','Box':'162028','Rail':'2f383e',
    'Stripe':'c59c40','Line':'c8c4b7','Gas':'495959','Tile':'41434a',
    'Depot':'33424b','Flue':'545858','TinBlue':'1c2b3c','Cooler':'728299',
    'Slate':'272f36','Oak':'584737','Matte':'242424','Bleach':'c4c7c4',
    'Dust':'8a8b8b','Bottle':'275667','Apricot':'a24d2b','Log':'433934',
    'Cable':'171717','Tarmac':'262c2f','Concrete':'4b4d4c','Wall':'4e5154'}
LUMES={
    'Cool':('cadfff',6.),'Bar':('f0f7ff',9.),'Sodium':('ffb458',7.),
    'Exit':('84ffd3',3.),'Ruby':('ff2314',5.),'Office':('ffdbb0',2.),
    'Window':('b2dafc',1.4),'BlueHour':('7097cb',1.2),'Soft':('d3dacc',.32),
    'Ember':('ff6b22',2.8),'Drive':('fcfff7',22.),'Bulb':('ffba65',18.),
    'Dusk':('55606b',.3),'CoolLED':('96e9ff',3.),'NightGlass':('546070',.1),
    'Ready':('55d5c0',.84),'Scope':('395867',.41)}
def mat(k):return 'Set   |   '+k
def val(k):return material(mat(k))
def basic(m):return m.node_tree.nodes.get('Principled BSDF')


def new(m,kind,x,y):
    a=m.node_tree.nodes.new('ShaderNode'+kind)
    a.location=(x,y)
    return a


def link(m,p,q):m.node_tree.links.new(p,q)


def finish(k,size,high,low,dist,strength,scale=(1.,1.,1.)):
    m=k if hasattr(k,'node_tree')else material(k)
    bs=basic(m)
    n=new(m,'TexCoord',-1350,-310)
    v=new(m,'VectorMath',-1100,-310)
    v.operation='MULTIPLY';v.inputs[1].default_value=scale
    link(m,n.outputs['Object'],v.inputs[0])
    grain=new(m,'TexNoise',-870,-310)
    grain.inputs['Scale'].default_value=size
    grain.inputs['Detail'].default_value=3.6
    grain.inputs['Roughness'].default_value=.59
    link(m,v.outputs[0],grain.inputs['Vector'])
    a=new(m,'MapRange',-560,-170)
    for f,w in [('From Min',.21),('From Max',.79),('To Min',low),('To Max',high)]:
        a.inputs[f].default_value=w
    link(m,grain.outputs[0],a.inputs[0])
    link(m,a.outputs[0],bs.inputs['Roughness'])
    if dist>0.:
        rough=new(m,'Bump',-298,-380)
        rough.inputs['Strength'].default_value=strength
        rough.inputs['Distance'].default_value=dist
        link(m,grain.outputs[0],rough.inputs['Height'])
        link(m,rough.outputs['Normal'],bs.inputs['Normal'])
    return m


def palette():
    for k,c in TONE.items():
        metal=k in ('Bolt','Grid','Rail','Alu','Flue','Black','TinBlue','Slate','Tarmac')
        material(mat(k),c,.72 if metal else .095,.365 if metal else .60,.045)
    for k,(c,s) in LUMES.items():
        m=material(mat(k),c,.065,.37)
        b=basic(m)
        b.inputs['Emission Color'].default_value=lin(c)
        b.inputs['Emission Strength'].default_value=s*(.35 if k in ('Window','Cool','Drive','Office','Sodium')else .68)
        if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    finish(val('Wall'),1.42,.87,.52,.027,.45)
    finish(val('Concrete'),4.,.66,.30,.027,.34)
    finish(val('Tile'),10.,.55,.21,.009,.35)
    finish(val('Pine'),1.4,.57,.30,.004,.15,(1.,43.,9.))
    finish(val('Tarmac'),2.8,.82,.47,.024,.32,(.7,2.,1.))
    finish(val('Slate'),12.,.54,.24,.0013,.26)
    # Two-component paint, brushed rails and machined faces.
    for k,hue,metal,lo,hi,clear,fine in [
        ('Ruby','ad1120',.65,.226,.335,.46,245.),
        ('Crimson','771327',.65,.235,.37,.50,256.),
        ('Ruby powder','a91e2f',.36,.28,.435,.16,199.),
        ('Champagne','d8a95d',.87,.245,.345,.27,189.),
        ('PaleGold','f0d297',.83,.247,.337,.17,205.),
        ('Nickel','aaaeb0',.91,.21,.335,.08,185.),
        ('Steel','b6b6b5',.89,.215,.33,.125,186.),
        ('Oxide','222328',.65,.30,.49,.10,180.),
        ('Table','71777c',.60,.29,.45,.07,123.),
        ('Ash','44464b',.49,.33,.47,.09,250.),
        ('Basalt','262930',.47,.34,.49,.08,246.),
        ('Rubber','121619',.025,.47,.71,.0,144.),
        ('Tray','414754',.22,.40,.63,.0,184.)]:
        m=bpy.data.materials.get('A350 | '+k)
        if not m:continue
        b=basic(m)
        b.inputs['Base Color'].default_value=lin(hue)
        b.inputs['Metallic'].default_value=metal
        b.inputs['Coat Weight'].default_value=clear
        b.inputs['Coat Roughness'].default_value=.16 if k in ('Ruby','Crimson')else .22
        scale=(.016,1.,.34)if k=='Table'else (.078,.078,1.)if k in ('Steel','Nickel','Champagne','PaleGold')else (1.,1.,1.)
        finish(m,fine*.70,hi,lo,.00030 if k=='Table'else .00015,.12 if k in ('Rubber','Table','Tray')else .014,scale)
    for m in bpy.data.materials:
        if m.name.startswith(('A350 | Jacket','A350 | P0 |','A350 | Wire ','A350 | H | ')):
            b=basic(m)
            if b:
                tone=b.inputs['Base Color']
                color=np.array(tone.default_value[:3])
                tone.default_value=(*np.clip((color*.85+np.mean(color)*.15)*.62,0.,1.),1.)
                b.inputs['Roughness'].default_value=.465
                b.inputs['Coat Weight'].default_value=.05


class Lots(Body):
    def b(self,k,*x):self.block(mat(k),*x)
    def c(self,k,*x):self.tube(mat(k),*x)
    def rod(self,k,a,b,r,n=8):
        p=np.array(a,float);q=np.array(b,float)
        axis=q-p
        axis/=np.linalg.norm(axis)
        d=np.eye(3)[np.argmin(abs(axis))]
        right=np.cross(axis,d);right/=np.linalg.norm(right)
        up=np.cross(right,axis)
        i=len(self.v)
        off=[tuple(r*(up*math.cos(j*tau/n)+right*math.sin(j*tau/n)))for j in range(n)]
        for u in (p,q):self.v.extend([tuple(v+u)for v in off])
        for j in range(n):
            g=(j+1)%n
            self.face(mat(k),i+j,i+g,i+g+n,i+j+n)
        self.face(mat(k),*range(i+n-1,i-1,-1))
        self.face(mat(k),*range(i+n,i+2*n))
    def out(self,k,c,rounding=0.):
        o=piece('Night   /   '+k,self,c,None,rounding)
        o['decoration']='Film set, visual only. Not in A350 BOM.'
        return o


def glazing():
    m=material(mat('Glass'),'505f73',.26,.15)
    b=basic(m)
    b.inputs['Alpha'].default_value=.16
    finish(m,31.,.285,.08,.00008,.04,(1.,3.,.12))


def city(c):
    r=random.Random(863)
    shell=Lots()
    lights=Lots()
    road=Lots()
    road.b('Tarmac',-5700.,0.,-901.,6600.,32000.,35.)
    for y in range(-11000,11000,3000):road.b('Line',-5700.,y,-882.,90.,1360.,2.)
    for x in (-3180.,-8380.):road.b('Line',x,0.,-880.,140.,30000.,3.)
    for y in range(-13500,13500,800):
        for x in (-2630.,-8800.):road.b('Concrete',x,y,-905,745.,794.,278.)
    road.out('Dry access lane',c)
    for j in range(15):
        y=(j-7)*2120.
        x=r.uniform(-13500.,-10050.)
        floors=r.choice((2,3,4,5,6))
        shell.b(r.choice(('Depot','Slate','Concrete','TinBlue')),x-1460.,y,floors*1280.-1000,2920.,2116.,floors*2560.)
        for i in range(floors):
            z=i*2560.+440.
            shell.b('Rail',x+34.,y,z+1120.,68.,2115.,94.)
            shell.b('Black',x+56.,y,z,160.,1510.,1410.)
            for v in range(3):
                u=y+(v-1)*482.
                shell.b('Alu',x+140.,u-241.,z,39.,28.,1310.)
                m=r.choice(('Dusk','Dusk','NightGlass','Window','Dusk','Office','Soft','NightGlass','NightGlass'))
                lights.b(m,x+156.,u,z,15.,440.,1260.)
                if m not in ('NightGlass','Dusk')and r.random()<.6:
                    for h in range(6):
                        shell.b('Gas',x+177.,u,z+540.-h*79.,16.,449.,38.)
        shell.b('Rail',x+140.,y,-500.,620.,2090.,126.)
        if j%3==0:
            for dz in (-82.,60.):lights.b('Cool',x+243.,y,dz+270.,56.,2115.,48.)
    # Road lamps and overhead utility drops. Independent of room lighting.
    for j,y in enumerate(range(-10300,12000,3950)):
        x=-8570.
        shell.c('Rail',x,y,1200.,54.,4200.,16)
        shell.rod('Rail',(x,y,2890.),(x+773.,y,3200.),41.)
        shell.b('Slate',x+785.,y,3230.,585.,225.,92.)
        lights.b('Bulb',x+795.,y,3181.,514.,176.,41.)
        if abs(y)<8100.:
            light('Lane   /   '+str(j),(x+1211.,y,-860.),(x+725.,y,3100.),540.,9600.,WARM,c,220.)
        if j%2==1:
            shell.c('Rail',x-380.,y,2050.,88.,5850.,12)
            for w in range(4):
                shell.rod('Cable',(x-370.,y,4480.-w*183.),(x-370.,y+7900.,4480.-w*183.),11.)
    for i in range(76):
        y=r.uniform(-9000.,9000.)
        x=r.uniform(-12200.,-8910.)
        w=r.uniform(50.,122.)
        lights.b(r.choice(('Soft','Office','Ruby','Sodium','Drive','Ember','Window')),x,y,r.uniform(-490.,1500.),w,w*.88,w*.9)
    shell.out('Street elevations',c)
    lights.out('Office windows',c)


def pane(c):
    a=Lots()
    a.b('Night',WALL-54,0.,-633,118.,4440.,627.)
    a.b('Wall',WALL-54,0.,1950,118.,4440.,360.)
    a.b('Grid',WALL+42,0.,-331.,268.,4440.,78.)
    for y in (-2160.,-1210.,-351.,552.,1465.,1930.):
        a.b('Rail',WALL+14,y,744.,92.,54.,2108.)
        a.b('Alu',WALL+61,y-18.,744.,3.5,2.8,2108.)
        for z in (-265.,342.,1320.,1724.):
            a.c('Bolt',WALL+64.,y,z,5.,6.,12,'X')
    for z in (-300.,-241.,1290.,1755.):
        a.b('Rail',WALL+8,0.,z,89.,4430.,42.)
    a.out('Mullions and sill',c,1.)
    b=Lots()
    # One quad. No duplicated glass box surfaces.
    b.v=[(WALL,y,z)for y,z in [(-2160.,-335.),(1940.,-335.),(1940.,1778.),(-2160.,1778.)]]
    b.face(mat('Glass'),0,1,2,3)
    win=b.out('Wired glazing',c)
    win.visible_shadow=False


def furniture(c):
    rng=random.Random(295)
    steel=Lots()
    wood=Lots()
    device=Lots()
    b=Lots()
    lightbox=Lots()
    for x in (-1280.,-52.,1320.,2640.):
        wood.b('Pine',x,1620.,-58.,1200.,693.,56.)
        wood.b('Black',x,1591.,-26.,1160.,602.,6.)
        for v in (-518.,518.):
            for y in (1370.,1912.):
                steel.b('Rail',x+v,y,-488.,43.,43.,820.)
            steel.b('Rail',x+v,1632.,-649.,38.,562.,39.)
        for y in (1364.,1912.):
            steel.b('Rail',x,y,-104.,1095.,42.,47.)
        for j in range(5):
            u=x+258.
            z=-189.-j*140.
            b.b('Grid',u,1604.,z,426.,427.,135.)
            b.b('Slate',u,1385.,z,419.,16.,127.)
            b.b('Alu',u,1372.,z+43.,340.,17.,11.)
            b.b('Bleach',u-111.,1375.,z-11.,100.,4.,27.)
            for k in range(4):
                b.b('Night',u-152.+k*8.,1372.,z-11.,5.,2.,20.)
        for z in (237.,572.,955.,1325.):
            b.b('Grid',x,1817.,z,1138.,288.,33.)
            b.b('Alu',x,1670.,z,1138.,7.,14.)
            for s in (-1.,1.):b.b('Rail',x+s*539.,1870.,z-171.,31.,65.,345.)
            for j in range(9):
                p=x+121.*(j-4)
                h=rng.uniform(102.,187.)
                if rng.random()<.10:continue
                col=rng.choice(('Slate','TinBlue','Fibre','Apricot','Bleach','Gas','Cooler'))
                b.b(col,p,1767.,z+17.+h*.5,114.,213.,h)
                b.b('Grid',p,1767.,z+21.+h,120.,219.,9.)
                b.b('Bolt',p,1657.,z+44.+h*.5,72.,5.,12.)
                if rng.random()<.78:
                    b.b('Line',p,1658.,z+48.,64.,2.,27.)
                    for dx in range(3):b.b('Fibre',p-26.+6*dx,1656.,z+48.,2.,2.,20.)
            if z in (237.,955.):
                lightbox.b('Office',x,1680.,z-17.,1030.,16.,6.)
    for num,x in enumerate((-1150.,-149.,995.,2620.)):
        device.b('Night',x,1445.,-5.,305.,208.,35.)
        device.b('Rail',x,1504.,141.,42.,36.,303.)
        device.b('Black',x,1450.,232.,511.,59.,339.)
        device.b('Scope',x,1419.,232.,474.,5.,282.)
        for i in range(8):
            y=x-187.+i*54.
            for j in range(3):
                device.b('Cooler',y,1416.,148.+j*82.,1.,1.,66.)
                w=rng.uniform(2,42)
                device.b('Ready'if j!=1 else 'Soft',y+5,1414.,145.+j*82.+w/2,38.,3.,w)
        device.b('CoolLED',x-198.,1414.,342.,32.,3.,8.)
        device.b('Ready',x+213.,1418.,80.,7.,4.,2.)
        for i in range(5):
            y=1317.+18*i
            for k in range(16):
                device.b('Black',x-151.+20*k,y,-13.,19.,16.,13.)
        for dx in (-458.,402.):
            p=x+dx
            for i in range(2):
                z=49.+163.*i
                device.b('Bleach',p,1510.,z,195.,212.,147.)
                device.b('Grid',p,1399.,z,172.,11.,128.)
                device.b('Night',p-28.,1391.,z+10.,72.,7.,69.)
                device.b('Ready',p-24.,1387.,z+11.,56.,2.,41.)
                for a in range(2):
                    device.c('Alu',p+51.,1388.,z-19.+a*49.,16.,29.,16,'Y')
                for a in range(4):device.c('Apricot'if a%2 else'Black',p-56.+23*a,1387.,z-37.,8.,27.,12,'Y')
    steel.out('Bays',c,2.)
    wood.out('Oak benches',c,1.7)
    b.out('Small-parts shelves',c,.72)
    device.out('Lab equipment',c,1.)
    lightbox.out('Under shelf LED strips',c)
    for i in range(3):
        x=-1120.+i*1200.
        light('Rack task %d'%i,(x,1630,14),(x,1560,588),800.,278.,(1.,.80,.51),c,64.)


def room(c):
    # A sealed electronics room. The front side is open to camera moves.
    walls=Lots()
    walls.b('Wall',55.,SIDE+91,609.,4800.,182.,3100.)
    walls.b('Night',4110,12.,622.,143.,8550.,3110.)
    walls.b('TinBlue',0.,-4790.,620.,8200.,110.,3110.)
    walls.b('Rail',0.,20.,2178.,8700.,10300.,48.)
    for i in range(-3,6):
        walls.b('Grid',376.*i,SIDE-10.,564.,28.,36.,2950.)
    for i in range(11):
        walls.b('Rail',-650.+i*490.,-1421.,2097.,97.,7250.,106.)
    for i in range(6):
        z=1116.+i*117.
        walls.c('Gas',1800.,SIDE-64.,z,26.,4512.,20,'X')
    walls.out('Machine shop',c,1.2)
    floor=Lots()
    for j in range(-8,4):
        for i in range(-4,7):
            floor.b('Tile',i*665.+216.,j*665.+292.,-921.,661.,661.,41.85)
    floor.b('Grid',0.,0.,-959.,9800.,10200.,42.)
    floor.out('Sealed tiles',c,1.8)
    bays=Lots()
    rng=random.Random(340)
    for x in (-1910.,-1016.,-113.,791.,1695.,2600.,3460.):
        bays.b('Slate',x,-4100.,161.,852.,614.,2110.)
        bays.b('Black',x,-3792.,830.,761.,12.,161.)
        bays.b('Alu',x,-3787.,355.,821.,9.,26.)
        for y in range(12):
            bays.b('Rail',x,-3780.,-62.-y*18.,722.,44.,9.)
        for j in range(7):
            u=x-310.+101.*j
            bays.b('Ember'if j==3 else 'Ready',u,-3784.,854.,31.,8.,12.)
    for y in range(-3370,2040,820):
        bays.b('Night',3530.,y,206.,793.,806.,2180.)
        for j in range(10):
            z=-769.+j*204
            bays.b('Grid',3096.,y,z,80.,780.,189.)
            bays.b('Black',3051.,y,z,14.,673.,148.)
            for k in range(4):
                bays.b('Rail',3037.,y+30.,z+20.-k*18.,19.,515.,9.)
            for i in range(5):
                l=rng.choice(('BlueHour','Ready','Ember','Sodium','Dusk','NightGlass'))
                bays.c(l,3043.,y-279.+13.*i,z+57.,3.8,17.,10,'X')
    bays.out('Industrial cabinets',c,1.)
    sign=Lots()
    sign.b('Black',175.,1864.,1430.,1050.,168.,274.)
    sign.b('Slate',175.,1772.,1430.,1040.,28.,265.)
    sign.b('Ember',-273.,1756.,1430.,18.,6.,140.)
    sign.out('Cell identifier',c,3.)
    text('Night   /   Cell mark','A 3 5 0    /    0 1',(202.,1752.,1432.),114.,mat('Office'),c,rotation=(pi/2,0,0))
    furniture(c)
    # Soft practicals seen from either side. Keep above the vision head.
    lit=Lots()
    for y in (-2830.,-1540.,-518.,944.):
        for x in (-1195.,688.,2510.):
            lit.b('Bolt',x,y,1743.,1490.,134.,60.)
            lit.b('Bar',x,y,1709.,1460.,116.,12.)
            for u in (-590.,590.):lit.c('Black',x+u,y,1956.,4.,420.,8)
    lit.out('Suspended task luminaires',c,3.)
    strips=Lots()
    for x in (-1530.,-428.,970.,1860.,2640.):
        strips.b('Grid',x,1580.,922.,46.,66.,1265.)
        strips.b('Window',x,1544.,920.,16.,10.,1200.)
    strips.out('Bench standards',c,2.5)


def lighting(sc,c):
    sc.world=bpy.data.worlds.new('A350 / After hours')
    sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value=DARK
    bg.inputs['Strength'].default_value=.56
    # The strip luminaires create long highlights on glossy materials.
    target=(0.,81.,192.)
    banks=[
      ('Roof silk',(356.,-387.,1380.),1000.,286.,2180.,(.93,.97,1.)),
      ('Window edge',(-1140.,564.,792.),1080.,164.,2380.,(.49,.72,1.)),
      ('Pale kicker',(-783.,-702.,652.),703.,100.,1120.,(.80,.91,1.)),
      ('Front card',(1180.,-703.,865.),933.,397.,1700.,(1.,.85,.68)),
      ('Warm strip',(282.,1033.,805.),570.,166.,1650.,(1.,.67,.36)),
      ('Cool narrow',(1105.,345.,288.),630.,148.,473.,(.71,.84,1.))]
    for label,where,sz,wide,e,col in banks:light('Night   /   '+label,target,where,sz,e,col,c,wide)
    light('Cabinet front',(-80.,-90.,-450.),(415.,-1180.,-163.),743.,775.,(.77,.87,1.),c,269.)
    light('Cubby',(-400.,195.,-515.),(-898.,288.,-138.),522.,334.,(.61,.74,1.),c,166.)
    light('Through glass',(-1800.,-75.,290.),(-2080.,-230.,1344.),2144.,1760.,(.49,.65,1.),c,346.)
    light('Street sodium',(-2550.,835.,-572.),(-2962.,1052.,982.),394.,2150.,(1.,.46,.22),c,174.)
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.0


def build(sc):
    no=[o for o in sc.objects if o.type=='LIGHT'or o.name=='Infinite cove']
    assert len(no)>=8 and any(o.name=='Infinite cove'for o in no)
    for o in no:bpy.data.objects.remove(o,do_unlink=True)
    group=coll('A350    /    After hours   •   Décor only')
    palette()
    glazing()
    room(coll('Set   |   Optics room',group))
    pane(coll('Set   |   Outside glass',group))
    city(coll('Set   |   Lane',group))
    lighting(sc,coll('Set   |   Area lights',group))
    return group
