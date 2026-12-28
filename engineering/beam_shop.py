"""GB5 is a match-to-height part. Produce a new job in a previously unused directory."""
from decimal import Decimal as D
from pathlib import Path
import re,argparse
import numpy as np
from .beam import pedestal,export_step,bbox,valid,ROOT,props
from .projection import read_step
from .qc_request import write,sha
from a350.vision import write as dump

def issue(height,dest):
    raw=str(height)
    if not re.fullmatch(r'[0-9]{2}(\.[0-9]{1,3})?',raw)or not D('20')<=D(raw)<=D('90'):
        raise ValueError('实测受载盘高需在 20 至 90 mm 内，最多三位小数')
    h=D(raw)
    target=Path(dest)
    target.mkdir(parents=True,exist_ok=False)
    p=pedestal(float(h))
    assert valid(p.solid)
    part='GB5-H'+str(h).replace('.','p')
    step=target/(part+'.step')
    result=export_step([(part,p.solid,p.color)],step)
    v=read_step(step)
    size=bbox(v)
    assert abs(size[1,2]-float(h)-.8)<1.e-6 and abs(size[0,2])<1.e-6
    assert abs(props(v)[0]-p.data[0])<.001
    for hole in p.holes:
        assert abs(hole.p[2]-hole.depth-float(h))<1.e-7
    write(target/'GB5.csv','part x y z nx ny nz diameter depth floor'.split(),
          [[part,*q.p,*q.normal,q.diameter,q.depth,h]for q in p.holes])
    data=dict(scope='仅左支座。下表面为零，顶部两处平底窝与受载秤盘同高。核对实秤外廓、盘面位移、找平、零位漂移与径向干涉。',height_mm=float(h),
        total_mm=float(h+D('.8')),part=part,dimensions_mm=(size[1]-size[0]).round(5).tolist(),
        stock='6061-T6',mass_g=round(p.data[3]*1000,5),step=step.name,sha256=sha(step),reread=result[-1],enable_motion=False)
    dump(target/'GB5.json',data)
    return data
def main():
    q=argparse.ArgumentParser(description='GB5 配作，用实测含预载的盘面高度，输入单位 mm')
    q.add_argument('--pan-mm',required=True)
    q.add_argument('--out',type=Path,required=True)
    a=q.parse_args()
    print(issue(a.pan_mm,a.out))
if __name__=='__main__':main()
