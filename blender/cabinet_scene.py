"""Assembly visual with exact panel datums and cable bends.
Terminal face details and last-centimetre fan-outs inside CP01 are explanatory.
The sheet coordinates and supplier drawings control fabrication.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core import *
from wiring import rope
from electronics import Body
import console_scene
def prepare_patch():
    sc,cams,top,loom=console_scene.studio('patch')
    prev=next(c for c in sc.collection.children if c.name.endswith('Studio'))
    for o in list(prev.objects):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(prev)
    root=next(o for o in sc.objects if o.name.endswith('service chassis'))
    tray=next(o for o in sc.objects if o.get('part')=='R01')
    bpy.data.objects.remove(tray,do_unlink=True)
    sc.name='A350    /    UTILITIES'
    return sc,root
def place_label(k,s,x,y,z,size,m,c,root,angle=0):
    a=text(k,s,(x,y,z),size,m,c,root,angle)
    a['annotation']='Identification, no machining'
    return a
def detail(a,c,root,d):
    k=a['ref'];code=a['code'];b=Body()
    (u,v,l),(U,W,Z)=a['box'];w=U-u;h=W-v
    x=(u+U)/2;y=(v+W)/2;z=Z+.01
    def block(m,X,Y,w,h,t=.24,d=0.):b.block(m,x+X,y+Y,z+t*.5+d,w,h,t)
    def disc(m,X,Y,r,t=.22,d=0.):b.tube(m,x+X,y+Y,z+d+t*.5,r,t,16)
    def mark(s,X,Y,sz,m='White',angle=0,g=.72):
        place_label(k+'   /   ID',s,x+X,y+Y,z+g,sz,m,c,root,angle)
    if k in d['ducts']:
        vertical=d['ducts'][k][0]=='V'
        p=h if vertical else w
        # Serial identification strips are attached only to the removable lid.
        for t in (-1,1):
            if vertical:block('Slate',t*(w/2-1.4),0,1.,p-.6)
            else:block('Slate',0,t*(h/2-1.4),p-.6,1.)
        off=20.-p/2 if p>100 else 0
        if vertical:block('Ivory',0,-off,12,24)
        else:block('Ivory',off,0,24,12)
        mark(k,0 if vertical else off,-off if vertical else 0,7.,'Ink',90 if vertical else 0)
        sub={'C81':'FIELD   •   DATA','C82':'24 V   /   CONTROL','C83':'48 V   /   AXES','C84':'24 + 12 V   /   CTRL',
            'C85':'48 V   /   BUS','C86':'24 V   /   BUS','C87':'A350    /    PATCH','C88':'48 V   /   DC','C89':'I/O   LEFT','C90':'I/O   RIGHT'}
        mark(sub[k],0,0,6.6,'Ivory',90 if vertical else 0)
    elif k in d['rail']:
        if code in ('PS24','PS48','DC12'):
            block('White',0,0,w-.8,h-.8)
            block('Navy',0,h*.14,w-.8,h*.22,.34)
            block('Polar',0,h*.14+.09*h,w-.8,1.,.46)
            mark({'PS24':'24 V','PS48':'48 V','DC12':'12'}[k],0,h*.14,min(8.,w*.26))
            mark(k,0,-4,min(w*.17,6.),'Basalt')
            for i in range(12):block('Ash',0,-h*.41+i*2.,w-5.,.7,.28)
            for i in [-1,1]:
                block('Ash',i*w*.24,h*.39,w*.41,12,.42)
                disc('Tin',i*w*.24,h*.39,min(3,w*.11),.52)
                block('Ink',i*w*.24,h*.39,.6,3.4,.62)
            disc('Ink',.25*w,-h*.142,2.,.51);disc('Spruce',.25*w,-h*.142,1.34,.62)
        elif code=='CF':
            block('Ivory',0,0,w-.45,h-.8,.22)
            block('Sterling',0,0,w-1.3,h*.6,.45)
            block('Ash',0,6,w-4,12,.6)
            block('Ruby'if k[1]=='M'else'Navy',0,-9,w-2,11,.55)
            mark(k,0,6,5.3)
            mark(str(d['fuses'][k])+'A',0,-9,4.75)
            for i in [-1,1]:
                disc('Ink',0,i*35,4.1,.33);disc('Tin',0,i*35,3.36,.45)
                block('Basalt',0,i*35,.91,4.5,.58)
        elif code=='PLC':
            block('Ash',0,-7,w-.5,38,.38)
            block('Ivory',0,17,w-.65,20,.33)
            block('Amber',0,-21,w-.8,3,.58)
            mark(k,0,17,3.7,'Ink',90)
            for t in [-1,1]:disc('Ink',0,33*t,1.82,.34);disc('Tin',0,33*t,1.37,.41)
        elif code=='TG':
            # P-CO sits above the two internally common pairs.
            block('Navy' if k=='RW4'else 'Ruby',0,0,4.73,23.5,.42)
            mark('RW4  1K0'if k=='RW4'else'RW8  1K5',0,0,2.72,'White',90)
            for sign in (-1,1):
                for yy in (36.,25.):
                    disc('Ink',0,sign*yy,1.41,.32,-34.5)
                    block('Amber',0,sign*(yy-4.),2.35,3.6,.34,-34.5)
                block('Navy' if sign<0 else 'Ruby',0,sign*40.,3.8,1.7,.31,-34.5)
        elif code=='REF':
            for sg in [-1,1]:
                disc('Ink',0,15.2*sg,1.3);block('Amber',0,10.5*sg,1.85,4.55)
            block('White',0,0,w-.3,12)
            mark(k.split('.')[-1]if '.'in k else k,0,0,2.6,'Ink',90)
        elif code.startswith('PT'):
            block('Ivory',0,0,w-5,9)
            mark(k,0,0,5.,'Ink')
            for i in range(6):
                for sg in ((1,) if code=='PT6' else (1,-1)):
                    disc('Ink',4.*(i-2.5),sg*10,1.57)
                    block('Amber',4.*(i-2.5),sg*16,2.9,4.2)
            if code!='PT6':
                disc('Ink',0,-20,2.12)
                block('Amber',0,-25,4.,3.)
            else:
                for i in range(6):mark(str(i+1),4.*(i-2.5),-9,2.67,'Ivory')
            if code!='PT6':disc('Ink',0,-23,2.66)
    elif k in ['DSR','RD']:
        if k=='DSR':
            for j in range(14):block('Basalt',-43+j*6.6,26,3.7,89,.66)
            block('Graph',0,-46,93,40,.5)
            mark('DSR',0,-42,12.)
            mark('DC    /    SHUNT',0,-56,5.3,'PaleGold')
    elif code in ('V52','V32'):
        block('Steel',9.,0,w*.37,h*.61)
        for j in range(4):block('Ink',w/2-12.,j*4-6,10,2.1)
        block('Polar',-w*.5+23,0,12,20)
        disc('Amber',-w*.5+23,0,3.5,.56)
        mark(k,8.,0.,11.,'Ink')
    elif code in ['SOCKA','MSSD']:
        block('Graph',0,0,w-.6,h-.6)
        disc('Ink',0,.28*h,3.3,.33)
        disc('Steel',0,.28*h,1.98,.42)
        block('Rubber',0,.28*h,.55,3,.55)
        block('Ivory',0,-.19*h,w-5,10.7,.47)
        mark(k.split('-')[-1],0.,-.19*h,5.8,'Ink')
    elif code=='FR8':mark('MAN',0,16.,6.,'Ink')
    elif code=='VN07':
        block('Navy',-2,4,10,36,.4)
        mark(k,-2,4,6.,'Ivory',90)
    elif code in ('CP01','CP02'):
        if code=='CP01':
            mark('A350    /    POWER',-263.,-278.,9.,'PaleGold')
            mark('CONTROL',346.,-280.,9.,'Ivory')
            mark('X51   /   01                     16      REF',-273.,213.,4.2,'White')
            for t in [-1,1]:
                block('Ruby',t*215,0,3,547)
                block('Champagne',t*218,0,1,547)
        else:
            mark('A350   /   AIR',-153,-260,9.,'PaleGold')
            mark('LOCK   /   RELEASE',101,140,6.,'White')
            for j in [3,4]:
                mark('VAC   /   0'+str(j),126,22.-187.*(j-3),7.,'PaleGold')
            block('Ruby',-45,-88,2,330)
            block('Champagne',-42,-88,1,330)
    elif code=='EXT':
        block('Ruby',0,0,w-5,1.5)
        mark('SITE',0,18,17.,'PaleGold')
        mark('KQ     /     KOK',0,-17,9.)
        mark('RESERVED',0,-57,5.4)
        for sg in (-1,1):
            block('Ash',sg*(w*.5-6),0,2.,h-13)
            block('Ash',0,sg*(h*.5-6),w-11,2.)
    if b.v:
        t=piece('Face  ·  '+k,b,c,root,.052)
        t['annotation']='Face details are illustrative only'
def finishes():
    for name,col,m,r in [('Navy','194866',.15,.39),('Slate','526A82',.13,.39),('Graph','2C3642',.5,.44),
        ('Sterling','C0C1BE',.2,.47),('Spruce','1C6951',.12,.32),('Trunk','5E7C99',.06,.40),
        ('Backer','464F5B',.55,.39),('Tee','2F7193',.1,.39),('Sense','B5C3CD',.24,.38)]:
        material(name,col,m,r)
def fanout(d,c,root):
    # Visible insulated ends only. A smooth guide joins the nominal wire
    # entry to the removable duct lid. It does not define a drilled port.
    ink={'白':'Ivory','棕':'PVC-Br','蓝':'PVC-B','红':'PVC-R','黑':'Ink','黄':'PVC-Y','橙':'Amber'}
    for tag,wire,peer,group,style,u,v,n,lane,dist in d['terminal']:
        if wire=='空' or wire.startswith('EQ-')or lane in ('LACE','BOND')or tag.startswith(('PD4','PROT','S2.')):continue
        u,v,n=float(u),float(v),float(n)
        bank=tag.split('.')[0]
        if bank in ('KOK','KQ'):continue
        if bank=='X51'and tag.endswith('I'):continue
        way,a,b,L,desc=d['ducts'][lane]
        if way=='U':q=(min(a+L/2-5,max(a-L/2+5,u)),-b,34)
        else:q=(a,-min(b+L/2-4,max(b-L/2+4,v)),30)
        p=Vector([u,-v,n]);dest=Vector(q)
        if tag in d['cr4']:
            guide=d['cr4'][tag]
            assert guide['wire']==wire
            obj=rope('Entry   /   '+wire+'  '+tag,guide['points'],guide['OD']/2,ink[style[-1]],c,root,3)
            obj['type']='CR4 nominal entry';obj['wire']=wire;obj['terminal']=tag;obj['other']=peer
            continue
        if bank in ('DSR','RD'):z0=Vector([u-5,-v,n+3])
        elif bank.startswith(('FM','FU','DC12','PS24','PS48','K')):
            diff=14 if -v<q[1] else -14
            z0=Vector([u,-v+diff,n+2])
        else:
            if bank.startswith(('X','B','VM','REF')):z0=p+Vector([0,0,16])
            else:z0=p+Vector([0,0,4])
        z1=dest+(p-dest)*.26;z1.z=max(30,n+6)
        path=[]
        for j in range(20):
            a0=j/19.;t=1-a0
            path.append(t**3*p+3*t*t*a0*z0+3*t*a0*a0*z1+a0**3*dest)
        mat=ink.get(style[-1:],'Ash')
        if tag.startswith('X51'):mat='PVC-Br'if '.1' in style or style.startswith('芯 1')else 'Ink'
        r=1.86 if '2.5'in style else 1.32 if '1.5'in style or '18'in style else .88
        o=rope('Lead   /   '+wire+'  '+tag,path,r,mat,c,root,2)
        o['type']='schematic cabinet lead';o['wire']=wire;o['terminal']=tag;o['other']=peer
def build_assembly(d,base):
    owners={};tops={}
    for k,group in d['cells'].items():
        top=coll(k+'   |   '+('DC / CONTROL'if k=='CP01'else'PNEUMATICS'))
        base_node=pivot(k+' / plate frame',top);base_node.matrix_basis=mat4(d['poses'][k])
        owners[k]=base_node;tops[k]=top
        models=coll('01   |   Plate & devices',top)
        inserts=coll('02   |   Threads',top)
        labels=coll('03   |   Face legends',top)
        for a in group:
            nm=a['ref'];code=a['code'];kind=a['kind']
            mat={'CP01':'Backer','CP02':'Backer','R01-V':'Basalt','EXT':'Graph','RH005':'Champagne','DSR':'Graph',
                'VN07':'Steel','VPEV':'Sense','PEV':'Sense','FR8':'Steel','QST4':'Tee','QST6':'Tee','CA4':'Champagne'}.get(code)
            if nm in d['ducts']:mat='Trunk'
            if kind=='fastener':mat='Oxide'
            if nm.startswith('PORT-'):mat='Champagne' if code=='2307' else 'Nickel'
            if nm.startswith('CR'):mat='Steel'if code!='CR7'else 'Champagne'
            if not mat:mat=material('CP | '+a['col'],a['col'],.13,.43,.1)
            t=solid(nm+'   /   '+code,a['v'],a['f'],mat,inserts if kind=='fastener'else models,base_node,
                    .0 if code in ('CP01','CP02')else .09 if kind=='fastener'else .17 if kind=='machined'else .49,
                    smooth=code not in ('CP01','CP02'))
            t['ref']=nm;t['cabinet']=k;t['role']=kind;t['source_id']=code
            detail(a,labels,base_node,d)
        if k=='CP01':
            base.parent=base_node;base.matrix_basis=mat4(d['patch'])
            fanout(d,coll('04   |   Lead guide, symbolic',top),base_node)
    flow=coll('05   |   Air hoses',tops['CP02']);field=coll('06   |   Gland leads',tops['CP02'])
    for a in d['pipes']:
        n=a['id']
        material('PU | '+a['clr'],a['clr'],.03,.39,.20)
        t=rope(n+'   /   '+' — '.join(a['ends']),a['p'],a['OD']*.5,'PU | '+a['clr'],
               field if n.startswith('HA-')else flow,owners['CP02'],4)
        for k in ['id','OD','L','R']:t[k]=a[k]
        t['role']='field_curve'
    return owners,tops
def shoot(sc,owners,tops):
    art=coll('90   |   Photo studio')
    target=(-30,60,-417)
    light('Silk / body',target,(-695,-1030,443),1100,4800,(1.,.94,.84),art,800)
    light('Edge / body',target,(745,-465,-184),615,1700,(.8,.87,1.),art,1070)
    light('Edge / air',(-360,215,-451),(-984,887,250),788,3500,(.85,.92,1.),art,600)
    light('Fill / lower',target,(-760,-716,-1115),611,940,(.93,.94,1.),art,510)
    stage(sc,art,-805,90000)
    views=[
      ('Cabinet',(-195,-1780,-93),(0.,-5.,-450.),61.,1220.,1.59),
      ('CabinetAir',(-1645.,138.,-280.),(-357.,257.,-410.),65.,831.,1.08),
      ('CabinetPair',(-2060.,-1445.,312.),(-20.,172.,-450.),72.,1515.,1.44),
      ('CabinetDC',(0.,-1760.,-450.),(0.,0.,-450.),61.,1160.,1.72),
      ('CabinetRelay',(307.,-805.,-200.),(398.,-33.,-277.),65.,234.,1.39),
      ('CabinetControl',(-304.,-634.,-173.),(-3.,25.,-442.),55.,None,1.38)]
    cams={name:(camera('Camera   |   '+name,pt,ctr,art,f,w),ratio)for name,pt,ctr,f,w,ratio in views}
    return cams
def main():
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    proof='proof'in args;shots=set(args)-{'proof','write'}
    sc,base=prepare_patch()
    finishes();d=getdata('cabinet');owners,tops=build_assembly(d,base)
    cameras=shoot(sc,owners,tops)
    sc.camera=cameras['CabinetPair'][0];sc.render.resolution_x=1812;sc.render.resolution_y=1200
    sc['note']='CP01 + CP02. SI units. All terminal face details and last-centimetre leads are explanatory. No enclosure or mains.'
    sc.frame_set(1)
    if not proof or 'write'in args:write(sc,'A350-Cabinet.blend')
    patch=next(c for c in sc.collection.children if c.name.endswith('Console root'))
    for name,(cam,ratio)in cameras.items():
        if shots and name not in shots:continue
        patch.hide_render=tops['CP01'].hide_render=name=='CabinetAir'
        tops['CP02'].hide_render=name not in ('CabinetAir','CabinetPair')
        width=950 if proof else (2000 if name=='CabinetAir'else 2360)
        render(sc,cam,name,width,2*round(width/ratio*.5),12 if proof else 64,proof,1)
if __name__=='__main__':main()
