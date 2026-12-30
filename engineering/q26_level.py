"""D04 two-station bridge and plastic flags for isolated, static setup.

Workpiece is the actual Q26 Fit STEP, not approximated cylindrical proxies.
The verification washer below the bracket is an incoming envelope only.
"""
from __future__ import annotations
import json
from itertools import combinations
import numpy as np
import ezdxf
from a350 import spec
from .geometry import (move,offset,cyl,box,rect,cut,path,bbox,props,sub,tube)
from .q26_bearing import joint,area,seat
from .qc_request import write,sha
from .q26_stockcheck import PATH,data
from .export import export_step,silent,adaptive_volume
from .projection import read_step
from .wrist_parts import distance,common
from .profiles import section,read_profile

OUT=PATH/'Level'
FACE=121.70
SENSE=120.40
STRIKE=121.30
NOSE=-46.
THK=10.
PIN=2.75
UPPER=1.30
COLORS={'Q26N':'B1C2CE','Q26R7':'138496','Q26R9':'E39135'}


def bridge():
    n=rect(-57.,57.,-34.,34.,3.,0.,THK)
    return cut(n,cyl(PIN,-.5,THK+.5,-46.,0.),
               rect(45.-PIN,47.+PIN,-PIN,PIN,PIN,-.5,THK+.5),
               *[cyl(2.5,-.5,THK+.5,x,24.)for x in (-46.,46.)])


def strip(t):
    # 7 wide tongue, r1 tips. Short tangents and 45 deg lead-ins at the
    # handle keep the entire 0..44 measuring section narrow and flat.
    k=1-2**-.5
    b=path((-2.5,0.),[(2.5,0.),(3.5-k,k,3.5,1.),(3.5,44.),(10.,50.5),(10.,85.),
                      (10.-3*k,88.-3*k,7.,88.),(-7.,88.),
                      (-10.+3*k,88.-3*k,-10.,85.),(-10.,50.5),(-3.5,44.),
                      (-3.5,1.),(-3.5+k,k,-2.5,0.)],0.,t)
    return cut(b,cyl(2.5,-.5,t+.5,0.,80.))


def profile(base,solid,h,expected):
    file=OUT/(base+'.dxf')
    loops,circles=section(solid,h/2)
    doc=ezdxf.new('R2010',units=ezdxf.units.MM)
    doc.header['$MEASUREMENT']=1
    model=doc.modelspace()
    for p in loops:model.add_lwpolyline(p,format='xyb',close=True)
    for p,r in circles:model.add_circle(p,r)
    doc.saveas(file)
    s,n=read_profile(file,0.,h)
    v=common(s,solid)
    assert n==expected and max(abs(adaptive_volume(b)-v)for b in (solid,s))<.0001
    return [file.name,n,round(v,6),sha(file)]


def model(k):
    f=PATH/'Fit'
    rows=[r for r in data(f/'Index.csv')if r['pose']==k+'-seated']
    bodies=list(sub(read_step(f/(k+'-seated.step'),one=False)))
    pieces={}
    for r,s in zip(rows,bodies,strict=True):
        b=np.array([float(r[q])for q in ('X0','Y0','Z0','X1','Y1','Z1')])
        assert np.max(np.abs(bbox(s).flatten()-b))<.0001 and abs(adaptive_volume(s)-float(r['mm3']))<.005
        pieces[r['id']]=(r['group'],r['code'],s)
    return pieces


def audit_coarse(k,parts,window,probe,thin):
    # Check the rest of the station index, omitting the tool brought
    # to the empty stand. Columns themselves checked by exact solids.
    out=[]
    for kind in ('Drive','S48'):
        rows=data(PATH/'Station'/(kind+'-Index.csv'))
        for mode,region in [('bridge',window),('probe',probe),('thin',thin)]:
            others=[]
            for r in rows:
                b=np.array([[float(r[p+q])for p in 'xyz']for q in ('min','max')])
                if np.any(b[0]>region[1])or np.any(b[1]<region[0]):continue
                name=r['key'].split('_')[0]
                if name in parts:continue
                others.append(name)
            assert not others,(k,kind,mode,others)
            out.append([k,kind,mode,len(rows),*region.ravel().round(4),len(others)])
    return out


