"""Prepare real assembly meshes and translation vectors for the illustrated manual.

The separated views are for part identification. Travel is exaggerated and
some stacks are splayed. Follow the tabulated order for actual assembly.
"""
import gzip,json
from .sequence import Plan,OUT
from .validation import state
from .export import OUT as MEC,triangles
from .projection import read_step
from .geometry import I
from a350.spec import ROOT
from a350.kinematics import offset,frames,vertical
import numpy as np
from fnmatch import fnmatchcase
BUILD=ROOT/'build'/'blender'
# Chapter / work instructions / camera sight (towards camera)
# Each stack line is translation vector in millimetres, printed callout, object list.
DATA="""
# 台面与支柱 | W1 W2 | 1.18 -1.39 1.2
0 0 0 | W01 | W01
0 0 -46 | W21 | W21-*
0 0 40 | W22 | W22-*
0 0 -111 | W30 | W30
0 0 -61 | G-P0 | G-P0
0 0 5 | G-D | G-D1 G-D2
0 0 126 | G-V | G-V
0 0 49 | | W01.3? W01.4[0-4]
0 0 -35 | | W01.6[3-6]
# 驱动底架 | B1 B2 B3 B4 B5 | 1.5 -2.2 1.06
0 0 -42 | B01 | B01
0 0 -66 | | B01.0[5-8]
0 0 -9 | B02 | B02-*
0 0 20 | J1 | J1S J1R M1
0 0 49 | B03 | B03
0 0 69 | | B03.0[1-4] B03.1[4-9]
0 0 101 | B04 | B04 B04.0*
0 0 134 | RU85 | RU85-I RU85-O
0 0 173 | | RU85-O.0*
# 左工具座   /   T1 | D1 | 1.34 -2.02 1.05
0 0 0 | D01 | T1-stand
0 0 -30 | | T1-stand.0[56] T1-stand.09 T1-stand.10
0 0 36 | D02 | T1-pin*
-45 0 19 | D03 | T1-eye
-45 0 65 | D04 | T1-SEN
-45 0 40 | | T1-nut*
0 0 18 | | T1-stand.0[1-4]
# 右工具座   /   T2 与双座定位 | D2 D3 | -1.34 -2.02 1.05
0 0 0 | D01 | T2-stand
0 0 -30 | | T2-stand.0[5-8]
0 0 36 | D02 | T2-pin*
45 0 19 | D03 | T2-eye
45 0 65 | D04 | T2-SEN
45 0 40 | | T2-nut*
0 0 18 | | T2-stand.0[1-4]
# 分体护罩与基座 | B5C B6 | 1.45 -.76 1
0 0 0 | B01 | B01 B01.0[5-8]
0 0 0 | B02 | B02-*
0 0 0 | J1 | J1S J1R M1
0 0 0 | B03 | B03 B03.0[1-4] B03.1[4-9]
0 0 0 | RU85 | RU85-I RU85-O B04 B04.0* RU85-O.0*
0 -106 0 | K01 | K01
0 -148 0 | K03 | K03
0 110 0 | K02 | K02
0 -106 35 | | K01.0*
0 110 35 | | K02.0*
0 0 32 | | B01.0[1-4]
# 十字滑盘与肩座 | B7 B8 B9 | 1.78 -1.43 1.09
0 0 -43 | RU85 | RU85-I RU85-O B03
0 0 -43 | B04 | B04
0 0 0 | B05 | B05
0 0 39 | B06 | B06
0 0 90 | A11 | A11
0 0 6 | | B06.09 B06.1?
0 0 69 | | B06.0[1-8]
70 0 90 | A13 | A13
102 0 90 | | A13.0*
# 肩与肘 | H1 H2 H3 H4 | 1.6 -.88 1.06
-97 0 0 | J2 | J2S J2R M2V M2D
-48 0 0 | A11 | A11
-30 0 0 | | A11.0*
-3 0 0 | A12 | A12
38 0 0 | A21 | A21
75 0 0 | | A21.0[1-6] A21.09 A21.1[0-6]
-32 0 0 | J3 | J3S J3R M3
101 0 0 | A22 | A22
142 0 0 | A31 | A31
178 0 0 | | A31.0[1-6]
# 滚转传动 | R1 R2 R3 R4 | 1.45 .92 .91
0 -63 0 | J4 | J4S J4R M4
0 -23 0 | A32 | A32
0 -9 0 | | A32.0*
0 10 0 | A34 | A34 A34.0*
0 34 0 | A33 | A33
0 61 0 | RU42 | RU42-O RU42-I
0 87 0 | | RU42-O.0*
0 110 0 | A35 | A35
0 149 0 | A41 | A41
0 174 0 | | A41.0*
# 前臂与腕背梁 | R5 R6 R7 | 1.45 .9 1.05
51 0 0 | A31 | A31
75 0 0 | | A31.08 A31.09 A31.1*
0 0 0 | J4 | J4S J4R M4
0 0 0 | A32 | A32 A32.0*
0 0 0 | RU42 | RU42-O RU42-I A33 RU42-O.0* A34 A35 A34.0*
0 0 0 | A41 | A41 A41.0*
-38 0 0 | A42 | A42
-67 0 0 | | A42.0*
48 0 0 | J5 | J5S J5R M5
# 腕侧板与尾座 | F1 F2 F3 F4 | 1.07 -1.37 .84
-40 0 0 | J5 | J5S J5R M5
-6 0 0 | A51 | A51
31 0 0 | A52 | A52
61 0 0 | | A52.0*
0 32 0 | A53 | A53
0 12 0 | | A53.0*
0 72 0 | J6 | J6S J6R M6
-38 32 0 | A54 | A54
-58 32 0 | | A54.0*
# 腕端法兰与原厂快换 | F5 F6 F7 F8 | 1.68 .8 .92
0 -34 0 | J6 | J6S J6R
0 7 0 | A61 | A61
0 25 0 | | A61.0*
0 -25 -14 | A62 | A62
0 -52 -14 | | A62.0*
0 47 0 | 销组 | SIP-P1 SIP-P2
0 76 0 | M01 | M01
0 106 0 | | M01.0*
0 139 0 | QC-M | QC-M M8M MC-*
# 腕部回环与末端压盖 | L1 | -1.16 .8 .58
0 0 0 | J6 | J6S J6R M6 A53
0 0 0 | A54 | A54 A54.0*
0 0 0 | A62 | A62 A62.0* A61 A61.0*
0 0 0 | QC-M | M01 QC-M M8M MC-*
0 36 0 | K24 | K24
0 66 0 | | K24.0*
0 36 0 | K26 | K26
0 66 0 | | K26.0*
0 0 -51 | M8 | M8-cable-main
# 上臂护甲与分体线夹 | L2 L3 | -1.1 -.54 .85
0 0 0 | A21 | A21
32 0 0 | K11 | K11
72 0 0 | K12 | K12
101 0 0 | | K12.0*
-21 0 0 | K13 | K13-*
-59 0 0 | K14 | K14-?
-81 0 0 | | K14-?.0*
0 0 0 | A42 | A42
-25 0 0 | K15 | K15
-60 0 0 | K16 | K16
-87 0 0 | | K16.0*
# 回转段与固定端 | L5 L6 | -1.33 -1.76 1.5
0 0 0 | B01 | B01 B02-* B03 J1S J1R
0 0 0 | 罩 | K01 K02 K03 M1
0 0 0 | 台 | B06 A11 RU85-O RU85-I B04 B05
0 0 0 | A13 | A13
0 0 32 | K19 | K19
0 0 64 | | K19.0*
0 0 -21 | W22 | W22-*
0 0 1 | K21 | K21-?
0 0 32 | | K21-?.0*
-40 0 0 | K17 | K17-?
-40 0 36 | K18 | K18-?
-40 0 78 | | K18-?.0*
# 上料盘与落料盘 | N1 N2 | .08 -1.8 2.67
0 0 0 | 台面 | W01
0 0 20 | W02 | Mark?
0 0 40 | W11 | Nest-T1-?
0 0 40 | W12 | Nest-T2-?
0 0 85 | W03 | Mark??
0 0 80 | | Nest-T?-?.0*
# 相机立柱与悬梁 | V1 V2 V3 | 1.68 -1.06 .92
0 0 -53 | V01 | V01
0 0 -91 | | V01.0[5-8]
0 0 -15 | | V01.0[1-4]
0 0 0 | V02 | V02
0 -91 0 | V03 | V03
0 66 0 | | V02.0*
0 48 0 | V07 | V07-?
0 105 0 | V08 | V08-?
0 151 0 | | V08-?.0*
# 相机与照明 | V4 V5 V6 V7 V8 | 1.44 -.67 .81
0 29 0 | V03 | V03
0 -8 0 | V04 | V04
0 -33 0 | | V04.0[1-4]
0 10 0 | | V04.0[5-7]
0 -60 0 | CAM | CAM
0 -60 -19 | OPT | OPT
0 29 -29 | V06 | V06-?
0 29 -82 | V05 | V05
0 29 -50 | | V05.0[1-4]
0 29 -110 | | V05.0[5-8]
0 29 -134 | LDR | LDR
# T1 气爪与钩指 | G1 G2 G3 G4 G5 | 1.3 -2.4 .82
0 0 81 | T1-QC | T1-QC T1-M8 T1-5
0 0 56 | M03 | T1-pilot T1-D
0 0 35 | M02 | T1-S
0 0 14 | | T1-S.0*
0 0 6 | | T11.06 T11.07
0 0 -15 | T11 | T11 T1-flag
0 0 -31 | | T11.0[1-4]
0 0 -58 | MH16 | MH16 T1-A T1-C T1-O slide-L slide-R
-32 0 -75 | T12 左 | hook-L
32 0 -75 | T12 右 | hook-R
-53 0 -75 | | hook-L.0*
53 0 -75 | | hook-R.0*
0 -26 81 | M8 | T1-M8-tail
33 0 11 | AT1 | AT1
# T2 双吸盘 | U1 U2 U3 U4 U5 U6 | 1.08 -1.9 .83
0 0 91 | T2-QC | T2-QC T2-M8 T2-3 T2-4
0 0 65 | M03 | T2-D T2-pilot
0 0 43 | M02 | T2-S
0 0 21 | | T2-S.0*
0 0 13 | | T21.06 T21.07
0 0 -10 | T21 | T21 T2-flag
0 0 -28 | | T21.0[1-4]
0 0 -40 | T22 | T22-?
0 0 -78 | T23 | T23
0 0 -104 | | T23.0*
-22 0 -78 | ZP 左 | pad-1 pad-1-*
22 0 -78 | ZP 右 | pad-2 pad-2-*
-22 0 -54 | 接头 | T2-B3
22 0 -54 | | T2-B4
0 -26 91 | M8 | T2-M8-tail
-82 7 6 | AT3 | AT3
82 7 6 | AT4 | AT4
# 托片与分级试重 | P1 P2 P3 Z1 | 1.25 -2.1 1.6
0 0 0 | P01 | P01
0 0 22 | P02 | P02
0 0 -18 | | P01.0*
0 0 25 | P11 | P11
0 0 43 | P12 | P12
0 0 63 | | P12.0*
0 0 18 | P16 | P16-F1 P16-B1
0 0 30 | | P16-*.0?
29 63 9 | P14 | P14-F P14-B
29 63 23 | P15 | P15-F P15-B
24 -48 -39 | P03 | P03
# 双仓底板与隔离柱 | E1 | 1.3 -1.87 -.91
0 0 0 | E01 | E01
0 0 -52 | | E01.0[1-4] E01.06 E01.08 E01.09 E01.1[0-3] E01.15
0 0 39 | HS10 | Stand-*-10-?
0 0 39 | HS45 | Stand-S2-45-[13] Stand-FIO-45-[02]
# 导轨、端子与底板 | E2 E3 E4 | .83 -1.49 1.51
0 0 -30 | R01 | R01 Foot-*
0 0 -62 | | R0?-nut*
0 0 20 | R02 | R02
0 0 20 | R03 | R03
0 0 48 | | R0[23].0*
0 0 85 | 端子 | X*
0 0 19 | R04 | *-riser
0 0 64 | E01 | E01
0 0 105 | 支柱 | Stand-*-??-?
0 0 -54 | | R01.0*
# 双仓控制板 | E5 E6 | .63 -1.65 1.32
0 0 0 | E01 | E01
0 0 0 | 支柱 | Stand-*-??-?
0 0 0 | 线鞍 | Saddle-*
0 0 62 | S2 | S2
0 0 62 | FIO | FIO
0 0 96 | | S2.0* FIO.0*
0 0 26 | 护套 | Boot-*
# 分仓合盖 | E7 E8 E9 | .8 -1.8 1.18
0 0 0 | E01 | E01 Stand-*-??-? Boot-* Saddle-*
0 0 0 | S2 | S2
0 0 0 | FIO | FIO
0 0 67 | E11 | E11
0 0 67 | E12 | E12
0 0 102 | E21 | Lens-*
0 0 129 | E22 | Trim-S2 Trim-FIO
0 0 158 | | Trim-*.0* E11.0* E12.0*
0 0 48 | | M3washer-* Nut-*
"""

