"""A61 removable D61 ring gauge. Cold, independently measured static samples.
All transforms are right-handed, column vectors, mm. Nothing here writes a site profile.
"""
from pathlib import Path
from itertools import combinations
from math import sin,cos,pi,radians,degrees
import csv,hashlib,json,math
import numpy as np
from . import kinematics as k,spec as s,cantrace
ROOT=s.ROOT
OUT=ROOT/'mechanical'/'Datum'
POINTS=np.array([[56.,0.,12.],[0.,51.,12.],[-61.,0.,12.],[0.,-54.,20.]])
PAIRS=list(combinations(range(4),2))
# Coordinates seen from the front of the gauge. A61 STEP also has x=X6,
# but its y=+Z6 and z=-Y6, so it flips about x relative to this gauge.
mount=k.offset(y=s.HUB)@k.rx(-90.)
LABELS=tuple('D'+str(i)for i in range(1,5))
def distances(points):
    return np.array([np.linalg.norm(points[i]-points[j])for i,j in PAIRS])

# The last three states are never used to choose the sign or estimate the zero.
FIT='ABCD'
CHECK='EF'
REPEAT='R'
ROLES=FIT+CHECK+REPEAT
ALL=range(6)
QUANT=degrees(12.57/65535.)
SCOPE='离线刚体一致性检查。拟合值不写入 Site.json，不授权运动或上电。'
def need(ok,msg):
    if not ok:raise ValueError('D61 | '+msg)
def vectors(T,points):
    return points@T[:3,:3].T+T[:3,3]
def absolute(points,xyz):
    """Right-handed orthogonal Procrustes fit. Reject reflections, also out-of-plane."""
    P,Q=points.mean(0),xyz.mean(0)
    X=points-P
    U,sv,Vt=np.linalg.svd(X.T@(xyz-Q))
    need(sv[-1]>1.,'测量点退化，核对 D4 高台')
    R=Vt.T@U.T
    need(np.linalg.det(R)>.999999,'镜像或点序错误')
    T=k.transform(R,Q-R@P)
    err=np.linalg.norm(vectors(T,points)-xyz,axis=1)
    return T,err
def inverse_radii(q,points,total_mm):
    """Conservative component error for the indicated centres and nominal rigid chain only.

    ||per-point error|| <= total_mm includes largest fit residual. For centered
    cloud X and unknown axis n, sum ||dR x||² = (2sin(theta/2))² *
    (trace(X'X) - n'X'X n). Centring cannot increase the sum of squared errors.
    Bound the inverse by a wrist ball and monotonic branch intervals.
    """
    P=points.mean(0)
    eig=np.linalg.eigvalsh((points-P).T@(points-P))
    chord=math.sqrt(len(points)/sum(eig[:2]))*total_mm
    need(0<chord<.1,'测量误差过大')
    angle=2*math.asin(chord/2)
    dw=total_mm+chord*np.linalg.norm(P+[0,0,s.HUB])
    x,y,z=k.frames(q)[5][:3,3]
    r=math.hypot(x,y);rho=math.hypot(r,z-s.SHOULDER_Z)
    a,b,c,d,e,f=map(radians,q)
    L,M=s.ARM,s.FORE
    need(r>dw and rho-dw>abs(L-M) and rho+dw<L+M,'腕心接近奇异位')
    da=math.asin(dw/r);phi=math.asin(dw/rho)
    cc=[-math.acos((u*u-L*L-M*M)/(2*L*M))for u in (rho-dw,rho+dw)]
    need(radians(s.LIMITS[2][0])<cc[0]and cc[1]<radians(s.LIMITS[2][1]),'肘角区间触边')
    def psi(v):return math.atan2(M*sin(v),L+M*cos(v))
    need(all(L+M*cos(v)>0 and M+L*cos(v)>0 for v in cc),'肘解支不唯一')
    db=phi+max(abs(psi(v)-psi(c))for v in cc)
    dc=max(abs(c-v)for v in cc)
    dbc=phi+max(abs(v-psi(v)-(c-psi(c)))for v in cc)
    # U = Rx(-(b+c)) Rz(a) R. Use the geodesic triangle inequality.
    de=angle+da+dbc
    need(e+de<-radians(s.LIMITS[4][1]),'需选能唯一识别腕部的负俯仰姿态')
    swing=2*sin(de/2)/abs(sin(e))
    need(0<swing<1,'腕部角度分离不足')
    df=math.asin(swing)
    pad=np.degrees([da,db,dc,df,de,df])
    need(all(lo<v-u and v+u<hi for (lo,hi),v,u in zip(s.LIMITS,q,pad)),'角度不确定区间触及模型限位')
    return pad,dict(rotation_bound_deg=degrees(angle),wrist_bound_mm=float(dw))
