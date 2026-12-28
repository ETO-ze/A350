"""Synthetic metrology and real Cortex-M4 instruction-level UART output.
The independent plant uses its own axis composition, no IK or fit during capture.
"""
import io,csv,struct,tempfile,hashlib,json,math,shutil
from pathlib import Path
from itertools import permutations
import numpy as np
from firmware.tests.cortex import run
from firmware.tests.trace import enc
from a350 import datum as d,datum_points as touch
from a350.transport import seal
from a350.spec import ROOT

# Reference data only. Not robot instructions or a calibration for real hardware.
SAMPLES=np.array([[-24,82,-104,-12,-58,-24],[18,68,-91,12,-72,15],[5,91,-113,-9,-64,0],
                  [28,74,-97,15,-60,-14],[0,78,-108,0,-54,0],[-16,90,-92,8,-82,18],
                  [-24.04,82.03,-103.98,-12.02,-58.05,-23.98]],float)
SIGN=np.array([1,-1,-1,1,-1,1])
ZERO=np.array([-.2413,.82243,-.92421,1.453264,.212412,-1.923])
RAW=ZERO+SIGN*np.radians(SAMPLES)
IMAGE=ROOT/'firmware'/'bin'/'A350-Trace.bin'
def motion(q,points):
    from scipy.spatial.transform import Rotation
    # Intrinsic -Z, X, X, Y, X, Y. Cartesian product and independent frame labels.
    R=np.eye(3)
    center=np.array([0.,0.,194.])
    for i,(axis,deg)in enumerate(zip('zxxyxy',q)):
        R=R@Rotation.from_euler(axis,deg if i else -deg,degrees=True).as_matrix()
        if i==1:center+=R[:,1]*210.
        if i==3:center+=R[:,1]*200.
        if i==5:center+=R[:,1]*99.
    basis=R[:,[0,2,1]].copy()
    basis[:,1]*=-1
    return center+points@basis.T

