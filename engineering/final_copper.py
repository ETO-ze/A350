"""Reconstruct the copper connected components from the three actual CAM zips.

No CAD editor, assigned trace nets or net labels used when joining regions.
IPC-D-356A comes in only after geometric extraction. The existing project
parser deliberately rejects unknown Gerber syntax, slots and unit changes.
"""
from .final_model import ROOT,OUT,read,filehash,check,data,table,num
import numpy as np
import re,json,zipfile
from collections import Counter,defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from scipy.spatial import cKDTree
from hardware.FIO.source.rs274 import gp,drills
import shapely as sh
from shapely.geometry import LineString,Point,box

def ipc(f):
    items=[]
    lines=f.read_text(encoding='utf-8-sig').splitlines()
    check('P  UNITS  CUST 0'in lines and 'P  VER   IPC-D-356A'in lines,'IPC format',f)
    for x in lines:
        if x[:3]not in ('317','327','367'):continue
        plated=x[:3]=='317'
        hole=x[:3]!='327'
        nc=x[3:17].strip()=='N/C'
        net=x[3:17].strip()if not nc else'NC-'+str(len(items))
        pos=[float(x[42:49])*.00254,99.-float(x[50:57])*.00254]
        d=float(x[33:37])*.00254 if hole else 0.
        ref=x[20:26].strip()+'.'+x[27:31].strip()
        check(x[41]=='X'and x[49]=='Y'and x[26]=='-'and (x[37]=='P')==(plated or not hole),x)
        items.append(dict(net=net,xy=pos,d=d,layer=int(x[39:41]),nc=nc,ref=ref,plated=plated,hole=hole))
    check(items and len({tuple(x['xy'])for x in items})==len(items),'duplicate pins',f)
    return items

def regions(lst):
    # Rejoin touch contours using a 1 nm coordinate grid, three orders of
    # magnitude below the IPC rounding. Cutting the actual hole matters for
    # slots and for mixed non-plated tooling holes.
    g=sh.union_all(lst,grid_size=1e-6)
    check(g.is_valid,'invalid photoplot')
    return g

def nearest(shapes,groups):
    tree=sh.STRtree(shapes)
    # Query only shapes with overlapping expanded bounding boxes, then
    # calculate distance on the true contour, including internal cutouts.
    src,tgt=tree.query(shapes,predicate='dwithin',distance=1.50)
    include=(src<tgt)&(groups[src]!=groups[tgt])
    if not np.any(include):return None,None
    src,tgt=src[include],tgt[include]
    dd=sh.distance(shapes[src],shapes[tgt]);k=int(np.argmin(dd))
    return num(dd[k]),(int(src[k]),int(tgt[k]))

def check_native(name):
    doc=json.loads((OUT/'Electrical/Native.json').read_bytes())['source'][name]
    for p,h in doc['files'].items():check(filehash(ROOT/'hardware'/name/p)==h,'changed since native checks',name,p)
    check(doc['sch']['gate'] and doc['copper']['gate']and
          doc['sch']['count']==doc['copper']['count']==doc['ratlines']==0,'native DRC',name)
    return doc

