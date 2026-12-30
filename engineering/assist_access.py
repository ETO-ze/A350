"""Tool and insertion volumes for the S48 exchange. No real equipment.

Check the stripped assembly during H1-H3. For the cover use the full
re-imported 2,107-body station at W01, including all routed conductors.
A stage may remove its later parts, but never obstacles from earlier steps.
"""
from collections import Counter
import json
from math import sqrt
import sys
import numpy as np
from .assist_model import D,build,armset,coordinates,STORE,LOWER,UPPER,service,REPLACED
from .assist_fit import host,physical,alias,parts,addon,skins,late
from .assist_sweep import sample,save
from .assist_load import n
from .assist_station import imported,digest
from .assist_cells import cells,grid
from .j45_infeed import resolve
from .geometry import offset,XP,move,cyl,box,rz,HEAD,bbox,SOCKET
from .wrist_parts import distance,common
from .strand_path import carrying
from .export import writecsv

SPAN=125.
CABLE={'Dress','P0','Trunk','Bus1-Trunk','Y21-Trunk','Y11','Y12','M3','Y21','Y22'}


class Check:
    def __init__(self):
        self.results=[]
        self.counts=Counter()
        self.blocked=[]

    def scene(self,step,angle,geom):
        self.names=list(geom)
        self.b=[[u,bbox(v)]for u,v in geom.items()]
        self.shape=geom
        self.stage=step
        self.q=angle
        self.bb=np.array([a[1]for a in self.b])
        self.cache={}

    def test(self,k,kind,s,exclude=(),profile='',slide=0.):
        b=bbox(s)
        b[1,0]+=slide
        gaps=np.linalg.norm(np.maximum(self.bb[:,0]-b[1],b[0]-self.bb[:,1]).clip(min=0.),axis=1)
        p=-1
        d=1.e6
        z=''
        mode=''
        hits=tries=0
        for i in np.argsort(gaps):
            o=self.names[i]
            if o in exclude:continue
            hits+=1
            if gaps[i]>=max(d,.0001):continue
            g=self.shape[o]
            r=float(gaps[i])
            m='box'
            if r<4.:
                if o.split('/',1)[0]in CABLE:
                    if o not in self.cache:self.cache[o]=cells(g)
                    # Conservative for each cable surface patch. A sliding
                    # blanket is checked by its full rectangular extent.
                    hull=s if not slide else box(*b.T.ravel())
                    zone=grid(hull,self.bb[i],b,self.cache[o],.10)
                    if zone is not None:
                        r,ex=zone
                        self.counts['grid']+=1
                        self.counts['patches']+=ex
                        m='hull'
                    else:m='exact'
                else:m='exact'
                if m=='exact':
                    tries+=1
                    if slide:
                        rw=move(s,offset(x=.025))
                        try:
                            tests,_,_,r=resolve(rw,g,slide-.025,1,.006)
                            self.counts['sweep']+=tests
                        except ValueError as e:
                            print('sweep',k,kind,o,e,flush=True)
                            self.blocked.append([k,kind,o,str(e)])
                            r=0.
                        m='interval'
                    else:
                        r=distance(s,g)
                        if r<.0001:
                            vol=common(s,g)
                            if vol>.00001:
                                print('blocked',k,kind,o,n(vol),flush=True)
                                self.blocked.append([k,kind,o,n(vol)])
            if r<d:
                d=r
                z=o
                mode=m
        self.counts['pairs']+=hits
        self.counts['near']+=tries
        self.results.append([self.stage,n(self.q),k,kind,profile,n(d),z,mode,hits,tries])
        print(self.stage,k,kind,n(d),z,mode,flush=True)

    def screw(self,k,T,m,grip,exclude=()):
        # Full diameter shank in the clearance stack. Stop before entering
        # tapped parts. Head path also covers a bit of the stated diameter.
        R=HEAD[m]/2
        skip={k,*exclude}
        if grip:
            self.test(k,'shank',move(cyl(m/2,-grip+.03,SPAN),T),skip,'D%g'%m)
        self.test(k,'head+driver',move(cyl(R,.025,SPAN),T),skip,'D%g / AF%g'%(2*R,SOCKET[m]))
        if k.startswith(('S48-L.','S48-U.')):
            self.test(k,'rib-corridor',move(cyl(R,2.,SPAN),T),skip,'D%g'%HEAD[m])

    def export(self,key):
        writecsv(D/(key+'.csv'),'stage J2_deg part check tool_mm gap_mm nearest method pairs near'.split(),self.results)
        save(key,dict(stations=len(self.results),counts=dict(self.counts),blocked=self.blocked,
            slide_mm=SPAN,approach='Along +X from final. For free sliding sheets check 0.025 to 125 mm, endpoint separately in Fit. Excludes fixtures and operator.'))
        assert not self.blocked,self.blocked


