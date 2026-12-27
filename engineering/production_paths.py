"""Scan three controller programs at scale 2, including a corrected case.

Electrical settling after an endpoint adds time, no new poses. The 95 nominal
exposure samples stand for the pre-start dwell. The firmware does not roll J4.
"""
from .sweep import sweep
from .dress_test import check,geometry
from .station import build_station
from a350.recipe import Recipe
from a350.spec import ROOT
import json,time
TESTS=[Recipe(1),Recipe(2),Recipe(3),Recipe(3,(80,-45,715,310,390,-288,-237,199,240,320))]
def run():
    a=build_station();parts=geometry()
    data=[]
    for case in TESTS:
        t=time.time()
        j=case.job(controller_scale=2)
        d=sweep(a,j)
        assert not d["other_contacts"]
        d.update(recipe=case.index,corrections=case.values,max_rate_deg_s=j.vmax.round(4).tolist(),
                 max_accel_deg_s2=j.amax.round(4).tolist(),dress=check(1,parts=parts,job=j))
        assert not d["dress"]
        data.append(d)
        print("done",case,len(j.frames),round(time.time()-t,1),flush=True)
    (ROOT/"verification"/"ProductionPaths.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
if __name__=="__main__":run()
