"""Offline regression for calibration, holdout, teaching and fresh-frame boundaries.

All images are synthetic. Simulated CSV values are deliberately nominal, not
camera calibration or a real station record. No device or serial port is opened.
"""
import csv,tempfile
from pathlib import Path
import cv2 as cv
from a350 import spec as s
from a350.vision import read,write,image,image_id
from a350.teaching import holdout,learn,check_live,teaching,distinct,fresh_burst,audit_captures,camera_images
from a350.boardcheck import commissioned_reference
from a350.fixtures import RIGHT

class Sample:
    def __init__(self,meta,images):self.info=meta;self.images=images
    def meta(self):return self.info
    def grab(self,n):return self.images[:n]

def check(folder,profile,sample='baseline'):
    root=s.ROOT/'vision'/profile if sample=='baseline'else s.ROOT/'vision'/sample/profile
    cal=read(root/'Synthetic.json')
    assert cal['source']=='synthetic'
    meta=dict(emulated=True,serial=cal['serial'],model='synthetic fixture')
    cal['camera']=meta
    write(folder/'Camera.json',meta)
    table=folder/'holdout.csv';rpt=[]
    src=image(root/'Input.png');dst=image(root/'Output.png')
    refused={}
    def reject(key,f,expected):
        try:f()
        except ValueError as exc:
            assert expected in str(exc),(key,exc)
            refused[key]=str(exc)[:108]
        else:raise AssertionError(key)
    def save(rows):
        with table.open('w',encoding='utf-8-sig',newline='')as h:
            csv.writer(h).writerows([['image','tool','station','x_mm','y_mm','yaw_deg'],*rows])
    test_frames=[]
    for kind,pic,pt in [('pick',src,s.PICK),('drop',dst,s.DROP)]:
        for j,b in enumerate([-2,0,2]):
            path=folder/f'{kind}{j}.png'
            f=cv.convertScaleAbs(pic,beta=b)
            test_frames.append(f)
            ok,buf=cv.imencode('.png',f,[cv.IMWRITE_PNG_COMPRESSION,1]);assert ok
            buf.tofile(str(path))
            for k in ('T1','T2'):rpt.append([path.name,k,kind,*pt[k][:2],0])
    save(rpt)
    result=holdout(cal,table)
    v=result['checks']
    assert set(v['counts'].values())=={3} and len(v['holdout_frames'])==6
    # Same sample may serve both tools at one end, never the same tool twice.
    save([rpt[0],rpt[0]])
    reject('same_file',lambda:holdout(cal,table),'repeat validation')
    u=folder/'copy.bmp'
    cv.imencode('.bmp',test_frames[0])[1].tofile(str(u))
    save([rpt[0],[u.name,*rpt[0][1:]]])
    reject('recoded_copy',lambda:holdout(cal,table),'duplicate validation pixels')
    save(rpt)
    key=image_id(test_frames[0])
    c={**cal,'population':{**cal['population'],'reference_frames':[key]}}
    reject('reference_reused',lambda:holdout(c,table),'used for setup')
    reject('calibration_reused',lambda:holdout(dict(cal,setup_frames=[key]),table),'used for setup')
    bad=dict(meta,serial='wrong')
    reject('changed_camera',lambda:holdout(dict(cal,camera=bad),table),'metadata')
    reject('teach_metadata',lambda:list(camera_images([u],bad)),'settings changed')
    reject('teach_reuse',lambda:list(distinct([test_frames[0]],set(v['holdout_frames']),[],'teaching')),'repeated pixels')
    save([[*rpt[0][:2],'drop',*rpt[0][3:]]])
    reject('wrong_station',lambda:holdout(cal,table),'opposite empty pocket')
    save([[*rpt[0][:-1],.7]])
    reject('wrong_angle',lambda:holdout(cal,table),'outside limits')
    save([[*rpt[0][:3],float('nan'),217,0]])
    reject('nonfinite',lambda:holdout(cal,table),'wrong fixture')
    reject('measured_only',lambda:commissioned_reference(cal,{}),'measured calibration')
    teach=learn(result,[dst])
    reject('simulated_live',lambda:check_live(result,teach,meta),'measured camera')
    reject('different_cal',lambda:teaching(dict(result,serial='wrong'),teach),'another calibration')
    seen=set()
    assert len(fresh_burst(Sample(meta,test_frames),result,seen,5))==5
    assert len(seen)==5
    reject('camera_repeat',lambda:fresh_burst(Sample(meta,test_frames),result,seen),'repeated pixels')
    reject('camera_frozen',lambda:fresh_burst(Sample(meta,[src]*5),result,set()),'repeated pixels')
    reject('camera_partial',lambda:fresh_burst(Sample(meta,test_frames[:3]),result,set()),'incomplete')
    reject('camera_changed',lambda:fresh_burst(Sample(bad,test_frames),result,set()),'metadata')
    ids=[image_id(cv.convertScaleAbs(src,alpha=1.,beta=i)) for i in range(12,45)]
    fcal=dict(result,setup_frames=ids[:18],population={**result['population'],'reference_frames':ids[18:30]})
    record=dict(teaching_frames=ids[30:],views=3)
    assert len(audit_captures(fcal,record))==39
    reject('no_record',lambda:audit_captures(result,record),'incomplete')
    reject('cross_stage',lambda:audit_captures(fcal,dict(record,teaching_frames=ids[2:5])),'must differ')
    return dict(name=profile,sample=sample,synthetic_holdout=v['counts'],max_error_mm=v['max_mm'],
                max_error_deg=v['max_deg'],rejected=refused)
def main():
    cv.setNumThreads(2)
    with tempfile.TemporaryDirectory(prefix='A350-check-')as tmp:
        records=[check(Path(tmp),name,sample)for sample in ('baseline','E')
                 for name in (*('B99-'+k for k in RIGHT),'C6')]
    print([(r['name'],len(r['rejected']))for r in records],flush=True)
    write(s.ROOT/'verification'/'SiteImages.json',
          dict(scope='Local simulated metadata and exposure variants of renders. No live admission and no camera or actuator I/O.',tests=records))
if __name__=='__main__':main()
