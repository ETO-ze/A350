"""Compare the online planar pocket check with CAD intersections and all admissible yaw commands."""
import itertools
from a350 import spec as s
from a350.seating import NESTS,screen,OBSERVED,CARRIED,seat
from a350.fixtures import LAYOUTS
from a350.vision import write,_occupancy
from a350.teaching import targets
from a350.kinematics import offset,rz
from .production_paths import TESTS
from .geometry import move,bbox,props,BRepAlgoAPI_Common,op
from .station import build_station
from .pcb_carrier import frame,tray
from .export import writecsv
OUT=s.ROOT/'verification'
def cad():
    A=build_station();tested=[]
    for name,((w,h,r),_)in NESTS.items():
        if name=='WB1':obj,nest,z=frame().solid,tray().solid,13.
        else:
            obj=A.parts['P01' if name=='W11' else 'P03'].solid
            nest=A.parts[name].solid;z=13. if name=='W11'else 24.4
        box=bbox(obj)
        assert max(abs(box[1,:2]-box[0,:2]-[w,h]))<1.e-4 and abs(box[0,2])<1.e-4
        def check(x,y,a,collision):
            p=screen(name,(x,y,a))
            solid=move(obj,offset(x,y,z)@rz(-a))
            vol=abs(props(op(BRepAlgoAPI_Common,solid,nest))[0])
            assert (vol>1e-4)==(p['status']!='clear')==collision,(name,x,y,a,vol,p)
            tested.append([name,x,y,a,p['nearest'],p['minimum_mm'],round(float(vol),7)])
        for a,direction,side,push in itertools.product((0.,-.715,.8),(0,1),(-1,1),(-.08,.08)):
            gap=screen(name,(0,0,a))['side_mm']['XY'[direction]+'+']
            xy=[0.,0.];xy[direction]=side*(gap+push)
            check(*xy,a,push>0)
        if name!='WB1':check(0.,.714,.78,True)
    writecsv(OUT/'SeatBRep.csv','seat dx_mm dy_mm yaw_deg nearest side_mm intersection_mm3'.split(),tested)
    return len(tested)
def pose_cases():
    data=[]
    for layout in ('P1','B99-S2'):
        for idx,k in enumerate(('T1','T2')):
            if layout!='P1'and k=='T2':continue
            name=seat(layout,k)
            for case in (TESTS[2],TESTS[3]):
                v=case.values
                x,y,a=tuple(m/1000. for m in v[3*idx:3*idx+3])
                u,w=tuple(m/1000. for m in v[6+2*idx:8+2*idx])
                for station,p in [('pick',(x,y,a)),('drop',(u,w,0.))]:
                    r=screen(name,p)
                    worst=screen(name,p,OBSERVED if station=='pick'else CARRIED)
                    assert worst['minimum_mm']>0.
                    data.append([name,'corrected'if any(v)else'nominal',station,*p,*r['side_mm'].values(),
                                 r['nearest'],r['minimum_mm'],*worst['error'],worst['minimum_mm']])
    v=[r[11]for r in data if r[:2]==['WB1','corrected']]
    assert v==[.824873,1.263]
    writecsv(OUT/'Seat.csv',('seat case station dx_mm dy_mm angle_deg Xmin_mm Xmax_mm Ymin_mm Ymax_mm '
             'nearest nominal_mm XY_allowance_mm yaw_allowance_deg screened_mm').split(),data)
    return len(data)
def checks():
    log={}
    def deny(key,f,phrase):
        try:f()
        except ValueError as e:
            assert phrase in str(e),str(e)
            log[key]=str(e)
        else:raise AssertionError(key)
    def observed(k,poses,delivery=True):
        layout=LAYOUTS['P1'];i=('T1','T2').index(k)
        empty=list(layout.inputs+layout.outputs)
        empty.remove((layout.outputs if delivery else layout.inputs)[i])
        x,y,_=(s.DROP if delivery else s.PICK)[k]
        seen=[{'ids':sorted([*empty,11+i]),'empty':empty,'parts':{k:(x+u,y+v,a)},
               'rms_px':0.,'edge_px':100.}for u,v,a in poses]
        return _occupancy(layout,seen,None,i+1 if delivery else 0)
    for k in ('T1','T2'):
        assert observed(k,[(0,.3,.2)])['status']=='delivered'
        # Passes independent radial and yaw bounds while clipping a wall.
        deny('combined '+k,lambda:observed(k,[(0.,.714,.78)]),'pocket clearance')
        deny('input '+k,lambda:observed(k,[(0.,.75,0.)],False),'pocket clearance')
        assert observed(k,[(0.,.3,0.)],False)['status']=='ready'
    deny('outlying frame',lambda:observed('T1',[(0,.59,.01)]*4+[(0,.74,.01)],False),'pocket clearance')
    dst={k:p[:2]for k,p in s.DROP.items()};dst['T1']=(dst['T1'][0],dst['T1'][1]+.4)
    deny('drop at Y bound',lambda:targets({},dst),'planned output')
    targets({'fixture':'B99-S2'},dst)
    deny('nan',lambda:screen('WB1',(float('nan'),0.,0.)),'finite')
    deny('invalid dimensions',lambda:screen('WB1',part=(100.,100.,2.)),'radii')
    deny('negative',lambda:screen('W12',error=(-.01,0.)),'non-negative')
    deny('angle',lambda:screen('W11',pose=(0.,0.,5.01)),'yaw')
    assert screen('W11',(0.,1.,0.))['status']!='clear'
    return log
def envelope():
    # Check all 1601 integer yaw commands. The largest projection of a
    # translation disk on either axis is attained at its axial endpoints.
    output={}
    for name in NESTS:
        b=721 if name=='W12'else 873
        values=[]
        for r in range(-800,801):
            e=(750-(abs(r)*b+999)//1000)/1000.
            values.append((screen(name,(e,e,r/1000.))['minimum_mm'],
                     screen(name,(e,e,r/1000.),OBSERVED)['minimum_mm']))
        output[name]=dict(worst_nominal_mm=min(k[0]for k in values),
            worst_plus_observation_allowance_mm=min(k[1]for k in values),
            drop_plus_carry_allowance_mm=screen(name,(.4,.4,0.),CARRIED)['minimum_mm'])
    return output
def main():
    summary=dict(note='CAD and planar projection only. The per-axis maxima in the firmware window are evaluated separately. Negative margins require review. No field measurements.',
                 sample_stations=pose_cases(),host_rejections=checks(),cad_pairs=cad(),firmware_limits=envelope())
    print(summary['firmware_limits'],flush=True)
    write(OUT/'Seat.json',summary)
if __name__=='__main__':main()