def run():
    silent()
    OUT.mkdir(exist_ok=True,parents=True)
    raw={'Q26N':bridge(),'Q26R7':strip(.70),'Q26R9':strip(.90)}
    parts=[];cad=[];cuts=[];checks=[];fit=[];screens=[]
    cards=[
        ('检测头调高桥','7075-T6','CNC + 精磨',2.81,
         '两面平行并测局部厚。H = 10 ±0.02。仅空座，测量帽低力或非接触取数。'),
        ('复核片 0.70','PET','刀切',1.38,'片厚 0.70 ±0.02 实测。青色柄标。不许叠片。'),
        ('复核片 0.90','PET','刀切',1.38,'片厚 0.90 ±0.02 实测。橙色柄标。不许硬塞。')]
    shapes={}
    for (code,s),(label,stock,process,rho,note)in zip(raw.items(),cards,strict=True):
        v,c=props(s)
        h=bbox(s)[1,2]
        cad.append(export_step([(code,s,COLORS[code])],OUT/(code+'.step'),adaptive=True))
        sh=shapes[code]=read_step(OUT/(code+'.step'))
        assert abs(common(s,sh)-v)<.0001
        cuts.append(profile(code,sh,h,5 if code=='Q26N'else 2))
        parts.append([code,label,1,stock,process,*np.ptp(bbox(s),axis=0).round(5),round(v*rho/1000.,4),note])
    for k,sg in [('T1',-1.),('T2',1.)]:
        load=model(k)
        x,y,z=spec.DOCKS[k]
        datum=spec.STAND_Z
        assert abs(datum-FACE)<1.e-5
        sx=x+sg*46.
        cx=y-10.
        foot=move(shapes['Q26N'],offset(x,cx,datum))
        actual={n:s for n,(g,code,s)in load.items()}
        seat_only={n:s for n,(g,code,s)in load.items()if g=='rack'}
        assert len(seat_only)==15
        sense=k+'-SEN'
        nuts=[k+'-nut0',k+'-nut1']
        bar=k+'-eye'
        flag=k+'-flag'
        shell=k+'-washer-limit'
        assert abs(bbox(actual[sense])[1,2]-SENSE)<1.e-5
        assert abs(bbox(actual[flag])[0,2]-STRIKE)<1.e-5
        ring=move(tube(8.,4.05,-UPPER,0.),offset(sx,NOSE,106.))
        # Seat the lower nut 1.30 down and set a maximum washer envelope.
        for d in (seat_only,actual):
            d[shell]=ring
            d[nuts[0]]=move(d[nuts[0]],offset(z=-UPPER))
        def pair(group,a,A,b,B):
            dist=distance(A,B)
            vol=abs(common(A,B)) if dist<1.e-5 else 0.
            assert vol<.00001,(k,group,a,b,dist,vol)
            checks.append([k,group,a,b,round(dist,6),round(vol,8)])
            return dist
        for a,b in combinations(seat_only,2):
            if a in (nuts[0],shell)or b in (nuts[0],shell):
                pair('washer',a,seat_only[a],b,seat_only[b])
        # The whole pin, nose through shoulder, is contained in a
        # cylinder of <= 5 mm. Check the passing section above each pin.
        for a,q in enumerate((-46.,46.)):
            boss=seat_only[k+f'-pin{a}']
            witness=joint(seat(foot,FACE),seat(boss,FACE))
            A=area(witness)
            assert A>270.,A
            r=cyl(2.5,FACE+.001,FACE+24.,x+q,cx)
            dr=distance(foot,r)
            assert dr>=.249
            fit.append([k,'D02-'+str(a),round(A,3),round(dr,4)])
        # A vertical probe is an envelope, not a pressure specification.
        m=cyl(1.5,SENSE,190.,sx,NOSE)
        probe_clear=pair('probe','guide',foot,'probe',m)
        assert probe_clear>.99
        for n,s in seat_only.items():
            g=pair('bridge','Q26N',foot,n,s)
            pr=pair('probe','probe',m,n,s)
            if n==sense:assert abs(g-1.3)<1.e-6 and pr<1.e-6
            elif n.startswith(k+'-pin'):assert g<1.e-6
            else:assert g>1.29 and pr>1.e-6
        window=bbox(foot).copy()
        window[1,2]+=100.
        screens+=audit_coarse(k,set(load),window,bbox(m),np.array([[sx-10.5,NOSE-5.5,120.49],[sx+10.5,NOSE+149.,121.21]]))
        cmap={'D01':'424F5E','D02':'B6BDC6','D03':'8C9CAC','D04':'2D4651','D04N':'BB9561'}
        viz=[(name,s,cmap.get(load[name][1],'A4A4AB')if name in load else'CA8040')for name,s in seat_only.items()]
        viz.extend([('Q26N',foot,COLORS['Q26N']),('Probe-limit',m,'B32634')])
        cad.append(export_step(viz,OUT/(k+'-Height.step'),adaptive=True))
        # Envelop the whole insertion of the thin strip from +Y (local +v).
        # Includes 0.5 mm lateral shift and +0.02 mm thickness error at
        # the nominal 0.90 gap. The heel stays outside the workpiece.
        tip=NOSE-5.
        zmid=(STRIKE+SENSE)/2
        tip_z=(zmid-.36,zmid+.36)
        for n,X,Y in [('tongue',4.,tip-.5),('handle',10.5,tip+43.5)]:
            zone=box(sx-X,sx+X,Y,tip+88.+66.,*tip_z)
            for b,s in actual.items():
                g=pair('thin-'+n,n,zone,b,s)
                assert g>=.0899,(b,g)
        # The thicker blade is a no-force comparator, never pushed into the gap.
        demo=[(n,s,'B0B8C0'if n!=flag else'E6AE50')for n,s in actual.items()]
        demo.append(('Q26R7',move(shapes['Q26R7'],offset(sx,tip,zmid-.35)),COLORS['Q26R7']))
        cad.append(export_step(demo,OUT/(k+'-Gap.step'),adaptive=True))
        # Pressure-free check of upper nut, screw heads and a 0.15 slide
        # approach. The mounting position of the sensor may be adjusted.
        for z0 in (120.40,120.50,120.65):
            sense3=move(actual[sense],offset(z=z0-SENSE))
            for zshift in (0.,-.15):
                for name in (flag,flag+'.01',flag+'.02'):
                    q=move(actual[name],offset(z=zshift))
                    gap=pair('rest-'+str(z0)+'-'+str(zshift),sense,sense3,name,q)
                    margin=pair('nut-'+str(z0)+'-'+str(zshift),nuts[1],actual[nuts[1]],name,q)
                    assert gap>=.4999 and margin>=1.1499,(name,gap,margin)
        print(k,len(actual),'solids with washer',len(checks),'pairs',flush=True)
    write(OUT/'Parts.csv','part description qty material process X Y Z g note'.split(),parts)
    write(OUT/'Readback.csv','file items bodies volume_mm3 readback_mm3 check'.split(),cad)
    write(OUT/'DXF.csv','file loops matching_mm3 sha256'.split(),cuts)
    write(OUT/'Trials.csv','dock case a b gap_mm overlap_mm3'.split(),checks)
    write(OUT/'Seating.csv','dock pin area_mm2 radial_mm'.split(),fit)
    write(OUT/'Sweep.csv','dock model part rows xmin ymin zmin xmax ymax zmax others'.split(),screens)
    v,c=props(bridge())
    result=dict(scope='Isolated loose stand. No real instrument or live sensor.',
            steel_plane=STRIKE,detector_plane=SENSE,shoulder_height=FACE,
            detector_depth=round(FACE-SENSE+THK,3),nominal_gap=.9,proposed_gap=.8,
            bridge_cg_mm=c.round(5).tolist(),washers='reference envelope OD 16 max 1.30 below bracket only',
            checked_shape_pairs=len(checks),overlap_max_mm3=max(row[-1]for row in checks),
            thin_path_lower_mm=min(row[-2]for row in checks if row[1].startswith('thin')),
            interferences=sum(r[-1]for r in screens),areas_mm2=[r[2]for r in fit],
            sample_parts=0,inputs={p.name:sha(p)for p in
                [*(PATH/'Fit'/(k+'-seated.step')for k in ('T1','T2')),PATH/'Fit'/'Index.csv']})
    (OUT/'Fit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':run()