class Quiet:
    count=25
    def __init__(self,i):self.i=i;self.next=2000
    def tx_ready(self,us):return True
    def bus(self,now,inject):
        if now<self.next:return
        for a,x in enumerate(RAW[self.i]):
            kind=24 if a in (1,2,5)else 2
            data=struct.pack('>4H',enc(x,12.57),32767,32768,242+3*a+self.i)
            inject(a//3,(1<<30)|(kind<<24)|((a+1)<<8)|253,8<<16,data)
        self.next+=10000
def sample():
    rng=np.random.default_rng(610350)
    sheets=d.template(True)
    for r,x in zip(sheets['Unit.csv'][1:],['SYNTHETIC-D61','VIRTUAL','NO PHYSICAL MEASUREMENT','VIRTUAL-WCS','SIMULATED-REF',
                         '.001','.001','.001','YES','YES','YES'],strict=True):r[2]=x
    for i,line in enumerate(sheets['Axes.csv'][1:],1):
        line[2:]=[f'SYNTHETIC-{i}','SIM','.002']
    pts=d.POINTS+rng.uniform(-.016,.016,(4,3))
    def capture(x):return x+rng.uniform(-.00045,.00045,(4,3))
    values=[capture(pts)]+[capture(motion(q,pts))for q in SAMPLES]
    for row,p in zip(sheets['Survey.csv'][1:],np.vstack(values),strict=True):
        row[2:]=[f'{v:.7f}'for v in p]
    for i,row in enumerate(sheets['Encoder.csv'][1:]):
        pos,a=divmod(i,6)
        r=enc(RAW[pos,a],12.57)
        x=(r*2-65535)*12.57/65535
        row[2:]=[f'{x:.10f}',f'{x:.10f}',f'SIM-{pos}-{a+1}']
    probe=touch.table()
    seq=iter(probe[1:])
    for i,row in enumerate(values):
        # A separate face and two compensated circular traces. Place a small
        # bounded perturbation on every surface contact after the rigid pose.
        basis=np.eye(3)if not i else motion(SAMPLES[i-1],np.eye(3))-motion(SAMPLES[i-1],np.zeros((1,3)))
        for center in row:
            for code,v in touch.nominal(12.006):
                tip=center+v@basis+rng.uniform(-.00016,.00016,3)
                line=next(seq)
                assert line[1]==code
                line[2:]=[f'{x:.9f}'for x in tip]
    assert next(seq,None)is None
    sheets['Touch.csv']=probe
    return sheets
def create():
    table=d.template(True);values=sample()
    table['Touch.csv']=touch.table()
    dest=d.OUT/'Example';plan=d.OUT/'Forms'
    dest.mkdir(parents=True,exist_ok=True);plan.mkdir(parents=True,exist_ok=True)
    for path,rows in [(dest,values),(plan,table)]:
        for file,body in rows.items():
            with (path/file).open('w',encoding='utf-8-sig',newline='')as s:
                csv.writer(s,lineterminator='\n').writerows(body)
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest()==json.loads(IMAGE.with_suffix('.json').read_bytes())['sha256'][IMAGE.name]
    for i,role in enumerate(d.ROLES):
        log,data=run(IMAGE,0,'quiet',trace=Quiet(i))
        assert log['frame_tx']==[0,0]and log['fifo_acked']>=600
        (dest/(role+'.bin')).write_bytes(data)
    a=d.load(dest,demo=True);b=d.load(dest,manual=True,demo=True)
    c=d.load(dest,demo=True,touch=True)
    assert len(c['probe_fits'])==32
    assert a['status']==b['status']==c['status']=='synthetic'
    assert max(np.linalg.norm(np.asarray(x)-np.asarray(c['centers_mm'][role]),axis=1).max()for role,x in a['centers_mm'].items())<.0005
    for j,item in enumerate(c['axes']):
        lo,hi=item['conditional_interval_rad']
        assert lo<ZERO[j]<hi
    for j,(axis,other) in enumerate(zip(a['axes'],b['axes'])):
        print(j+1,axis,flush=True)
        assert axis['sign']==other['sign']==SIGN[j]
        assert abs(axis['zero_rad']-other['zero_rad'])<1.e-9
        for r in (axis,other):
            lo,hi=r['conditional_interval_rad']
            assert lo<=ZERO[j]<=hi
    for i,name in enumerate(d.ROLES):
        r=a['poses'][name]
        assert np.all(np.abs(SAMPLES[i]-r['q_deg'])<=r['radius_deg'])
    return a


def sweep():
    """Perturb both the calibrated gauge and world points, verify conditional enclosures."""
    rng=np.random.default_rng(61178)
    def noise(x,r):
        a=rng.standard_normal(x.shape)
        return x+a*r/np.linalg.norm(a,axis=1).reshape(-1,1)
    worst=np.zeros(6);rows=[]
    deviations=np.zeros(6)
    for i in range(1200):
        q=SAMPLES[i%6]+rng.uniform(-3,3,6)
        ref=d.POINTS+rng.uniform(-.015,.015,(4,3))
        truth=motion(q,ref)
        a=noise(ref,.001)
        b=noise(truth,.002)
        est,bound,info=d.measured(a,b,.003)
        err=np.abs(q-est)
        assert np.all(err<=bound),(i,q,est,bound)
        worst=np.maximum(worst,err/bound)
        deviations=np.maximum(deviations,err)
    return dict(draws=1200,seed=61178,local_perturbation_mm=.001,world_perturbation_mm=.002,
                max_observed_abs_deg=deviations.tolist(),max_fraction_of_stated_bound=worst.tolist())
def negative():
    tests={};src=d.OUT/'Example'
    def invalid(name,fn):
        try:fn()
        except ValueError as e:tests[name]=str(e).split('|')[-1].strip()
        else:raise AssertionError('not rejected: '+name)
    invalid('demo in production',lambda:d.load(src))
    q=SAMPLES[0];c=d.POINTS;b=motion(q,c)
    for ix in permutations(range(4)):
        if ix!=(0,1,2,3):invalid('point order '+''.join(str(j+1)for j in ix),lambda:d.measured(c,b[list(ix)],.003))
    invalid('left handed',lambda:d.measured(c,b*[-1,1,1],.003))
    invalid('mirror label',lambda:d.measured(c,b[[2,3,0,1]],.003))
    invalid('flipped gauge',lambda:d.measured(c,motion(q,c*[-1,-1,1]),.003))
    invalid('scaled units',lambda:d.measured(c,b/25.4,.003))
    invalid('off branch',lambda:d.measured(c,motion([-20,81,-105,0,-25,1],c),.003))
    invalid('wrong plate',lambda:d.measured(c+[0,.2,0],b,.003))
    with tempfile.TemporaryDirectory()as tmp:
        root=Path(tmp)/'capture';shutil.copytree(src,root)
        def invalid_row(name,file,row,col,edit,manual=False):
            path=root/(file+'.csv')
            data=path.read_bytes();rows=list(csv.reader(io.StringIO(data.decode('utf-8-sig'))))
            rows[row][col]=edit(rows[row][col])
            with path.open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f,lineterminator='\n').writerows(rows)
            invalid(name,lambda:d.load(root,manual,True))
            path.write_bytes(data)
        invalid_row('unit reversed','Unit',9,2,lambda v:'NO')
        invalid_row('reference uncertainty zero','Unit',6,2,lambda v:'0')
        invalid_row('unknown limit','Unit',11,2,lambda v:'?')
        invalid_row('incomplete','Unit',5,2,lambda v:'')
        invalid_row('repeated serial','Axes',2,2,lambda v:'SYNTHETIC-1')
        invalid_row('drive swapped','Axes',6,1,lambda v:'RS06')
        invalid_row('unspecified error','Axes',3,4,lambda v:'0')
        invalid_row('altered order','Survey',4,0,lambda v:'A')
        invalid_row('chord shortened','Survey',1,3,lambda v:str(float(v)+.3))
        invalid_row('uncertain','Unit',7,2,lambda v:'.042')
        invalid_row('not a number','Survey',11,4,lambda v:'nan')
        invalid_row('repeat log','Encoder',7,4,lambda v:'SIM-0-1',True)
        invalid_row('inverted values','Encoder',7,2,lambda v:str(round(float(v)+.002,8)),True)
        invalid_row('unstable input','Encoder',1,3,lambda v:str(round(float(v)+.02,8)),True)
        invalid_row('formula','Encoder',3,2,lambda v:'='+v,True)
        with tempfile.TemporaryDirectory()as copy:
            work=Path(copy)/'copied'
            shutil.copytree(root,work)
            def anonymize(name,markers):
                file=work/(name+'.csv')
                contents=file.read_text(encoding='utf-8-sig')
                for mark in markers:contents=contents.replace(mark,'NewAcquisition')
                file.write_text(contents,encoding='utf-8-sig')
            anonymize('Unit',['SYNTHETIC','SIMULATED-REF','VIRTUAL-WCS','NO PHYSICAL MEASUREMENT'])
            invalid('renamed unit',lambda:d.load(work,True))
            anonymize('Axes',['SYNTHETIC'])
            invalid('renamed copy of center table',lambda:d.load(work,True))
            invalid('renamed copy of probe table',lambda:d.load(work,True,touch=True))
            path=work/'Survey.csv'
            def vary(path,i,j):
                lines=list(csv.reader(io.StringIO(path.read_text(encoding='utf-8-sig'))))
                lines[i][j]='%.9f'%(float(lines[i][j])+1.e-8)
                with path.open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f,lineterminator='\n').writerows(lines)
            vary(path,3,2)
            invalid('renamed copy of manual table',lambda:d.load(work,True))
            invalid('copied ARM file',lambda:d.load(work))
        normal=(root/'B.bin').read_bytes()
        def invalid_trace(key,data):
            (root/'B.bin').write_bytes(data)
            invalid(key,lambda:d.load(root,False,True))
            (root/'B.bin').write_bytes(normal)
        invalid_trace('duplicated capture',(root/'A.bin').read_bytes())
        invalid_trace('short capture',normal[:252*16])
        invalid_trace('truncated frame',normal[:-1])
        invalid_trace('dropped frame',normal[:504]+normal[756:])
        invalid_trace('wrong checksum',normal[:100]+bytes([normal[100]^1])+normal[101:])
        def adjust(raw,n,at,data):
            t=252*n;p=bytearray(raw[t:t+250]);p[at:at+len(data)]=data
            return raw[:t]+seal(bytes(p))+raw[t+252:]
        invalid_trace('angle excursion',adjust(normal,15,42,b'\x7f\xff'))
        invalid_trace('motor moving',adjust(normal,15,44,b'\x70\x00'))
        invalid_trace('motor non-reset',adjust(normal,15,38,b'\x05'))
        invalid_trace('active flag before sample',adjust(normal,13,37,b'\x04'))
    cmm=np.asarray([p for key,p in touch.nominal(12.006)])
    def touch_error(name,fn):
        ar=cmm.copy()
        fn(ar)
        invalid(name,lambda:touch.fit(ar))
    def reverse(ar):ar[6:14],ar[14:]=ar[14:].copy(),ar[6:14].copy()
    touch_error('probe depth reversed',reverse)
    touch_error('discarded sector',lambda a:a.__setitem__(7,a[8]))
    touch_error('too small bore',lambda a:a.__setitem__((slice(6,None),slice(0,2)),a[6:,:2]*.95))
    touch_error('probe centre not compensated',lambda a:a.__setitem__((slice(6,None),slice(0,2)),a[6:,:2]*(2/3)))
    touch_error('bore offset',lambda a:a.__setitem__((slice(14,None),0),a[14:,0]+.043))
    touch_error('raised burr',lambda a:a.__setitem__((1,2),.035))
    touch_error('end ring too close',lambda a:a.__setitem__((0,0),7.5))
    touch_error('deep section debris',lambda a:a.__setitem__((17,0),a[17,0]+.071))
    unc=np.full_like(RAW,.002)
    def problem(q,motor):
        d.identify(q,unc,np.degrees(motor),unc)
    fixed=SAMPLES.copy();fixed[:,3]=8.
    invalid('unobservable',lambda:problem(fixed,RAW))
    for key,i,j,shift in [('validation only',4,2,.001),('fit offset',1,1,.003),('repeat shifted',6,5,-.003),('multi-turn',3,4,2*np.pi)]:
        v=RAW.copy();v[i,j]+=shift
        invalid(key,lambda:problem(SAMPLES,v))
    for i,name in enumerate(d.ROLES):
        wide=unc.copy();wide[i,0]=.054
        invalid('uncertainty '+name,lambda:d.identify(SAMPLES,unc,np.degrees(RAW),wide))
    return tests
