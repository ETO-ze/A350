"""Recheck the offline A350 evidence bundle using Python standard library.
No robot calls and no regeneration by default. --seal is for a new reviewed
calculation snapshot, never an authorization or a signature.
"""
import argparse,csv,hashlib,json,math,re,sys,zipfile
from collections import Counter
from pathlib import Path,PurePosixPath
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
V=ROOT/'verification/Final'
Q=ROOT/'mechanical/Interface/Q26'
LEDGER=V/'Files.csv'
RESULT=V/'Status.json'
PHASES={'T1':12186,'T2':8698,'pair':19850,'corrected':19850,'studio':10897,'R350':7221}

def test(flag,*note):
    if not flag:raise ValueError(' / '.join(map(str,note)))
def strict(obj):
    d={}
    for k,v in obj:
        test(k not in d,'duplicate JSON key',k)
        d[k]=v
    return d
def reject(x):raise ValueError('nonfinite '+str(x))
def finite(x):
    if isinstance(x,list):
        for y in x:finite(y)
    elif isinstance(x,dict):
        for y in x.values():finite(y)
    elif isinstance(x,float)and not math.isfinite(x):reject(x)
    return x
def parse(s):return finite(json.loads(s,parse_constant=reject,object_pairs_hook=strict))
def doc(s):return parse((V/s).read_text(encoding='utf-8-sig'))
def csvin(path):
    with path.open(encoding='utf-8-sig',newline='')as f:
        it=csv.reader(f);header=next(it)
        test(header and all(header)and len(set(header))==len(header),'CSV headings',path)
        rows=[]
        for j,r in enumerate(it,2):
            test(len(r)==len(header),'CSV shape',path,j)
            test(all(c.strip().lower()not in ('nan','inf','-inf','+inf','infinity','-infinity')for c in r),'CSV value',path,j)
            rows.append(dict(zip(header,r)))
    return rows