def nut_feed(c,h,F,side):
    # Insert the nut on the inside of the lug, then advance into the stud.
    # Include a thin open spanner beyond the stud tip during the lateral feed.
    k='N4-'+side
    T=h[k].world(F)
    A=T@rz(90. if side=='U'else -32.)
    # Radial AF7 nut + thin head tangent envelope down to its starting point.
    # Use a flat-bottom U-shaped prism plus a round nose (over the stud).
    from .geometry import join
    # At U there is no space for a full-thickness socket. The 3.2 mm
    # nut fits outside the thinner 2.5 mm open jaw on both sides.
    for name,r,l,b in [('nut',4.10,-8.60,-5.40),('jaw',6.55,-8.25,-5.75)]:
        cap=join(cyl(r,l,b),box(0.,55.,-r,r,l,b))
        c.test(k,name+'-feed',move(cap,A),[k],'D%g x %g'%(2*r,b-l))
    # At U feed across +V to avoid the high K12B nose. Once started
    # remove the carrier sideways. Use the working sector in Service.csv.
    from .geometry import cut
    jaw=box(4.1,51.,-3.,3.,-8.25,-.15)
    c.test(k,'start-handle',move(jaw,A),[k],'W6 × 51')
    tube=cut(join(cyl(4.1,-8.6,-.15),cyl(6.55,-8.25,-.15)),cyl(2.05,-9.,.5))
    c.test(k,'start',move(tube,A),[k],'D13.1 / d4.1')


def early():
    c=Check()
    a=build()
    h=host(a)
    ss={x['id']:x for x in a.screws}
    extra={alias(k)for k,x in addon(a).items()if x.stage in ('H1s','H2s')and not k.startswith('N4-')}
    base={k for k in parts('H3')if k in h}
    fixed={k for k in parts('H1')if k in h}|{k for k in extra if h[k].group=='1'}
    upper={k for k in parts('H2')if k in h and k not in fixed}|{k for k in extra if h[k].group=='2'}
    upper|={alias(k)for k in skins(a)}
    combined=fixed|upper|base
    q=sample(45.)
    F=coordinates(q)
    for op,keys,prefix in [('H1s',fixed,'S48-L.'),('H2s-1',upper-{'S48-U','S48-U.01','S48-U.02','D-U'},'K12.'),
                          ('H2s-2',upper,'S48-U.'),('H3',combined,'A21.')]:
        c.scene(op,45.,physical(h,q,keys))
        for k in sorted(keys):
            if not k.startswith(prefix)or (op=='H3'and int(k.split('.')[1])>6):continue
            t=ss[k]
            c.screw(k,h[k].world(F),t['m'],t['grip'])
        if op=='H1s':
            T=h['P-LO'].world(F)
            pack={k for k in keys if '-LO' in k}
            for r,p,z,w in [(8.,.025,SPAN,'seat'),(5.,-9.7,SPAN,'register'),(7.7,-145.,-10.025,'rear socket')]:
                c.test('P-LO',w,move(cyl(r,p,z),T),pack|({'A11'}if w=='register'else set()),'D%g'%(2*r))
            c.screw('P-LO.01',h['P-LO.01'].world(F),6,29.1)
        if op in ('H1s','H2s-2'):
            k='S48-L'if op=='H1s'else 'S48-U'
            excluded={o for o in keys if o.startswith(k+'.')}|{k,'D-'+k[-1]}
            c.test(k,'slide',c.shape[k],excluded,'+X',SPAN)
    for length in (165.5,168.,170.5):
        q=sample(service(length))
        F=coordinates(q)
        c.scene('H3d',q[1],physical(h,q,combined|set(STORE)|{'N4-L','N4-U'}))
        for side in ('U','L'):nut_feed(c,h,F,side)
    q=sample(70.)
    c.scene('H3e',70.,physical(h,q,combined|late(a)))
    c.screw('P-HI.01',h['P-HI.01'].world(coordinates(q)),6,29.1)
    c.export('Entry')