def audit(name,exts):
    native=check_native(name)
    p=ROOT/'hardware'/name
    fab=p/'Fabrication'
    netlist,archive=next(fab.glob('*.ipc')),next(fab.glob('*.zip'))
    pts=ipc(netlist)
    tree=cKDTree([z['xy']for z in pts])
    maxerr=0.
    def match(xy):
        nonlocal maxerr
        err,j=tree.query(xy)
        check(err<.00182,'IPC rounding',name,xy,err)
        maxerr=max(maxerr,err)
        return int(j)
    arr=[];shapes={};pads={};diam={};holes={};ring=[];profile=[]
    parent={};local={};nets=defaultdict(set)
    def find(x):
        parent.setdefault(x,x)
        while x!=parent[x]:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def join(a,b):
        parent[find(a)]=find(b)
    with TemporaryDirectory()as td,zipfile.ZipFile(archive)as z:
        check(z.testzip()is None and len(set(z.namelist()))==len(z.namelist()),'corrupt zip',name)
        root=Path(td)
        for f in z.namelist():
            check(Path(f).name==f and '..'not in f,'unexpected archive member',f)
            (root/f).write_bytes(z.read(f))
        check(len([q for q in root.iterdir()if q.suffix in ['.GTL','.GBL']or re.fullmatch(r'\.G[0-9]+',q.suffix)])==len(exts),'layer count')
        # All three releases have a single rectangular centreline outline.
        # The plot reader uses a common Y=99 origin even on the small YT1.
        border,=root.glob('*.GKO')
        contour=re.findall(r'^G01X(-?\d+)Y(-?\d+)D0([12])\*',border.read_text(encoding='ascii'),re.M)
        w,h=(34.,30.)if name=='YT1'else(99.,99.)
        check([(int(x)/1.e5,int(y)/1.e5,k)for x,y,k in contour]==
              [(0.,0.,'2'),(0.,h,'1'),(w,h,'1'),(w,0.,'1'),(0.,0.,'1')],'outline',contour)
        outline=box(0.,99.-h,w,99.)
        def put(ext,test,family,value,i,j,ref=''):
            profile.append(dict(board=name,layer=ext,measure=test,family=family,
                   nominal_mm=num(value),source=i,neighbor=j,reference_mm=ref,
                   below_ref_1um=''if ref==''else int(value+.001<ref)))
        plated=set();npth=set();slots={}
        for blind,f in [(False,'Drill_PTH_Through.DRL'),(True,'Drill_NPTH_Through.DRL')]:
            spans={}
            for pos,d in drills(root/f,spans).items():
                ix=match(pos);e=pts[ix]
                check(ix not in holes and e['hole']and e['plated']!=blind,'hole type',name,ix)
                check(abs(e['d']-d)<.0013,'diameter',e['ref'],e['d'],d)
                x,y=pos;dy=(spans.get(pos,d)-d)/2
                h=LineString([(x,y-dy),(x,y+dy)])if dy else Point(pos)
                if dy:slots[ix]=[d,spans[pos]]
                holes[ix]=h.buffer(d/2,quad_segs=32)
                diam[ix]=d
                (npth if blind else plated).add(ix)
        check(len(holes)==sum(y['hole']for y in pts),'drill coverage')
        def family(i):return 'NPTH'if i in npth else'VIA'if pts[i]['ref']=='VIA.'else'PTH'
        def feature(i):
            x,y=pts[i]['xy']
            return pts[i]['ref']+'@%.3f,%.3f'%(x,y)
        check(sum(family(i)=='VIA'for i in holes)==native['vias'],'via count')
        # Exhaustive drilled edge spacing. Keep the closest instance per class.
        hi=np.array(sorted(holes));wall_set=np.array([holes[k]for k in hi],dtype=object)
        dridx=sh.STRtree(wall_set)
        for kind in sorted(set(map(family,hi))):
            ix=np.where([family(i)==kind for i in hi])[0]
            g=wall_set[ix]
            border_gap=sh.distance(g,outline.boundary)
            put('all','hole-board',kind,min(border_gap),feature(hi[ix[border_gap.argmin()]]),'outline')
            aa,bb=dridx.query_nearest(g,exclusive=True,all_matches=False)
            gaps=sh.distance(g[aa],wall_set[bb])
            i=gaps.argmin()
            put('all','hole-hole',kind,min(gaps),feature(hi[ix[aa[i]]]),feature(hi[bb[i]]))
        rays=regions(list(holes.values()))
        need={i for i,o in enumerate(pts)if not o['hole'] or o['plated']}
        for layer,ext in enumerate(exts,1):
            fn,=root.glob('*.'+ext)
            parts=list(gp(fn));st={};tr=[]
            for kind,geom,tag,pos,ap,points in parts:
                if kind=='pad':
                    ix=match(pos)
                    check(ix not in st,'duplicate flash',name,ext,ix)
                    st[ix]=geom
                if kind=='line' and tag=='Track':tr.append(ap[1][0])
            expected={j for j,v in enumerate(pts)if v['layer']in (0,layer)}
            check(set(st)==expected,'flash coverage',name,ext,len(st),len(expected))
            pads[ext]=st
            smd=np.array([j for j in st if j not in holes])
            if len(smd)>1:
                d,pair=nearest(np.array([st[j]for j in smd],dtype=object),np.array([pts[j]['net']for j in smd]))
                if pair:put(ext,'adjacent-SMD','different_nets',d,*[feature(smd[z])for z in pair],.15)
            fill=regions([a[1]for a in parts])
            raw=sh.difference(fill,rays,grid_size=1e-6)
            sides=np.array([r for r in sh.get_parts(raw)if r.area>1.e-7],dtype=object)
            idx=sh.STRtree(sides)
            links=defaultdict(set)
            slivers=0
            for ix in sorted(expected-npth):
                if ix in plated:
                    # Every plated wall meeting copper is a vertical edge.
                    # The same tool makes the slot, not a circular opening
                    # whose diameter equals the long dimension of the slot.
                    wall=holes[ix]
                    gids=idx.query(wall,predicate='dwithin',distance=2.e-6)
                    d=sh.distance(wall,st[ix].boundary)if st[ix].covers(wall)else -1.
                    ring.append(dict(board=name,layer=ext,site=ix,component=pts[ix]['ref'],
                                     drill_mm=diam[ix],slot_mm=slots.get(ix,['',''])[1],ring_mm=num(d)))
                else:gids=idx.query(Point(pts[ix]['xy']),predicate='intersects')
                check(len(gids)>=1,'unconnected land',name,ext,ix,pts[ix]['ref'])
                for j in gids:
                    join((ext,int(j)),ix)
                    links[int(j)].add(ix)
            for j,region in enumerate(sides):
                if not links[j] and region.area<.0001:slivers+=1
            shapes[ext]=sides;local[ext]=links
            arr.append(dict(board=name,layer=ext,flashes=len(st),tracks=len(tr),thinnest_track_mm=min(tr)if tr else'',
                exposed_components=len(sides),unassigned_over_0p0001_mm2=sum(not links[j]and r.area>=.0001 for j,r in enumerate(sides)),
                tiny_unassigned=slivers,pours=sum(v[0]=='reg'for v in parts),min_distinct_mm='',nearest_pair=''))
        e=defaultdict(set)
        for ix in sorted(need):
            net=pts[ix]['net']
            e[find(ix)].add(net)
            nets[net].add(find(ix))
        opens={k:len(g)for k,g in nets.items()if len(g)!=1}
        shorts=[sorted(v)for v in e.values()if len(v)>1]
        for row in arr:
            ext=row['layer'];metal=shapes[ext]
            valid=[i for i in range(len(metal))if local[ext][i]]
            labels=np.array([','.join(sorted(e[find((ext,i))]))for i in valid])
            check(np.all(sh.covers(outline,metal[valid])),'boundary',name,ext)
            gap_edge=sh.distance(metal[valid],outline.boundary)
            put(ext,'copper-board','nets',min(gap_edge),labels[gap_edge.argmin()],'outline')
            # Drill wall to a genuinely different conductor. Omit intentional
            # same-net copper. Isolation to orphan polygons is reviewed apart.
            tr=sh.STRtree(metal[valid])
            inner=ext not in ('GTL','GBL')
            for kind in sorted(set(map(family,hi))):
                ii=np.where([family(i)==kind for i in hi])[0]
                site=hi[ii];geo=wall_set[ii]
                if kind!='NPTH':
                    r=min((z for z in ring if z['layer']==ext and family(z['site'])==kind),key=lambda z:z['ring_mm'])
                    put(ext,'flash-ring',kind,r['ring_mm'],feature(r['site']),'land',
                        ''if kind=='VIA'else .15 if len(exts)>2 else .18)
                available=np.array([pts[i]['net']for i in site])
                for radius in [.8,2.,5.,150.]:
                    a,b=tr.query(geo,predicate='dwithin',distance=radius)
                    mask=(available[a]!=labels[b]) if kind!='NPTH'else np.ones(len(a),dtype=bool)
                    if np.any(mask):break
                check(mask.any(),'no unrelated conductor',name,ext,kind)
                a,b=a[mask],b[mask]
                ds=sh.distance(geo[a],metal[valid][b]);l=ds.argmin()
                put(ext,'hole-different-copper',kind,min(ds),feature(site[a[l]]),labels[b[l]],
                    (.30 if inner else .28)if kind=='PTH'else .2)
            distance,pair=nearest(metal[valid],labels)
            if pair is not None:
                row.update(min_distinct_mm=distance,nearest_pair='/'.join(labels[list(pair)]))
        sch,=list((p/'sch').rglob('*.esch2'))
        pcb,=list((p/'pcb').rglob('*.epcb2'))
        ncs=[v['ref']for v in pts if v['nc']and v['ref']!='.']
        no_conn=sum('"key":"NO_CONNECT"'in s for s in sch.read_text(encoding='utf8').splitlines())
        check(no_conn==len(ncs),name,no_conn,ncs)
        template=next(json.loads(s.split('||')[1][:-1])['name']for s in pcb.read_text(encoding='utf8').splitlines()
                      if s.startswith('{"type":"RULE_TEMPLATE"'))
        thinnest=min(r['thinnest_track_mm']for r in arr if r['tracks'])
        gap=min(r['min_distinct_mm']for r in arr if r['min_distinct_mm']!='')
        minring=min(t['ring_mm']for t in ring)
        return dict(board=name,zip_sha=filehash(archive),ipc_sha=filehash(netlist),template=template,
            copper_layers=len(exts),plated=len(plated),NPTH=len(npth),slots=len(slots),NC_designators=sorted(ncs),
            plated_or_smt_IPC=len(need),signal_and_power_nets=sum(not k.startswith('NC-')for k in nets),
            disconnected_nets=opens,shorted_groups=shorts,
            min_diameter_mm=min(diam[i]for i in plated),min_flash_ring_mm=minring,
            min_slot_ring_mm=min((r['ring_mm']for r in ring if r['slot_mm']!=''),default=None),
            min_trace_mm=thinnest,min_between_nets_mm=gap,
            largest_registration_delta_mm=num(maxerr),unlabelled=sum(r['unassigned_over_0p0001_mm2']for r in arr),
            n_components=native['components'],vias=native['vias']),arr,ring,profile