def measured(points,xyz,bound):
    need(points.shape==xyz.shape==(4,3) and np.isfinite(xyz).all() and np.isfinite(points).all(),'测点须为四行三列有限值')
    need(np.max(np.linalg.norm(points-POINTS,axis=1))<=.15,'量具实测点偏离设计过大')
    need(0<bound<=.08 and np.max(abs(xyz))<1200,'中心定位上界或坐标系有误')
    differences=np.abs(distances(xyz)-distances(points))
    need(differences.max()<=2.*bound+1e-8,'六段弦长不符，检查点序、比例、刚性与温差')
    T,resid=absolute(points,xyz)
    need(np.linalg.norm(resid)<=2*bound+1e-8,'刚体配准残差过大')
    wrist=T@np.linalg.inv(mount)
    # Reconstruct a virtual seam point from the measured gauge. It is never
    # mounted alongside M01. No wrist seed or motor angle is used.
    try:q=k.solve(wrist@k.offset(y=s.TCP['none']),tool='none')
    except ValueError as exc:raise ValueError('D61 | 测量姿态超出反解分支，请检查基准、腕高与朝向')from exc
    need(np.max(np.abs(k.frames(q)[-1]@mount-T))<1.e-6,'反解回代不一致')
    dq,data=inverse_radii(q,points,bound+max(resid))
    data.update(q_deg=q.tolist(),radius_deg=dq.tolist(),residual_mm=resid.tolist(),
                max_chord_change_mm=float(differences.max()),gauge_transform=T.tolist())
    return q,dq,data
def identify(model,dm,encoder,dr):
    """Sign and zero from interval intersection, independent of held-out states."""
    q=np.asarray(model);m=np.asarray(encoder);u=np.asarray(dm)+np.asarray(dr)
    need(q.shape==m.shape==u.shape==(7,6)and np.isfinite(q+m+u).all()and(u>0).all(),'姿态或误差上界有误')
    n=len(FIT);out=[]
    for j in ALL:
        label='J'+str(j+1)
        span=float(np.ptp(q[:n,j]))
        need(span>=8.,label+' 建立值的角度跨度小于 8°')
        if max(u[:,j])>=.055:
            i=int(np.argmax(u[:,j]))
            raise ValueError(f'D61 | {label} {ROLES[i]} 合计半宽 {u[i,j]:.6f}° 过大。几何 {dm[i][j]:.6f}°，读数 {dr[i][j]:.6f}°。需小于 0.055°')
        options=[]
        for direction in (-1,1):
            z=m[:n,j]-direction*q[:n,j]
            lo=float(max(z-u[:n,j]));hi=float(min(z+u[:n,j]))
            if lo<=hi:options.append((direction,lo,hi))
        need(len(options)==1,label+' 零位区间无唯一交集。查反向间隙、多圈跳变、姿态和轴号')
        direction,lo,hi=options[0];z=(lo+hi)*.5;width=(hi-lo)*.5
        need(width<.055 and max(abs(radians(lo)),abs(radians(hi)))<=6.29,label+' 零位区间过宽或超出站点格式')
        ends=[radians(p+direction*a)for a in s.LIMITS[j]for p in (lo,hi)]
        need(max(map(abs,ends))<12.,label+' 编码器范围余量不足')
        observed=m[:,j]-direction*q[:,j]
        errors=np.abs(observed-z)
        for pos in range(n,len(ROLES)):
            need(errors[pos]<=min(.055,width+u[pos,j]),label+' '+ROLES[pos]+' 独立对照不符合')
        # The repeat is a new settled acquisition, never used to sharpen z.
        drift=abs(observed[-1]-observed[0])
        need(abs(q[-1,j]-q[0,j])<=.30,label+' A 与 R 并非同一参考姿态')
        need(drift<=min(.055,u[0,j]+u[-1,j]),label+' 回位基准或间隙偏大')
        out.append(dict(axis=j+1,model=s.MODELS[j],sign=direction,zero_rad=radians(z),
           conditional_interval_rad=[radians(lo),radians(hi)],conditional_radius_deg=width,span_deg=span,
           verify_max_deg=float(max(errors[n:-1])),repeat_difference_deg=float(drift),
           implied_encoder_limits_rad=[min(ends),max(ends)]))
    return out
