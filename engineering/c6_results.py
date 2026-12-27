"""Convergence tables and orthographic plots of calculated elastic fields."""
from pathlib import Path
import json,sys
import numpy as np
from .c6_structure import EDGES,TRIS,TMP,D,spots,G,ACC,solve
from .export import writecsv
from a350.vision import write

SIZES={k:[3.50,2.50,1.75]if k!='C61'else[3.50,2.50,2.25]for k in ('PB2','PB2L','PB1','C61')}
def name(k,h):return TMP/f'{k}-{h:g}'
def summaries():
    raw=[];loads=[];cases={};bounds={}
    for k,sizes in SIZES.items():
        prev=None;changes=[]
        for h in sizes:
            row=json.loads(Path(str(name(k,h))+'.json').read_text(encoding='utf8'))
            assert row['item']==k and row['h_mm']==h and row['acc_m_s2']==ACC
            limits=[row['patch_error'],row['residual'],row['force_error'],row['moment_error_Nmm']*.01]
            assert max(limits)<1.e-6 and abs(row['volume_error_pct'])<.5 and row['min_quality']>0.
            assert abs(sum(row['seat_N'])-row['total_N'])<1.e-6
            keys='nodes tets dof min_quality volume_error_pct E_MPa poisson total_N own_N down_mm up_mm peak_vm_MPa q995_MPa energy_Nmm'.split()
            delta=100*(row['down_mm']/prev-1.)if prev is not None else ''
            if delta!='':changes.append(delta)
            raw.append([k,h,*[row[v]for v in keys],*row['at_mm'],*limits[:3],row['moment_error_Nmm'],delta])
            prev=row['down_mm']
        assert abs(changes[-1])<1.
        cases[k]=row
        S,P=spots(k)
        for (x,y,z,r),N in zip(S,row['seat_N'],strict=True):loads.append([k,'支承',x,y,z,r,'',N])
        for (x,y,z,r),a in zip(P,row['patch_mm2'],strict=True):loads.append([k,'加载',x,y,z,r or'P14',a,-(row['total_N']-row['own_N'])/len(P)])
        bounds[k]=dict(down_mm=row['down_mm'],last_pct=changes[-1],equiv_g=round(row['total_N']/ACC*1.e3,5),
            q995_MPa=row['q995_MPa'],max_vm_MPa=row['peak_vm_MPa'])
    writecsv(D/'Meshes.csv',('part max_h_mm '+' '.join(keys)+' x_mm y_mm z_mm bend_error residual force_error moment_error_Nmm change_pct').split(),raw)
    writecsv(D/'Forces.csv','件号 边界 X Y Z 外半径或轮廓 平面载荷面积_mm2 Fz_N'.split(),loads)
    report=dict(scope='Linear elastic, four separate load cases with total downward 3 g each, including body weight. Q995 is the 99.5% volume quantile of maxima among 4 Gauss points per tet. Rigid bilateral seats. No impact, thread, preload, slip or creep qualification. Peaks are mesh dependent.',
        rows=len(raw),results=bounds,bridge_displacement_ratio=cases['PB2L']['down_mm']/cases['PB2']['down_mm'],
        bridge_saved_g=round((cases['PB2']['own_N']-cases['PB2L']['own_N'])*1000/ACC,5),
        max_final_abs_change_pct=max(abs(v['last_pct'])for v in bounds.values()))
    write(D/'Elastic.json',report)
    print('elastic',report['bridge_saved_g'],report['max_final_abs_change_pct'],flush=True)
    return cases

def surface(ids,X):
    tri=ids[:,TRIS].reshape(-1,3)
    _,first,n=np.unique(np.sort(tri,axis=1),axis=0,return_index=True,return_counts=True)
    assert set(n)=={1,2}
    ii=first[n==1]
    i,j=np.divmod(ii,4)
    mids=np.array([np.nonzero(np.isin(EDGES,k).all(1))[0]+4 for k in TRIS])
    aux=ids[i[:,None],mids[j]]
    f=np.column_stack([tri[ii],aux])
    split=np.array([[0,3,4],[1,3,5],[2,4,5],[3,4,5]])
    return f[:,split].reshape(-1,3),np.repeat(i,4)
def fields(k,from_below=False):
    # Compute actual projection on the exposed surface, retaining the nearest
    # triangle for each pixel. Subdivide at all P2 midsides for display.
    from PIL import Image
    with np.load(str(name(k,SIZES[k][-1]))+'.npz')as src:
        X,U,vm,ids=[src[key]for key in ['X','U','vm','ids']]
    f,t=surface(ids,X)
    if from_below:X=X*[-1.,1.,-1.]
    a=X[f]
    scale=10.;h,w=np.ceil(np.ptp(X[:,:2],axis=0)[::-1]*scale).astype(int)
    if h%2:h+=1
    if w%2:w+=1
    p=a[:,:,:2]*[scale,-scale]+[w*.5-.5,h*.5-.5]
    u=p[:,1:]-p[:,:1]
    good=abs(np.linalg.det(u))>1.e-7
    z=np.full((h,w),-1.e6)
    d=np.zeros_like(z);v=np.zeros_like(z)
    for r in np.flatnonzero(good):
        x0,y0=np.maximum(0,np.ceil(p[r].min(0)).astype(int))
        x1,y1=np.minimum([w,h],np.floor(p[r].max(0)).astype(int)+1)
        if x1<=x0 or y1<=y0:continue
        y,x=np.mgrid[y0:y1,x0:x1]
        b=(np.stack([x,y],axis=2)-p[r,0])@np.linalg.inv(u[r])
        weights=np.dstack([1.-b.sum(2),b])
        depth=weights@a[r,:,2]
        sl=np.s_[y0:y1,x0:x1]
        use=(weights.min(2)>-1e-6)&(depth>z[sl])
        z[sl][use]=depth[use]
        d[sl][use]=(-weights@U[f[r],2])[use]
        v[sl][use]=vm[t[r]]
    # Shared scale for PB2 and PB2L. A white pixel is a through aperture.
    disp=.05 if k.startswith('PB2')else(.10 if k=='PB1'else .060)
    stress=1. if k=='C61'else 12.
    palette=np.array([[16,40,78],[8,100,139],[17,157,151],[169,207,104],[253,213,80],[235,118,45],[167,29,52]])
    for key,raw,top in [('down',d,disp),('stress',v,stress)]:
        s=np.clip(raw/top,0.,1.)*(len(palette)-1)
        j=np.minimum(s.astype(int),len(palette)-2)
        image=palette[j]+(palette[j+1]-palette[j])*(s-j)[:,:,None]
        image[z<=-1.e5]=255.
        result=Image.fromarray(image.round().astype(np.uint8))
        result.save(TMP/(k+'-'+key+('-reverse'if from_below else '')+'.png'),optimize=True)
    assert z.max()>-20.
    print(k,'plot',w,h,'faces',len(f),'bottom',from_below,flush=True)
if __name__=='__main__':
    if '--solve'in sys.argv:
        for k,sizes in SIZES.items():
            for h in sizes:solve(k,h)
    summaries()
    if '--plot'in sys.argv:
        for k in SIZES:
            fields(k)
            fields(k,True)