def main():
    specs={'FIO':['GTL','GBL'],'YT1':['GTL','GBL'],'S2':['GTL','G1','G2','G3','G4','GBL']}
    summary=[];layers=[];slots=[];rules=[]
    for name,exts in specs.items():
        r,a,g,p=audit(name,exts);rules.extend(p)
        print(name,r['signal_and_power_nets'],r['min_trace_mm'],r['min_between_nets_mm'],r['min_flash_ring_mm'],
              str(r['disconnected_nets'])[:120],str(r['shorted_groups'])[:95],r['unlabelled'],flush=True)
        summary.append(r);layers.extend(a)
        slots.extend(v for v in g if v['slot_mm']!='')
    data('Electrical/Copper.json',dict(results=summary,
         method='RS274 native subset to copper polygons, actual drilled holes subtracted, plated walls bridge layers. Geometric components compared to IPC-D-356A after extraction. Nominal polygon approximation. Inner films included. No plating tolerances, solder, SI, PI or thermal evidence.'))
    table('Electrical/Layers.csv',layers)
    table('Electrical/Slots.csv',slots)
    table('Electrical/Clearances.csv',rules)
    print('screen',len(rules),'review',sum(x['below_ref_1um']==1 for x in rules))
    check(all(not r['disconnected_nets']and not r['shorted_groups']and r['min_between_nets_mm']>.09 and
              r['min_trace_mm']>=.09 and r['min_flash_ring_mm']>0 for r in summary),'CAM discrepancy')

if __name__=='__main__':main()