def add_details(d,F):
    from a350.bench import PASS
    def add(code,n,f,T,mat,desc):
        if code not in d['parts']:
            s=read_step(f);v,faces=triangles(s)
            d['parts'][code]=dict(title=desc,cmf=mat,material='参考',process='试制',weight_g=0.,note='',
                 v=np.rint(v.astype(float)*10000).astype(int).tolist(),f=faces.tolist())
        d['items'].append(dict(part=code,id=n,T=T.tolist(),frame='0',stage='14'))
    bench=ROOT/'wiring'/'Cell'/'Bench'
    add('W30','W30',bench/'W30.step',I,'Steel','台架接口示意')
    for k,(x,y,*_)in PASS.items():
        a='G-'+('D'if k.startswith('D')else k)
        add(a,'G-'+k,bench/(a+'.step'),offset(x,y,0),'Rubber','台架护套')
    opt=MEC/'Options'/'STEP'
    for y,tag in [(-23,'F'),(23,'B')]:
        add('P16','P16-'+tag+'1',opt/'P16.step',F['loadT1']@offset(-24,y,-22),'Nickel','平衡片')
        for i,x in enumerate((-32,-16),1):
            d['items'].append(dict(part='SH3-10',id=f'P16-{tag}1.0{i}',
                T=(F['loadT1']@offset(x,y,-16)).tolist(),frame='0',stage='14'))
        add('P14','P14-'+tag,opt/'P14.step',F['loadT1']@offset(83,y-50,-22),'Nickel','分级试重条')
        add('P15','P15-'+tag,opt/'P15.step',F['loadT1']@offset(83,y-50,-14),'Champagne','试重压板')
