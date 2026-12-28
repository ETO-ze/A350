"""Synthetic gauge regression. No measurement, bus traffic or hardware."""
import json,sys,tempfile,subprocess,copy
from pathlib import Path
from a350 import yfit as y
from a350.vision import write

def synthetic():
    a=y.form()
    a['job']='TEST-ONLY'
    a['bounds'].update(uncertainty_mm=.01,path_error_mm=.025,fixed_error_mm=.06,crimp_axial_error_mm=.10,slot_axis_error_mm=.03)
    a['carrier'].update(slot_min=5.86,slot_max=5.95,pitch_min=6.74,pin_min=2.76,pin_max=2.83,key_hole_min=3.45,
        key_offset_max=.11,pin_height_min=3.57,pin_height_max=3.65,lid_min=4.38,screw_clearance_min=.09,
        screw_overhang_min=1.45,screw_overhang_max=1.83)
    a['routes'].update(single_min=1.12,single_max=1.18,pair_max=2.54,power_max=2.27,
        sleeve_to_M1_max=104.,inside_M1_max=49.)
    for v in a['splices'].values():
        v.update(copper_sum_min_mm2=.60,copper_sum_max_mm2=.63,barrel_length_min=3.78,barrel_length_max=3.83,
            strip_min=5.25,strip_max=5.61,substrate_min=1.78,substrate_max=3.11,wrapped_min=4.96,wrapped_max=5.19,
            covered_min=13.47,covered_max=13.70,liner_each_min=.19,liner_each_max=.24,metal_tip_max=3.81)
    for k in a['extra_take_up_max_mm']:a['extra_take_up_max_mm'][k]=.41
    return a

def main():
    good=synthetic();ans=y.screen(good)
    assert not ans['findings'] and ans['status']=='within_dimensional_screen'
    checks=[]
    def failure(a,label):
        try:
            data=y.screen(a)
        except ValueError:checks.append([label,'invalid'])
        else:
            assert data['status']=='hold'and data['findings'],label
            checks.append([label,'hold'])
    def change(label,bad):
        a=copy.deepcopy(good);t=a
        *path,field=label.split('.')
        for k in path:t=t[k]
        t[field]=bad
        failure(a,label)
    for label,bad in [('job',' '),('job','DESIGN'),('job',True),('drawing_id','xyz'),('version',None),
        ('bounds.uncertainty_mm',0.),('bounds.fixed_error_mm',.90),('bounds.path_error_mm',.044835),
        ('bounds.path_error_mm',float('nan')),('bounds.uncertainty_mm',float('inf')),('bounds.uncertainty_mm',True),
        ('bounds.slot_axis_error_mm',.2),('bounds.crimp_axial_error_mm',.4),
        ('carrier.slot_max',6.81),('carrier.pitch_min',5.91),('carrier.slot_min',5.68),('carrier.pin_min',2.45),
        ('carrier.pin_max',3.21),('carrier.key_hole_min',3.09),('carrier.key_offset_max',.36),
        ('carrier.pin_height_min',2.62),('carrier.pin_height_max',4.40),('carrier.lid_min',3.),
        ('carrier.screw_clearance_min',.01),('carrier.screw_overhang_min',.95),('carrier.screw_overhang_max',2.51),
        ('routes.single_min',.96),('routes.single_max',1.2),('routes.pair_max',2.6),('routes.power_max',2.3),
        ('routes.inside_M1_max',189.),('routes.sleeve_to_M1_max',7.),('routes.inside_M1_max',0),
        ('routes.power_max',-1.0),('routes.pair_max','2'),('routes.single_min',1.23),
        ('extra_take_up_max_mm.C01-A',1.04),('extra_take_up_max_mm.C01-B',9.),('extra_take_up_max_mm.48-1',15.),
        ('extra_take_up_max_mm.C01-S1',14.)]:change(label,bad)
    for p in 'HL':
        for field,bad in [('copper_sum_min_mm2',.50),('copper_sum_max_mm2',1.51),
            ('strip_min',4.95),('strip_max',5.95),('barrel_length_min',3.39),('barrel_length_max',4.4),
            ('wrapped_min',5.23),('wrapped_max',5.3),('covered_min',12.99),('covered_max',13.9),
            ('substrate_min',1.60),('substrate_max',3.40),('metal_tip_max',4.12),('liner_each_max',.33),
            ('liner_each_min',-.03)]:change('splices.'+p+'.'+field,bad)
    a=copy.deepcopy(good);del a['routes']['single_min'];failure(a,'missing field')
    a=copy.deepcopy(good);a['splices']['M']={};failure(a,'unknown pole')
    a=copy.deepcopy(good);a['splices']['H']=[];failure(a,'object type')
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp)/'first.json'
        def cli(cmd,rc):
            u=subprocess.run([sys.executable,'-B','-X','utf8','-m','a350','fit-tap',*cmd],
                     capture_output=True,encoding='utf-8')
            assert u.returncode==rc,(u.stdout,u.stderr,cmd)
            if not rc:return json.loads(u.stdout)
        assert cli(['--design'],0)['status']=='nominal_only'
        assert cli(['--blank',p],0)['status']=='blank' and y.load(p)==y.form()
        original=p.read_bytes()
        cmd=['--batch',p]
        cli(cmd,2);cli(['--blank',p],2)
        assert p.read_bytes()==original
        cli(['--design',*cmd],2)
        for payload in ('null','{"job":1,"job":2}',json.dumps(good).replace('"TEST-ONLY"','"TEST-ONLY","job":"twice"')):
            p.write_text(payload,encoding='utf-8')
            cli(cmd,2)
        p.write_text(json.dumps(good),encoding='utf-8-sig')
        assert cli(cmd,0)==ans
        good['bounds']['path_error_mm']=.51
        p.write_text(json.dumps(good),encoding='utf-8')
        cli(cmd,2)
    out=dict(revision=ans['drawing_id'],synthetic=True,mutations=len(checks),
        held=sum(x[1]=='hold'for x in checks),invalid=sum(x[1]=='invalid'for x in checks),cli_cases=10,
        scope='Fabricated values for software tests only. No coupon has been measured.')
    write(y.P/'Regression.json',out)
    print(out)
if __name__=='__main__':main()