def reduce_trace(data,extra,name):
    scan,windows,rows=cantrace.analyse(data)
    need(not scan['issues'],name+' Trace 记录异常 '+str(scan['issues']))
    need(25<=len(windows)<=250,name+' 需要 25–250 个完整窗口')
    m=[];u=[];lags=[]
    for j in ALL:
        label=name+' J'+str(j+1)
        block=rows[j::6]
        need(all(a['modes']=='reset'for a in block),label+' 观察到非 Reset 状态')
        need(max(abs(a['speed_rad_s'])for a in block)<.005,label+' 窗末速率过大')
        need(all(a['count2']+a['count24']>=2 for a in block),label+' 每窗至少需要两帧')
        # Use native big-endian counts to avoid intermediate round-off.
        v=np.array([int(a['raw_be'][:4],16)for a in block],float)
        need(np.ptp(v)<=1 and max(abs(v-32767.5))<31000,label+' 原码跳变或接近量程边缘')
        m.append(float(((v.max()+v.min())-65535.)*QUANT))
        u.append(float((np.ptp(v)+1)*QUANT+extra[j]))
        lags.append(dict(axis=j+1,lower=int(min(v)),upper=int(max(v)),max_abs_speed_rad_s=max(abs(a['speed_rad_s'])for a in block)))
    return np.asarray(m),np.asarray(u),dict(windows=len(windows),sha256=scan['source_sha256'],counts=lags)

def tip_bound(axes,tool):
    """Ball bound, ideal links, full angular change at every joint in turn."""
    L=s.TCP[tool]
    rho=[s.ARM+s.FORE+L,s.ARM+s.FORE+L,s.FORE+L,L,L,0.]
    vals=[2.*r*sin(.5*radians(a['conditional_radius_deg']))for a,r in zip(axes,rho)]
    return dict(contributions_mm=vals,conservative_sum_mm=sum(vals),
                note='只计本次零位区间到中心 TCP 的理想刚体传播。未计 TCP 偏置、端部姿态、受力、回差、跟随与装配变化。')