def resolution(v):
    """Calculated sensitivity for this synthetic orientation and measured residual only."""
    data=[]
    for name,p in v['poses'].items():
        lo=0.;hi=.08
        for _ in range(40):
            mid=.5*(lo+hi)
            step=d.inverse_radii(p['q_deg'],np.array(v['centers_mm']['REF']),mid+max(p['residual_mm']))[0]
            if max(step+p['motor_radius_deg'])>=.055:hi=mid
            else:lo=mid
        data.append(dict(pose=name,limit_mm=lo,limiting_axes=[i+1 for i,u in enumerate(step+p['motor_radius_deg'])if abs(u-.055)<1.e-7]))
    return data
def main():
    a=create()
    c=d.load(d.OUT/'Example',demo=True,touch=True)
    tests=negative()
    bounds=sweep()
    info=dict(scope='Synthetic. Independent forward geometry. Bounds conditional on stated errors and ideal rigid nominal links.',
           synthetic=True,hardware_tests=0,trace_image_sha256=hashlib.sha256(IMAGE.read_bytes()).hexdigest(),
           compensated_points=704,fit_count=len(c['probe_fits']),
           fitted_challenge_mm=c['max_forward_check_mm'],touch_sha256=c['source_sha256']['Touch.csv'],
           max_contact_residual_mm=max(f['max_radial_residual_mm']for f in c['probe_fits'].values()),
           input_digests=a['source_sha256'],motor_signs=SIGN.tolist(),injected_zero_rad=ZERO.tolist(),axes=a['axes'],
           independent_forward_max_mm=a['max_forward_check_mm'],tip_bounds=a['ideal_tcp_offset'],
           touch_setup_sensitivity=resolution(c),synthetic_rejections=len(tests),negative_tests=tests,uncertainty_sweep=bounds)
    (d.OUT/'Verification.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('rejections',len(tests),'radii',bounds['max_fraction_of_stated_bound'])
if __name__=='__main__':main()