def outer():
    c=Check()
    a=build()
    q=carrying()
    F=coordinates(q)
    M=np.linalg.inv(F['1'])
    hall=imported()
    stage={(k.split('_')[0]if g=='S48'else g+'/'+i+'/'+k):move(v,M)
           for (g,i,k),v in hall.items()}
    assert len(hall)==len(stage)
    c.scene('L3s',q[1],stage)
    items={k:x for k,x in armset(a).items()if x.stage in ('L3s','F4s')}
    posts={k for k in items if k.startswith('S48-T')}
    trim={k for k in items if k.startswith(('S48-G','S48-V','S48-S'))}
    frame=set(items)-trim-posts
    ss={x['id']:x for x in a.screws}

    def pose(k):
        T=items[k].T
        assert np.max(abs(T-M@items[k].world(F)))<.00001
        return T
    # The three posts are added after removing J45 but BEFORE HP. Omit
    # only the explicitly later wiring trunks and the shroud assembly.
    skip={k for k in stage if k.split('/',1)[0] in ('P0','Trunk','Bus1-Trunk','Y21-Trunk')}
    c.stage='F4s'
    for k in sorted(posts):
        T=pose(k)
        for kind,r,p,z in [('rotate',10/sqrt(3),.025,SPAN+56.),('socket',7.7,40.,SPAN+56.)]:
            c.test(k,kind,move(cyl(r,p,z),T),trim|frame|{k}|skip,'D%.3f'%(2*r))
    # One positive interference witness if the long socket is used late.
    witness=next(k for k in stage if k.startswith('Y21-Trunk/')and k.endswith('/AX-08'))
    vol=common(move(cyl(7.7,40.,SPAN+56.),pose('S48-T3')),stage[witness])
    print('counterexample',witness,n(vol),flush=True)
    assert vol>1.
    # Preassemble frame, ten individual sleeves, PC and trim on the bench.
    # The three post holes are free after this operation.
    leave=set(stage)-trim-{'S48-F'}
    c.stage='V-bench'
    c.test('S48-V','slide',stage['S48-V'],leave|trim,'+X',SPAN)
    for k in sorted(trim):
        if k.startswith('S48-S'):
            c.test(k,'sleeve',move(cyl(2.15,.025,SPAN),pose(k)),leave|{k}|{u for u in trim if u.startswith('S48-G')},'D4.3')
    c.test('S48-G','slide',stage['S48-G'],leave|{u for u in trim if u.startswith('S48-G')},'+X',SPAN)
    for k in sorted(trim):
        if k.startswith('S48-G.'):c.screw(k,pose(k),3,ss[k]['grip'],leave)
    # Short-arm 3 mm service key, special tool. 126 mm long keys foul Q61.
    # The reference sweep envelopes up to 8 x 85, handle starting
    # above the seating surface x=78, repeated indexing every 60 deg.
    c.stage='L3s'
    for k in ('S48-F.01','S48-F.02'):
        c.screw(k,pose(k),4,ss[k]['grip'])
    from .geometry import join,path
    k='S48-F.03'
    T=pose(k)
    c.test(k,'shank',move(cyl(2.,-1.57,16.4),T),[k],'D4')
    c.test(k,'head',move(cyl(3.5,.025,20.4),T),[k],'D7')
    # Translate disengaged bolt between x=80 and 94 toward +Y, then out.
    c.test(k,'retrieve',box(80.,94.,33.95,179.,127.45,134.55),[k],'+Y 137')
    c.test(k,'bit',move(cyl(1.76,1.8,20.4),T),[k],'AF3')
    # A continuous 62 degree sector with 2.25 radius clearance around
    # the centreline, clipped at R85. The +20 deg offset clears K21.
    from .geometry import op,BRepAlgoAPI_Common
    s=path((0.,-2.64),[(132.,-82.),(132.,82.),(0.,2.64)],5.6,20.4)
    sh=op(BRepAlgoAPI_Common,join(s,cyl(2.25,5.6,20.4)),cyl(85.,5.,21.))
    c.test(k,'handle',move(sh,T@rz(20.)),[k],'D4.5 x 85 | -11..+51')
    c.test(k,'feed-key',box(86.2,94.,35.,308.,128.5,133.5),[k],'+Y 138')
    # Combined window module slides X +6, Z +100 then X +125.
    # Use three solids containing frame edges, bezels, sleeve screws
    # and trim. Keep the low cutout on the -Y side of the frame.
    exclude=frame|trim
    covers=trim|{'S48-F'}
    blocks=[(72.,78.,-61.,-35.,155.,330.),
            (72.,78.,-35.,97.,123.,330.),
            (78.,84.7,-32.,92.,187.,330.)]
    # Verify the boxes really contain each solid. Slice the lower left
    # corner on the actual STEP to establish the cutout floor.
    for name in covers:
        eb=bbox(stage[name])
        if name=='S48-F' or name.startswith('S48-G.'):
            corner=common(stage[name],box(71.,78.,-65.,-35.,118.,155.))
            assert corner<1.e-5,(name,corner)
            assert np.all(eb[0]>=[71.999,-61.001,122.999]) and np.all(eb[1]<=[84.701,97.001,330.001])
            if name=='S48-F':assert eb[1,0]<=78.001
            else:assert eb[0,0]>71.999 and eb[0,1]>-32. and eb[0,2]>187.
        else:
            assert np.all(eb[0]>=[77.999,-32.,187.]) and np.all(eb[1]<=[84.701,92.,330.001])
    for j,(x,w,y,u,z,v)in enumerate(blocks,1):
        for kind,e in [('gap-X',(x+.025,w+6.,y,u,z,v)),
                       ('lift-Z',(x+6.,w+6.,y,u,z,v+100.)),
                       ('release-X',(x+6.,w+131.,y,u,z+100.,v+100.))]:
            c.test('V'+str(j),kind,box(*e),exclude,'6 / 100 / 125')
    c.export('CoverAccess')
    save('Lift',dict(reference='W01 in G1',travel_mm=[[6,0,0],[0,0,100],[125,0,0]],
        window=sorted(covers),volumes=blocks,clearance_check='swept rectangular supersets, no operator, screw starting from .025',
        late_socket_interference_mm3=n(vol),conflict=witness,posts_before='HP',
        key='AF3 special tool 7.5 x 80, required actual envelope checked separately; index -11 to +51 deg from +Y. Handle inside limit x=79.2 mm, x=94 maximum'))


if __name__=='__main__':
    if len(sys.argv)==1 or 'early'in sys.argv:early()
    if len(sys.argv)==1 or 'outer'in sys.argv:outer()