def result(c,xyzs,encoder,encoder_err,bound):
    model=[];radii=[];poses={}
    need(set(xyzs)==set(ROLES),'缺少实测姿态')
    for name in ROLES:
        try:q,dq,rec=measured(c,xyzs[name],bound)
        except ValueError as e:raise ValueError(f'{name}  '+str(e))from e
        model.append(q);radii.append(dq)
        rec.update(motor_deg=encoder[ROLES.index(name)].tolist(),motor_radius_deg=encoder_err[ROLES.index(name)].tolist())
        poses[name]=rec
    axes=identify(model,radii,encoder,encoder_err)
    # Predict outside the fit using motor readings alone. Compare all points.
    z=np.array([degrees(r['zero_rad'])for r in axes]);sign=np.array([r['sign']for r in axes])
    for i,name in enumerate(ROLES):
        pred=sign*(encoder[i]-z)
        obs=vectors(k.frames(pred)[-1]@mount,c)
        poses[name]['forward_max_mm']=float(np.max(np.linalg.norm(xyzs[name]-obs,axis=1)))
        poses[name]['angle_difference_deg']=(pred-model[i]).tolist()
        poses[name]['role']='fit'if name in FIT else'repeat'if name==REPEAT else'check'
    return dict(axes=axes,poses=poses,ideal_tcp_offset={t:tip_bound(axes,t)for t in ('T1','T2')},
        max_forward_check_mm=max(poses[p]['forward_max_mm']for p in CHECK),
        note='四组建立，E、F 独立对照，R 返回 A。没有将对照数据用于调零。')
META=(
    ('unit','本机编号与本次装夹号'),('when','日期、操作者'),('instrument','量具与校准依据'),
    ('frame','独立基准及配准记录号'),('plate','A61、D61 与轴线转移记录号'),
    ('u_plate_mm','标定测点三维误差上界 mm'),('u_measured_mm','整机测点三维误差上界 mm'),
    ('u_setup_mm','坐标转移及装夹等效位置误差上界 mm'),
    ('direction','D2 朝 A61 背面双 M3，确认填 YES'),('fixed','各次独立支承并保持静止，确认填 YES'),
    ('protocol','六轴角度量程均为 ±12.57 rad 且已核对多圈，确认填 YES'))
def template(manual=False,touch=False):
    out={
        'Unit.csv':[['字段','含义','记录']]+[[a,b,'']for a,b in META],
        'Axes.csv':[['轴','型号','序列号','驱动版本','附加角度误差上界_deg']]+[[f'J{j+1}',s.MODELS[j],'','','']for j in ALL],
        'Survey.csv':[['工序','点号','X_mm','Y_mm','Z_mm']]+[[p,lab,'','','']for p in ('REF',*ROLES)for lab in LABELS]}
    if touch:
        from .datum_points import table
        del out['Survey.csv']
        out['Touch.csv']=table()
    if manual:
        out['Encoder.csv']=[['工序','轴','机械角最小_rad','机械角最大_rad','独立读数记录号']]+[
                [a,f'J{j+1}','','','']for a in ROLES for j in ALL]
    return out
