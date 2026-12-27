"""Machine, assembly and geometry outputs for the replaceable B99 option."""
from .b99_checks import *
from .export import placed
from a350.fixtures import LAYOUTS
CUSTOM=['PB1','PB2','PB3','PB4','WB1']
def issue():
    D.mkdir(exist_ok=True,parents=True)
    A=build_station()
    report=[];dxf=[];poses=[];bom=[];holes=[];weights=[]
    for i,kind in enumerate(ID):
        B=change(A,kind)
        pieces={k:a for k,a in B.items.items()if a.stage=='B99'}
        local=carrier(kind)
        grp={'loadT1':offset(z=27.)}
        # Mount datum, centred XY with a neutral Z=0 at the frame underside.
        w=sum(a.part.data[3]for k,a in local.items.items()if not k.startswith('Test-'))
        mb=local.items['Test-PCB'].part.data[3]
        assert w<.090
        weights.append([kind,round(w*1e3,3),round(mb*1e3,3),300,round(300+w*1e3,3),round((.40933-w-.3)*1e3,3)])
        print(kind,'tare',w,flush=True)
        for k,a in pieces.items():
            poses.append([kind,tag(k),a.part.code,a.group,*a.T[:3].round(7).ravel()])
        path=D/f'Carrier-{kind}.step'
        report.append(export_step([(tag(n)+'_'+a.part.code,move(a.part.solid,a.world(grp)),a.part.color)
                  for n,a in local.items.items()],path))
        if not i:
            counts=Counter(a.part.code for k,a in pieces.items()if not k.startswith('Test-'))
            for key in sorted(counts):
                p=B.parts[key];n=counts[key]
                v,c,b,kg=p.data
                note=p.note
                if key=='SH4-22':note='沿用 W11 的八颗螺钉，检查实际长度与有效旋入'
                if key=='W03':note='新标记 33 与 23。替换原 31 与 21。'
                bom.append([key,p.desc,n,p.method,p.material,*np.ptp(b,axis=0).round(4),
                           round(kg*1000,3),round(kg*n*1000,3),note])
            for k in CUSTOM:
                p=B.parts[k]
                for j,h in enumerate(p.holes,1):
                    holes.append([k,j,*h.p,*h.normal,h.diameter,h.depth,'M'+str(h.tap) if h.tap else'',
                                 '通'if h.through else'盲',h.cb or'',h.cb_depth or'',h.note])
                report.append(export_step([(k,p.solid,p.color)],D/'STEP'/(k+'.step')))
            bolts=[t for t in bolt_check(B,state())if t['id']in pieces]
            assert len(bolts)==18 and len(holes)==20 and sum(counts.values())==35
            for b in bolts:
                for k in ('id','target','base'):b[k]=tag(b[k])
            writecsv(D/'Fasteners.csv',list(bolts[0]),[list(t.values())for t in bolts])
        folder=s.ROOT/'build'/'carrier'
        path=folder/f'A350-B99-{kind}.step'
        F=carrying()
        report.append(export_step([(tag(k)+'_'+a.part.code,move(a.part.solid,a.world(F)),a.part.color)
                           for k,a in B.items.items()],path))
        zpath=D/(path.name+'.zip')
        with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:z.write(path,path.name)
        with zipfile.ZipFile(zpath)as z:
            assert z.namelist()==[path.name]and z.read(path.name)==path.read_bytes()
        print(report[-1],zpath.stat().st_size,flush=True)
    dump('Parts','图号 名称 数量 来源 材质 外包X 外包Y 外包Z 单重_g 合计_g 说明',bom)
    dump('Drilling','图号 孔序 X Y Z nx ny nz 底孔径 整径深 末道螺纹 性质 沉孔直径 沉孔深 说明',holes)
    dump('Mass','载板 空载工装_g 裸FR4估值_g 板重设计上限_g 按上限总重_g 至原动力学质量余量_g',weights)
    dump('Transforms','board id part frame '+' '.join(f'T{r}{c}'for r in range(3)for c in range(4)),poses)
    dump('Readback','file instances solids CAD_mm3 STEP_mm3 BREP',report)
    print('issue',len(bom),len(holes),len(report),flush=True)
if __name__=='__main__':issue()
