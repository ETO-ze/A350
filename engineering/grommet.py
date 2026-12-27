"""Front/back cable boots. Slot each boot down to its free edge, with removable saddle below it."""
from .geometry import *
from .console import PORTS,LOCATION,RIM
# clear envelope width, top elevation. Each is a split gland insert, not a seal.
FAMILIES={(14,26):('E31',6.8,19.0),(21,32):('E32',10.,21.),(20,32):('E33',10.,21.),
          (22.5,28):('E34',9.,19.5),(22,32):('E35',10.,21.),(33,34):('E36',11.5,21.),
          (32,34):('E37',11.5,21.),(15,27):('E38',7.,19.),(28,33):('E39',13.5,22.)}
def guard(w,z):
    code,d,ctr=FAMILIES[w,z]
    hw=w/2
    # Nominal wall 3.2. Channel 3.55, centre pad clears slot by 0.25 per side.
    # Only the upper corners see fillets on the receptacle. Round lower corners as well.
    inner=rect(-hw+.25,hw-.25,4.78,z-.27,2.8,-1.91,1.91)
    a=join(inner,*[rect(-hw-1.06,hw+1.06,4.78,z+1.08,3.2,s,t)for s,t in[(-3.17,-1.775),(1.775,3.17)]])
    a=cut(a,cyl(d/2,-4,4,0,ctr),box(-.54,.54,3.,ctr,-4,4))
    return Part(code,'开口护线套 '+str(w)+' / Φ'+str(d),a,'TPU','252933','FDM',
                f'黑色 95A。口宽 {w}，穿线中心高 {ctr}，下开槽 1.08。试片先测卡槽 3.55。')
# Elevation at the strap centre from the tray underside, slope toward the outlet.
LAND={'E42':(16.94,.146),'E43':(21.6,-1.14),'E44':(24.22,-1.41),'E45':(25.4,-1.40)}
def select_saddle(key,w):
    if w<20:return 'E41'
    if key.startswith('S2-'):return 'E43' if key.endswith('-3')else 'E42'
    return 'E45' if 'back' in key else 'E44'
def perch(code):
    w=6.35 if code=='E41' else 10.
    if code=='E41':
        a=rect(-w/2,w/2,-4.75,4.75,1.,0,14.)
        a=cut(a,move(cyl(3.6,-6,6,0,15.6),YP))
        note='凹槽向上。'
    else:
        z,s=LAND[code];z-=4
        a=rect(-w/2,w/2,-4.75,4.75,1.,0,32.)
        a=cut(a,move(path((-6,z-6*s),[(6,z+6*s),(6,34),(-6,34)],-8,8),XP))
        note=('高边朝外。' if s>0 else '高边朝板。')+'面向线束的上下棱去毛刺。'
    return Part(code,{'E41':'直流','E42':'总线','E43':'离散','E44':'阀组','E45':'传感'}[code]+'束线鞍座',a,'PETG','282b31','FDM',
                note+'梳齐后垫软衬，用 2.5 mm 穿板扎带固定。保留接插件服务环。')
def fit(A):
    boots={};saddles={};cables=[]
    for label,x0 in LOCATION.items():
        for word,sign in [('front',-1),('back',1)]:
            for j,(x,w,z)in enumerate(PORTS[label][word]):
                plug,dia,cz=FAMILIES[w,z]
                if plug not in boots:boots[plug]=guard(w,z)
                key=label+'-'+word+'-'+str(j+1)
                land=select_saddle(key,w)
                if land not in saddles:saddles[land]=perch(land)
                A.stage='04 | '+label+' 壳体护线'
                A.put(boots[plug],T=offset(x0+x,sign*72.4,0)@YP,name='Boot-'+key)
                A.stage='03 | '+label+' 线鞍'
                A.put(saddles[land],T=offset(x0+x,sign*60.25,4)@rz(0 if sign==1 else 180),name='Saddle-'+key)
                cables.append([key,plug,land,round(x0+x,4),sign*72.4,cz,dia,w,z,round(z-4.45,4)])
    A.exit_table=cables