def sheet(p,rows):
    with p.open('x',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows(rows)
def blank(dest,manual,touch=False):
    dest.mkdir(parents=True,exist_ok=False)
    for name,rows in template(manual,touch).items():sheet(dest/name,rows)
def numeric(v,k):
    import re
    need(re.fullmatch(r'-?(?:[0-9]{1,5}(?:\.[0-9]{1,12})?|\.[0-9]{1,12})',v) is not None,k+' 需十进制实数')
    return float(v)
def load(folder,manual=False,demo=False,touch=False):
    folder=Path(folder);ref=template(manual,touch);hashes={};batch={}
    def data(fn):
        with (folder/fn).open('rb')as f:b=f.read(180001)
        need(0<len(b)<=180000,fn+' 文件尺寸异常')
        hashes[fn]=hashlib.sha256(b).hexdigest()
        return b
    for name,fields in ref.items():
        try:rows=list(csv.reader(data(name).decode('utf-8-sig').splitlines(),strict=True))
        except (csv.Error,UnicodeDecodeError)as e:raise ValueError(name+' 需 UTF-8 CSV')from e
        need(len(rows)==len(fields)and rows[0]==fields[0],name+' 行数或表头不符')
        for j,(r,t)in enumerate(zip(rows[1:],fields[1:]),2):
            pos=name+' 第 '+str(j)+' 行'
            need(len(r)==len(t)and r[:2]==t[:2],pos+' 行序或固定列不符')
            need(all(x.strip()and len(x)<=160 for x in r[2:]),pos+' 有空白项或超长项')
            r[2:]=[x.strip()for x in r[2:]]
        batch[name]=rows[1:]
    meta={r[0]:r[-1]for r in batch['Unit.csv']}
    markers=('SYNTHETIC','SIMULATED-REF','VIRTUAL-WCS','NO PHYSICAL MEASUREMENT')
    need(demo or not any(tag in item.upper()for name in ('Unit.csv','Axes.csv')for row in batch[name]for item in row[2:]for tag in markers),'演示目录仅用于 --example')
    need(all(meta[k]=='YES'for k in ['direction','fixed','protocol']),'核实朝向、支承、量程和多圈状态')
    bounds=[numeric(meta[k],k)for k in ('u_plate_mm','u_measured_mm','u_setup_mm')]
    need(min(bounds)>0,'测量与基准上界必须为正')
    axes=batch['Axes.csv']
    serial=[r[2].casefold()for r in axes]
    need(len(set(serial))==6,'轴序列号重复')
    extra=[numeric(r[-1],r[0])for r in axes]
    need(all(0<u<.055 for u in extra),'附加角误差上界须为正且满足检查分辨力')
    need(sum(bounds)<=.08,'三项位置上界合计超过 0.08 mm')
    fit={}
    if touch:
        from .datum_points import survey as solve_touches
        survey,fit=solve_touches(batch['Touch.csv'])
    else:
        survey={a:np.asarray([[numeric(v,a+' '+r[1])for v in r[2:]]for r in batch['Survey.csv']if r[0]==a])
                for a in ('REF',*ROLES)}
    for a,b in combinations(ROLES,2):need(not np.array_equal(survey[a],survey[b]),a+' 和 '+b+' 坐标完全重复，请独立实测')
    if not demo:
        # Catch a copied synthetic table even after the operator has renamed the lot.
        for name in (['Touch.csv']if touch else ['Survey.csv'])+(['Encoder.csv']if manual else []):
            sample=OUT/'Example'/name
            if not sample.is_file():continue
            with sample.open(encoding='utf-8-sig',newline='')as f: ex=list(csv.reader(f))[1:]
            stop=-1 if name=='Encoder.csv'else None
            need(any(a[2:stop]!=b[2:stop]for a,b in zip(batch[name],ex)),name+' 坐标或读数与演示数据完全相同')
    readings=[];du=[];logs={}
    for name in ROLES:
        if manual:
            block=[r for r in batch['Encoder.csv']if r[0]==name]
            raw=np.array([[numeric(v,name+' '+r[1])for v in r[2:4]]for r in block])
            need(np.max(np.abs(raw))<12. and np.all(raw[:,0]<=raw[:,1])and np.degrees(raw[:,1]-raw[:,0]).max()<.023,
                 name+' 角度上下界、波动或量程异常')
            values=np.degrees(raw.mean(axis=1));radii=np.degrees(np.ptp(raw,axis=1))*.5+extra+QUANT
            report=dict(records=[r[-1]for r in block])
        else:
            values,radii,report=reduce_trace(data(name+'.bin'),extra,name)
        readings.append(values);du.append(radii);logs[name]=report
    if not manual:
        digests={v['sha256']for v in logs.values()}
        need(len(digests)==len(ROLES),'重复使用了 Trace 文件')
        if not demo:
            samples={hashlib.sha256(f.read_bytes()).hexdigest()for f in (OUT/'Example').glob('*.bin')}
            need(not digests&samples,'含仓库演示字节，不可作本机标定')
    else:
        for j in ALL:need(len({logs[a]['records'][j]for a in ROLES})==7,f'J{j+1} 重复引用同一测量记录')
    centers={key:xyz.tolist()for key,xyz in survey.items()}
    v=result(survey.pop('REF'),survey,np.array(readings),np.array(du),sum(bounds))
    for a,line in zip(v['axes'],axes):a.update(serial=line[2],drive_version=line[3])
    return dict(status='synthetic'if demo else'candidate',scope=SCOPE,enable_motion=False,enable_power=False,
        input='independent'if manual else'Trace v2',metadata=meta,source_sha256=hashes,
        combined_position_bound_mm=sum(bounds),quantization_half_step_deg=QUANT,acquisitions=logs,centers_mm=centers,probe_fits=fit,**v)
def save(folder,d):
    folder.mkdir(parents=True,exist_ok=False)
    with (folder/'Result.json').open('x',encoding='utf-8',newline='\n')as f:
        json.dump(d,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
    if 'axes'not in d:return
    if d['probe_fits']:
        sheet(folder/'Centers.csv',[template()['Survey.csv'][0]]+[
             [role,label,*[f'{n:.8f}'for n in point]]for role,b in d['centers_mm'].items()for label,point in zip(LABELS,b)])
    sheet(folder/'Estimates.csv',[['axis','model','sign','zero_rad','lo_rad','hi_rad','conditional_radius_deg','span_deg','verify_deg','repeat_deg','status']]+[
        [a['axis'],a['model'],a['sign'],a['zero_rad'],*a['conditional_interval_rad'],a['conditional_radius_deg'],
         a['span_deg'],a['verify_max_deg'],a['repeat_difference_deg'],d['status']]for a in d['axes']])
    sheet(folder/'Residuals.csv',[['pose','role','axis','geometric_deg','encoder_deg','error_deg','geometric_bound_deg','encoder_bound_deg','max_center_delta_mm']]+[
        [name,p['role'],i+1,p['q_deg'][i],p['motor_deg'][i],p['angle_difference_deg'][i],p['radius_deg'][i],p['motor_radius_deg'][i],p['forward_max_mm']]
        for name,p in d['poses'].items()for i in ALL])
def command(sub):
    p=sub.add_parser('datum',help='D61 末轴测量板，离线求六轴方向和零位候选。无设备访问')
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--blank',type=Path,help='新建量测目录')
    g.add_argument('--example',action='store_true',help='用独立生成的示例坐标与模拟 ARM 记录')
    g.add_argument('--batch',type=Path,help='读填写好的坐标与每个姿态的 J7.bin（改名为 A.bin 等）')
    p.add_argument('--touch',action='store_true',help='直接从 32 组补偿后的环面和双截面测点拟合')
    p.add_argument('--manual',action='store_true',help='编码器改用独立原始弧度读数表')
    p.add_argument('--out',type=Path,help='写入新的本地结果目录')
def run(a):
    if a.blank:
        need(not a.out,'--blank 不需要 --out')
        blank(a.blank,a.manual,a.touch)
        return dict(status='blank',folder=str(a.blank),scope=SCOPE,enable_motion=False)
    try:
        d=load(OUT/'Example'if a.example else a.batch,a.manual,a.example,a.touch)
    except (ValueError,OSError)as exc:
        d=dict(status='hold',reason=str(exc),scope=SCOPE,enable_motion=False,enable_power=False)
    if a.out:save(a.out,d)
    ret={k:v for k,v in d.items()if k in ('status','scope','reason','enable_motion','enable_power','input','max_forward_check_mm')}
    if 'axes'in d:
        ret['axes']=[{k:round(v,8)if isinstance(v,float)else v for k,v in r.items()if k in
            ('axis','sign','zero_rad','conditional_radius_deg','verify_max_deg','repeat_difference_deg')}for r in d['axes']]
        ret['ideal_tcp_offset_mm']={t:round(d['ideal_tcp_offset'][t]['conservative_sum_mm'],5)for t in ('T1','T2')}
    return ret