def packet():
    d={}
    for k in ['arm','patch']:
        data=json.loads(gzip.decompress((BUILD/(k+'.json.gz')).read_bytes()).decode('utf8'))
        d[k]={n:data[n]for n in ['items','parts','boards']if n in data}
    F=state();F.update({str(i):v for i,v in enumerate(frames([0]*6,check=False))})
    add_details(d['arm'],F)
    plan={k:Plan('arm'if k=='arm'else'panel')for k in d}
    maps={}
    for k,u in d.items():
        maps[k]={}
        for r in u['items']:
            n=r['id']
            if n in plan[k].tf:
                sr=plan[k].tf[n]
                assert sr['part']==r['part'] and np.max(np.abs(np.array(r['T'])[:3].ravel()-np.array(list(sr.values())[4:],float)))<.0001,n
            r['T']=(F[r['frame']]@np.array(r['T'])).tolist()
            maps[k][n]=r
    pages=[];ids=[]
    for j,raw in enumerate(DATA.strip().strip('#').split('\n# ')):
        head,*lines=raw.strip().splitlines()
        title,tags,camera=[a.strip()for a in head.split('|')]
        k='patch'if tags.startswith('E')else 'arm'
        steps=tags.split()
        section=[];seen=set()
        for line in lines:
            vec,tag,pat=[a.strip()for a in line.split('|')]
            selected=[]
            for token in pat.split():
                add=[n for n in maps[k]if fnmatchcase(n,token)]
                if not add:raise ValueError((j,token))
                if seen.intersection(add):raise ValueError(('duplicate',j,seen.intersection(add)))
                selected+=add;seen.update(add)
            section.append(dict(offset=list(map(float,vec.split())),tag=tag,objects=selected))
        ids+=steps
        pages.append(dict(no=f'{j+1:02}',title=title,steps=steps,kit=k,direction=list(map(float,camera.split())),groups=section))
    if ids!=[v for p in plan.values()for v in p.nodes]:raise ValueError(ids)
    for k,p in plan.items():
        included=set(n for v in pages if v['kit']==k for g in v['groups'] for n in g['objects'])
        if set(p.tf)-included:raise ValueError((k,sorted(set(p.tf)-included)))
    return dict(model=d,views=pages)
def main():
    d=packet();print(len(d['views']),'pages',sum(len(v['steps'])for v in d['views']),'steps')
    for q in d['views']:print(q['no'],q['title'],sum(len(a['objects'])for a in q['groups']))
    blob=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode('utf8')
    (BUILD/'book.json.gz').write_bytes(gzip.compress(blob,compresslevel=2,mtime=0))
    (OUT/'Views.json').write_text(json.dumps(d['views'],ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':main()