def get(k):return csvin(V/(k+'.csv'))
def digest(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def safe(root,s):
    q=PurePosixPath(s)
    test(s and str(q)==s and '..'not in q.parts and ':'not in s and '\\'not in s and not q.is_absolute(),'relative path',s)
    p=root/s
    test(root.resolve() in p.resolve().parents,'outside workspace',s)
    return p
def unique(rows,*keys):
    return len(rows)==len({tuple(a[k]for k in keys)for a in rows})
def check_ledger(items):
    test(items and unique(items,'path'),'duplicate path')
    for r in items:
        p=safe(ROOT,r['path'])
        test(p.is_file()and p.stat().st_size==int(r['bytes'])and digest(p)==r['sha256'],'changed file',r['path'])

def supplemental():
    reach=doc('Dynamics/Reach.json')
    test(len(get('Dynamics/Height'))==174 and len(get('Dynamics/Azimuth'))==7 and
         reach['fk_crosschecks']==54276 and 391.28<reach['kinematic_ceiling_at_R350_mm']<391.30 and
         319.19<reach['radius_at_wrist438_mm']<319.20,'outer ring')
    z=doc('Control/Cold.json')
    cold=get('Control/Cold')
    test(z['trials']==len(cold)==303 and len(get('Control/TimingBounds'))==201 and len(get('Control/ColdTrace'))>0,'startup trials')
    test(sum(r['reached_run']=='1'for r in cold if r['window']=='constant')==24 and
         sum(r['still_on']=='3,6'for r in cold if r['window']=='jitter')==3 and
         all(not r['still_on']for r in cold if r['window']=='single' or r['off_reply_when_tripped']=='0'),'timing variants')
    test(any(r['window']=='level' and r['boot_us']=='250' and r['stop_us']=='50' and r['still_on']=='3,6' and
             r['execute_ticks']=='11'and r['stop_counts']=='5,5,0,5,5,0' for r in cold),'reachable witness')
    wire=doc('Control/Wire.json');frames=get('Control/WireEvents');sweep=get('Control/Wire')
    test(len(sweep)==wire['trials']==21 and len(frames)==wire['events']==876 and
         len(get('Control/WireQueues'))==wire['batches']==200 and unique(sweep,'case'),'ARM CAN scopes')
    test(sum(int(r['target_requests'])for r in sweep)==wire['total_requests']==23676 and
         all(int(r['slot_bits'])==131+int(r['stuff_bits'])==int(r['EOF_us'])-int(r['start_us'])+3 for r in frames),'CAN frame accounting')
    by={r['case']:r for r in sweep}
    test(by['slot_50']['by_axis']=='5,5,0,5,5,0'and by['slot_151']['active_at_end']=='6' and
         {x['case']for x in sweep if x['enabled']=='0'}=={'boot_all_50','all_stops_50'} and
         all(not by[k]['active_at_end']for k in ('slow_off','silent_off','first_only','slot_152')),'ARM arbitration witnesses')
    lost=[(r['cancelled_axis'],r['start_us'])for r in frames if r['case']=='slot_50'and r['round']=='1'and r['cancelled_axis']]
    test(lost==[('3','294'),('6','299')],'ARM loss times',lost)
    switches=doc('Control/Inputs.json')['totals']
    phases=get('Control/InputsByStage')
    test(len(phases)==208 and unique(phases,'path','stage') and len(get('Control/InputBits'))==12,'input phases')
    for k,v in switches.items():test(sum(int(r[k])for r in phases)==v,'input total',k)
    test(switches['matrix']==249987072==4096*switches['ticks'] and switches['flags']==427224 and
         switches['admitted']+switches['rejected']==switches['matrix'] and
         not any(switches[k]for k in switches if k.endswith('violation')or k in ('nominal_errors','unknown','wrong_reason','fault_do')),'input invariants')
    gauge=get('Structure/DockGauge')
    test(len(gauge)==220 and len(get('Structure/DockSummary'))==22 and unique(gauge,'path','load','mesh','tool','case','residual_deg'),'gauge sweep')
    bad=[r for r in gauge if r['case']=='unreferenced'and not float(r['residual_deg'])]
    test(len(bad)==20 and all(float(r['max_isotropic_floor_mm'])>.20 and r['flags']=='POSE'for r in bad),'predicted dock misalignment')
    test(all(not r['flags'] for r in gauge if r['case']=='ideal_local_reference'and float(r['residual_deg'])<=.01),'dock sensitivity')
    capture=get('Grip/SolidCapture')
    corners=get('Grip/SolidCorners')
    test(len(capture)==144 and len(corners)==192 and len(get('Grip/SolidSummary'))==12 and
         unique(capture,'path','load','mesh','phase','condition'),'STEP capture samples')
    closed=[x for x in capture if x['phase']=='closed' and x['condition']=='unreferenced']
    test(len(closed)==12 and all(float(x['L_handle_common_mm3'])>0 and x['overlap']=='1'for x in closed)and
         not any(x['overlap']=='1' for x in capture if x['condition']=='rigid'),'T12 free pose')
    test(sum(int(r['overlap'])for r in corners if r['condition']=='unreferenced')==80 and
         all(r['overlap']=='0'for r in corners if r['condition']=='local_at_close'),'T12 closure controls')
    sc=doc('Grip/Sections.json')['sections']
    test(len(sc)==2 and sc[0]['section_gap_mm']==.65 and sc[1]['common_area_mm2']>2.7 and
         not sc[0]['traces']['overlap'] and sc[1]['traces']['overlap'],'STEP section')
    lips=doc('Grip/Lips.json')
    test(lips['cases']==len(get('Grip/Lips'))==192 and .89<lips['minimum_sticker_mm']<.90 and
         .098<lips['maximum_centre_gap_mm']<.1,'T2 projected sticker and cup')
    slide=doc('Grip/Slide.json')
    movement=get('Grip/Slide')
    test(slide['trials']==len(movement)==150 and slide['steps']==sum(int(t['steps'])for t in movement)==706800,'closure integration')
    test(slide['stem']==sum(int(r['stem_contact'])for r in movement)==84 and
         slide['local_controls']==sum(r['registration']=='True' for r in movement)==54 and
         not any(r['stem_contact']=='1'or r['other']for r in movement if r['registration']=='True'),'closure controls')
    for k,h in slide['anchors'].items():test(digest(safe(V,k))==h,'closure inputs',k)
    for row in slide['summary']:
        group=[r for r in movement if r['path']==row['path']and r['load']==row['load']]
        test(len(group)==row['trials'] and sum(r['family']=='centred' and r['stem_contact']=='1' for r in group)==1,'closure group')
        if 'sampled_slide_range_mm' in row:
            values=[float(r['close_slide_xy_mm']) for r in group if r['family']in ('centred','friction')]
            test(len(values)==5 and [min(values),max(values)]==row['sampled_slide_range_mm']
                 and row['max_delta_vs_62_5us_mm'][1]<.001,'closure sensitivity')
    direct=doc('Structure/Direct.json')
    test(direct['samples']==85923 and len(get('Structure/Direct'))==42 and len(get('Structure/AtClosure'))==36 and
         max(direct['largest_differences'].values())<1e-6,'force / virtual work')
    tr=doc('Grip/Transfer.json');motion=get('Grip/Transfer')
    test(tr['trials']==len(motion)==52 and unique(motion,'path','load','study') and
         tr['steps']==sum(int(c['steps']) for c in motion)==4571680,'continuous grip coverage')
    test(tr['stages']==len(get('Grip/Stages'))==648 and tr['samples_10ms']==len(get('Grip/TransferSeries'))==16460 and
         len(get('Grip/TransferChecks'))==8,'contact series')
    nom=[r for r in motion if r['study']=='nominal']
    test(len(nom)==6 and all(r['verify_floor']=='1'and r['inside_destination_at_end']=='1' and
         r['two_fingers_z_steps']==r['flight_steps'] for r in nom),'full cycle controls')
    opened=[r for r in motion if r['opened']=='True']
    failed=[r for r in motion if r['opened']=='False'and r['inside_destination_at_end']=='0']
    test(len(opened)==2 and all(r['flight_on_plane']==r['flight_steps']for r in opened)
         and tr['closed_with_rim']==len(failed)==4 and all(r['destination_wall_contact']=='1'and
             float(r['drop_z_mm'])>1.49 and float(r['drop_tilt_deg'])>1.59 for r in failed)
         and tr['force_checks']==50 and tr['max_momentum_error_N']<1e-6,'landing counterexamples')
    landing=get('Grip/Landing')
    test(len(landing)==doc('Grip/Landing.json')['cases']==20 and unique(landing,'path','condition','variant'),'pose replay')
    test(all(float(r['lift_20um_common_mm3'])==0 and (r['floor_and_top']=='1')==
         (r['condition']!='nominal' and (r['variant']!='ring_local'or r['path']=='R350'))for r in landing),'PB1 and WB1 distances')
    test(any(r['condition']=='corner3'and r['variant']=='ring'and .30<float(r['planar_margin_mm'])<.32
         and r['floor_and_top']=='1'for r in landing),'level screen exception')
    base=doc('Structure/Interface.json')
    test(base['samples']==85923 and base['max_difference']<1.e-7 and
         len(get('Structure/InterfaceLoads'))==35 and len(get('Structure/InterfaceSummary'))==7 and
         base['bending']['path']=='R350' and 12.25<base['bending']['bending_Nm']<12.26,'moving-body reaction')
    from .final_kit import check_package
    return dict(base_checks=base['samples'],continuous_transfers=len(motion),landing_rechecks=len(landing),kit_files=check_package(),arm_trials=wire['trials'],arm_requests=wire['total_requests'],closure_trials=slide['trials'],closure_steps=slide['steps'],solid_capture_cases=len(capture)+len(corners),direct_checks=direct['samples'],cold_trials=len(cold),single_sample_inputs=switches['matrix'],dock_groups=len(gauge),fk_checks=reach['fk_crosschecks'])

def validate_counts():
    # Integrity includes keeping the counterexamples. Removing failed trials
    # or treating the proposal as production must make the check fail.
    s=doc('Inputs/Bodies.json')
    test(s['revision']=='Q26.1' and set(s['paths'])==set(PHASES),'baseline and jobs')
    for name,n in PHASES.items():
        p=V/'Inputs'/(name+'.npz')
        test(digest(p)==s['paths'][name]['sha256']and s['paths'][name]['frames']==n,'path',name)
        with zipfile.ZipFile(p)as z:test(z.testzip()is None,'input archive',name)
    for p,h in s['inputs'].items():test(digest(safe(ROOT,p))==h,'source',p)
    test(doc('Inputs/Partitions.json')['base']==digest(V/'Inputs/Bodies.json'),'partitions')
    test(len(list((V/'MJCF').glob('*.xml')))==11,'MJCF set')
    for x in (V/'MJCF').glob('*.xml'):test(ET.parse(x).getroot().tag=='mujoco','MJCF',x)
    kin=doc('Dynamics/Summary.json')
    test(kin['path_samples']==sum(PHASES.values())==78702 and kin['transitions']==36 and
         kin['rigs']==2 and kin['load_path_pairs']==106 and all(kin['checks'].values()),'inverse coverage')
    inv=get('Dynamics/Inverse')
    test(len(inv)==1272 and unique(inv,'model','path','setup','axis')and min(float(i['margin_Nm'])for i in inv)>0,'torque')
    test(max(float(r['max_err_Nm'])for r in inv)<.001 and kin['max_trace_err_Nm']<.001,'inverse agreement')
    test({v['path']:int(v['samples'])for v in get('Dynamics/Paths')}==PHASES,'path coverage')
    test(len(get('Dynamics/Limits'))==36 and kin['min_limit_deg']>0 and max(kin['max_speed_ratio'],kin['max_acc_ratio'])<=1,'limits')
    test(any(r['model']=='Q26'and float(r['plus10_margin_Nm'])<0 for r in get('Dynamics/Sensitivity')),'mass sensitivity')
    fw=doc('Forward/Summary.json')
    test(len(get('Forward/Integrated'))==18 and fw['integration_steps']==2151520 and fw['matched_clips']==0,'integration')
    test(any(r['model']=='Drive' and r['path']=='R350' and float(r['tip_down_mm'])>13.9 for r in get('Forward/Unpowered')),'free descent')
    test(doc('Control/Summary.json')['stage_count']==208,'stages')
    ctl=get('Control/ClosedLoop')
    test(sum(int(r['position_frames'])for r in ctl if r['scenario']=='nominal'and r['result']=='HOLD')==366480,'controllers')
    test({z['scenario']for z in ctl if z['result']=='TRIPPED' and int(z['stop_frames_after_trip'])==30}==
        {'four_late','J2_restricted','loss_during_lift'},'faults')
    a=doc('Control/CAN.json')
    test(a['scenarios']==len(get('Control/CAN'))==648 and a['reference_stop']['virtual_still_on']=='3,6' and
         a['reference_stop']['transmitted_stop_requests']==20 and a['queued_with_unreached_motor']==24,'CAN counterexample')
    test(len(get('Control/BusEvents'))>0 and a['stagger_counterexample']['virtual_still_on']=='2,5','timing assumptions')
    f=get('Control/VacuumFaults')
    test(Counter(x['response']for x in f)==dict(masked=4,late_vent_only=1,first_bad_sample=20,no_pick=3),'masked vacuum')
    test(sum(z['appearance']=='accepted'for z in get('Control/Lid'))==5 and
         sum(z['fault']=='INPUT'for z in get('Control/SparePins'))==6,'sensor observability')
    g=get('Grip/Trials')
    test(len(g)==91 and sum(int(z['steps'])for z in g)==3834040,'contacts')
    test(sum(z['delivered']=='True' and z['scenario']not in ('no-close','friction')for z in g)==80 and
         sum(z['scenario']=='no-close'and z['delivered']=='False'for z in g)==2 and
         sum(z['scenario']=='friction'and z['delivered']=='False'for z in g)==5,'contact controls')
    test(len(get('Services/Pads'))==36 and doc('Services/Summary.json')['single_pad_nearest_offset_mm']>8,'pads')
    test(len(get('Services/Reservoir'))==48 and len(get('Services/Branches'))==6 and len(get('Services/Shaft'))==36,'services')
    fab=get('Fabrication/Parts');features=get('Fabrication/Bores')
    test(len(fab)==187 and all(x['valid']=='1'for x in fab)and sum(int(x['solids'])for x in fab)==186,'CAD')
    test(Counter(x['match']for x in features)==dict(CYL=1166,OPEN_PROFILE=9,DXF_XY=2),'features')
    test(all(digest(safe(ROOT,r['file']))==r['sha256']for r in fab),'part release hash')
    test(len(get('Structure/Systems'))==14 and doc('Structure/Summary.json')['max_mesh_difference_ratio']<.01,'FE mesh')
    test(len(get('Structure/StressPeak'))==12 and doc('Structure/Stress.json')['independent_peak_error_MPa']<1e-6,'FE peaks')
    for lv in ('base','fine'):
        test({x['assumption']:int(x['nonpositive_with_extra']) for x in get('Structure/DeliverySummary')if x['mesh']==lv}==
             dict(rigid=0,centered_on_tool=10,fixed_from_pick=7,empty_site_reference=0),'delivery stack',lv)
    test(len(get('Tolerance/Corners'))==144 and doc('Tolerance/Summary.json')['placements']==9,'pose sensitivity')
    y=doc('Candidate/Guard.json')
    test(not y['installed']and y['patch_sha256']==digest(V/'Candidate/W12.patch')and
         [z['checks']for z in y['tests']]==[5202,5202]and
         [z['nonpositive_extremes']for z in y['tests']]==[196,0] and y['tests'][1]['faults']==51,'candidate controls')
    packs=doc('Electrical/Copper.json')['results'];native=doc('Electrical/Native.json')['source']
    test(len(packs)==3 and sum(p['signal_and_power_nets']for p in packs)==350 and
         all(not p['disconnected_nets']and not p['shorted_groups']for p in packs),'copper')
    for pcb in packs:
        folder=ROOT/'hardware'/pcb['board'];n=native[pcb['board']]
        test(all(n[k]['gate']and n[k]['count']==0 for k in ['sch','copper'])and n['ratlines']==0,'native',folder)
        for src,h in n['files'].items():test(digest(safe(folder,src))==h,'EDA input',folder,src)
        for ext,key in [('zip','zip_sha'),('ipc','ipc_sha')]:
            file,=(folder/'Fabrication').glob('*.'+ext)
            test(digest(file)==pcb[key],'CAM inputs',folder)
    net=doc('Electrical/Network.json')
    test(net['lines']==276 and net['paths']==len(get('Electrical/Paths'))==223 and net['serial']['normal_combinations']==512,'network')
    m=get('Electrical/Clearances')
    test(len(m)==75 and sum(bool(i['reference_mm'])for i in m)==41 and all(x['below_ref_1um']!='1'for x in m),'CAM minima')
    reg=get('Regression/Runs')
    test(len(reg)==82 and sum(z['exit_code']!='0'for z in reg)==5 and
         all(z['exit_code']=='0' or z['category']=='generic-diagnostics'for z in reg),'regression results')
    test(len(get('Regression/NC'))==13 and len(get('Regression/Projections'))==26,'NC and side')
    equal=get('Regression/Matched')
    test(len(equal)==143 and all(z['workspace']==z['rerun']==digest(safe(ROOT,z['path']))for z in equal),'legacy reproducibility')
    test(len(get('Regression/Carrier'))==6 and all(float(r['repeat_max'])==0 for r in get('Regression/WireLoads')),'FE/wire repeat')
    for file in ['Candidate/Guard','Control/CAN','Control/Observation','Control/Vacuum','Electrical/Network',
                 'Fabrication/Readback','Services/Summary','Tolerance/Summary','Dynamics/Reach','Control/Cold','Control/Wire','Control/Inputs','Structure/Dock','Grip/Capture','Structure/Direct','Grip/Lips','Grip/Sections','Grip/Transfer','Grip/Landing','Structure/Interface']:
        z=doc(file+'.json')
        for p,h in z.get('sources',z.get('files',{})).items():test(digest(safe(ROOT,p))==h,'stale',file,p)
    motion=doc(Q/'Motion.json')
    test(motion['samples']==78702 and all(not x['other_contacts']for x in motion['runs']),'rigid sweep')
    test(doc(Q/'Station/WireMotion.json')['unresolved']==0 and doc(Q/'Station/WireMotion.json')['checks']==16999632,'cable sweep')
    test(doc(Q/'Station/Clearance/Summary.json')['screen_lower_mm']>3.54,'clearance')
    for k,c in [('Drive',2112),('S48',2165)]:test(doc(Q/f'Station/{k}-Fit.json')['solids']==c,'assembly',k)
    for p in V.rglob('*.json'):doc(p)
    for p in V.rglob('*.csv'):csvin(p)
    return dict(discrete_poses=sum(PHASES.values()),torque_rows=len(inv),iterations=fw['integration_steps'],
          contact_cases=len(g),can_scenarios=a['scenarios'],CAD_records=len(fab),feature_checks=len(features),
          regenerative_cases=48,legacy_commands=len(reg),fresh_outputs_equal=len(equal),**supplemental())

def hold():
    forms=get('Records/Existing')
    test(len(forms)==14 and unique(forms,'id'),'source forms')
    n=0
    for x in forms:
        p=safe(ROOT,x['file']);a=csvin(p)
        test(len(a)==int(x['rows'])and x['field']in a[0]and digest(p)==x['sha256'],'form version',p)
        n+=len(a)
        test(not any(z[x['field']].strip()for z in a),'measured fields changed, independent review required',p)
    test(n==1289,'form coverage')
    plan=get('Records/FirstArticle')
    test(len(plan)==21 and unique(plan,'编号'),'acceptance topics')
    for r in plan:
        for k in r['参考资料'].split():
            if '/'in k:test(safe(ROOT,k).is_file(),'missing handover link',k)
            else:test(k in {z['id']for z in forms},'unknown record',k)
        test(not any(r[k].strip()for k in ('机号与版本','日期','见证人','结果','原始记录路径','偏差及处置')),'keep blank master',r['编号'])
    d=doc(ROOT/'firmware/Site.blank.json')
    test(d['unit']=='MEASURE FIRST'and not any(v for k,v in d.items()if k.endswith('_tested'))
        and len(d['axes'])==6 and all(x['zero_rad']is None for x in d['axes']),'site template')
    return dict(disposition='HOLD',physical_acceptance=False,production_changes_deployed=False,firmware_flash=False,
                source_templates=len(forms),monitored_template_rows=n,topics=len(plan),
                reasons=['CAN arbitration can prevent delivery of repeated stop requests in the model.',
                 'One aggregate vacuum bit can miss independent seal loss. Part presence unproved.',
                 'Estimated compliance can exhaust planar seating margins. Per-station metrology is absent.',
                 'Unreferenced Drive plate model exceeds the project lateral allowance at both tool stations.',
                 'T12 and PB3 STEP bodies intersect at closure if the modeled free offset is imposed on the stationary carrier.',
                 'A tilted PB1 can bridge the WB1 floor and lip even with a positive nominal planar margin.',
                 'Integer rounding can exceed the W12 allowance. Guard exercised in isolation only.',
                 'Physical support, independent protection, grip, heat, power transients, supplier interfaces and endurance remain open.'])

def negative():
    def must_fail(action):
        try:action()
        except (ValueError,KeyError):return 1
        raise ValueError('invalid input escaped verification')
    n=0
    for t in ('{"x":NaN}','{"x":Infinity}','{"x":1,"x":2}','[1e500]'):
        n+=must_fail(lambda:parse(t))
    for t in ('../other','C:/outside','/outside',r'folder\other'):
        n+=must_fail(lambda:safe(ROOT,t))
    p=V/'Inputs/Bodies.json'
    row=dict(path=p.relative_to(ROOT).as_posix(),bytes=str(p.stat().st_size),sha256=digest(p))
    check_ledger([row])
    for fake in ([row,row],[dict(row,sha256='0'*64)],[dict(row,bytes=1)]):
        n+=must_fail(lambda:check_ledger(fake))
    return n

def sources():
    chosen={x for x in V.rglob('*')if x.is_file()and x!=LEDGER}
    for folder in ('engineering','a350','firmware'):
        chosen.update(q for q in (ROOT/folder).rglob('*')if q.is_file()and q.suffix in ('.py','.c','.ld','.h'))
    chosen.add(ROOT/'engineering/final_native.js')
    chosen.add(ROOT/'engineering/final_probe.c')
    for k in ['Inputs/Bodies','Candidate/Guard','Control/CAN','Control/Observation','Control/Vacuum','Electrical/Network',
              'Fabrication/Readback','Services/Summary','Tolerance/Summary','Dynamics/Reach','Control/Cold','Control/Wire','Control/Inputs','Structure/Dock','Grip/Capture','Structure/Direct','Grip/Lips','Grip/Sections','Grip/Transfer','Grip/Landing','Structure/Interface']:
        d=doc(k+'.json')
        for p in d.get('inputs',d.get('sources',d.get('files',{}))):chosen.add(safe(ROOT,p))
    for item in get('Fabrication/Parts'):chosen.add(safe(ROOT,item['file']))
    for item in get('Regression/Matched')+get('Records/Existing'):
        chosen.add(safe(ROOT,item.get('file',item.get('path'))))
    for k in ('FIO','YT1','S2'):
        folder=ROOT/'hardware'/k
        chosen.update(folder/key for key in doc('Electrical/Native.json')['source'][k]['files'])
        chosen.update(z for z in (folder/'Fabrication').iterdir()if z.suffix in ('.zip','.ipc'))
    chosen.update(safe(ROOT,p)for r in get('Records/FirstArticle')for p in r['参考资料'].split()if '/'in p)
    chosen.update((Q/'Station').glob('A350-Q26-*.step.zip'))
    chosen.update(Q/p for p in ('Gauge/Q26J.step','Gauge/Q26V.step','Gauge/Probe.csv','STEP/Q26A.step',
              'STEP/Q26B.step','STEP/Q26C.step','STEP/Q26D.step','RFQ/Stations.csv','RFQ/Stroke.csv'))
    chosen.update(ROOT/x for x in ['hardware/S2/Mechanical/Envelope.csv','hardware/S2/BringUp/board_pins.h',
        'hardware/FIO/source/rs274.py','firmware/Site.blank.json','firmware/Recipe.csv'])
    return sorted(chosen,key=lambda t:t.relative_to(ROOT).as_posix())
def record():
    with LEDGER.open('w',encoding='utf-8-sig',newline='')as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['path','bytes','sha256'])
        for p in sources():
            out.writerow([p.relative_to(ROOT).as_posix(),p.stat().st_size,digest(p)])
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--seal',action='store_true',help='Reindex reviewed results using current files. Not a release.')
    ap.add_argument('--require-release',action='store_true',help='Return exit 2 for the explicitly held validation snapshot.')
    args=ap.parse_args()
    results=dict(revision='C6 / Q26.1',offline_checks=validate_counts(),physical=hold(),negative_checks=negative())
    from .final_repeat import check_archived
    results['offline_checks']['isolated_outputs_equal']=check_archived()
    if args.seal:
        RESULT.write_text(json.dumps(results,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8',newline='\n')
        record()
    test(RESULT.is_file()and LEDGER.is_file(),'missing status files')
    test(doc(RESULT)==results,'status drift')
    entries=csvin(LEDGER)
    expected=[q.relative_to(ROOT).as_posix()for q in sources()]
    test(expected==[q['path']for q in entries],'manifest scope changed')
    check_ledger(entries)
    print('Evidence integrity OK | files',len(entries),'| negative controls',results['negative_checks'])
    print('Motion',results['offline_checks']['discrete_poses'],'| torque',results['offline_checks']['torque_rows'],
          '| grip',results['offline_checks']['contact_cases'],'| CAN',results['offline_checks']['can_scenarios'])
    print('HOLD | Physical release not established | See verification/Final/README.md')
    return 2 if args.require_release else 0
if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError,KeyError,TypeError,IndexError,StopIteration,ET.ParseError,zipfile.BadZipFile,csv.Error)as e:
        print('INVALID / HOLD |',str(e)[:400],file=sys.stderr)
        sys.exit(1)
