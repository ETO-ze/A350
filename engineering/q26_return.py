"""Check only a trusted, locally stored Q26 supplier reply.

No purchasing, actuation, import to the live CAD project or release.
"""
from pathlib import Path
from decimal import Decimal as D
import sys,json,argparse
from .qc_return import Report,intake,local
from .qc_request import NAMES,sha
from .qc_solid import load,registered,expected,pairs,Solid
from .q26_exchange import reference,fields,HOME,file
from .geometry import ry,rx,offset,move,tube,box
from .export import silent


class Review(Report):
    def summary(self):
        return {**super().summary(),
              'scope':'Q26 外缘方案。仅核对表项、依据页码、样件占位与局部几何。未核实供方批准、承压、安全、许可或实际性能。',
              'external_register_approved':False,'automatic_release':False}


def limits(root,r):
    data=intake(root,r,schema=fields())or{}
    # Q26A socket 50.10 +/- .015. These limits belong to the fitting study,
    # not to the tool-changer manufacturer's published drawing.
    if 'Q.OD'in data:
        x,a,b=data['Q.OD']
        if a<D('49.96')or b>D('50.03'):r.add('REFIT','Q.OD','外缘偏离本机配研初值。复核最小径向余隙和重复位置偏差')
    if 'Q.DOWEL'in data and data['Q.DOWEL'][1]<=D('3.1'):
        r.add('REFIT','Q.DOWEL','孔深不足，可能销先触底')
    if 'SEAM'in data:
        for k in ('T1','T2'):
            if k in data:
                lo,hi=[data['SEAM'][j]+data[k][j]+D('22.80')for j in (1,2)]
                if lo<D('83.15')or hi>D('83.45'):
                    r.add('CHAIN',k,'保证区间偏离名义 83.30，重算站高、配件公差与预接合姿态')
    return data


def rim(station,bank,r):
    # Presence at seven sectors, not a measurement of diameter or form.
    # Sample the desired clear land at 0.25..1.35 from mounting face.
    for angle in (0,45,90,135,180,210,330):
        patch=move(box(24.78,24.94,59.15,60.25,-.36,.36),ry(-angle))
        part=Solid.body(str(angle),patch)
        v=sum(q.intersection(part)for q in bank if q.near(part))
        r.probes.append([station,'land-'+str(angle),round(v,5),.09])
        if v<.09:r.add('LAND',station+'/'+str(angle),'定位扇区缺料。核实倒角、连接口和可用轴向高度')
    # Interrogate the whole Q26A lip via fit(). This annular no-go is an
    # additional incoming-envelope bound inside the larger tolerance socket.
    from .geometry import cut
    no=cut(move(tube(25.20,25.015,0.,1.1),offset(y=60.25)@rx(90.)),
           box(-27,27,58.,61.,-27.,-20.5))
    pairs(r,'outer-envelope',bank,[Solid.body('OD50.030',no)])


def fit(files,g,r):
    sip,m=files['SIP'],files['Master']
    arm=g['Robot']+g['Fitting']+g['Umbilical']
    pairs(r,'SIP',sip,g['NoGo']+[v for v in g['Gauges']if '/M4-'in v.name])
    pairs(r,'wrist',sip+m,arm)
    pairs(r,'SIP/master',sip,m)
    for j in '12':
        tag='Tool'+j
        tool=files[tag]
        side=g['T'+j]+g['Rack'+j]+(g['Low1']if j=='1'else [])
        rim(tag,tool,r)
        pairs(r,tag,tool,side+[v for v in g['Gauges']if '/M5-'in v.name])
        for gap in (0.,.5,2.,5.,10.,16.):
            pose=tag+f' +{gap}'
            head=[x.lift(gap)for x in tool]
            pairs(r,pose,arm,head)
            pairs(r,pose,sip+m,head+[x.lift(gap)for x in side])
    if r.overlaps:
        r.add('CONTACT','STEP','核对交叠表。逐项分清简化螺纹、配合、密封件和硬干涉')


def inspect(sources,r):
    silent()
    files=load(sources,r)
    if len(files)!=len(NAMES)or not registered(files,r):return
    expected(files,r)
    rec=json.loads((HOME/'Stroke.json').read_bytes())
    g=reference()
    for k in g:
        p=file(k)
        if rec['files'][p.relative_to(HOME.parent.parent).as_posix()]!=sha(p):raise ValueError(str(p))
    r.customer=sum(map(len,g.values()))
    fit(files,g,r)


def check(root):
    p=Path(root).resolve()
    r=Review()
    limits(p,r)
    sources={}
    for k in NAMES:
        try:
            src=local(p,k+'.step')
            r.record(src)
            sources[k]=src
        except (ValueError,OSError):r.add('STEP',k,'需交付非空本地 STEP 文件')
    if len(sources)==len(NAMES):
        try:inspect(sources,r)
        except Exception as e:
            r.add('CAD','STEP','回读未完成，需查本地错误 '+type(e).__name__)
            print(str(e),file=sys.stderr)
    return r


def main():
    cmd=argparse.ArgumentParser(description='Q26 接口回件。只读源目录并输出到新目录。')
    cmd.add_argument('source',type=Path)
    cmd.add_argument('--out',required=True,type=Path)
    a=cmd.parse_args()
    if not a.source.is_dir()or a.out.exists()or a.out.resolve().is_relative_to(a.source.resolve()):
        cmd.error('须提供回件目录及该目录以外的新输出路径')
    r=check(a.source)
    r.output(a.out)
    print(json.dumps(r.summary(),ensure_ascii=False,indent=2))
    return 2 if r.issues else 0


if __name__=='__main__':sys.exit(main())
