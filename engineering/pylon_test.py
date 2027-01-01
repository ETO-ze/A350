"""Load test patterns into Basler's camera emulator. No physical device open."""
from a350.camera import open_camera
from a350.vision import cv,image,read,write,inspect,np
from a350.spec import ROOT
def test(label):
    folder=ROOT/"vision"/label
    data=read(folder/"Synthetic.json")
    out=ROOT/"build"/"capture"
    out.mkdir(exist_ok=True,parents=True)
    results={"scope":"BaslerCamEmu only","cases":[]}
    tests=[("Empty","empty"),("Input","ready"),("Output","delivered")]
    if label!='example':
        tests.extend([('OpenInput','reject'),('OpenOutput','reject')])
        results['fixture']=label
    with open_camera(emulate=True)as cam:
        for name,req in tests:
            im=image(folder/(name+".png"))
            path=out/(name+".bmp")
            cv.imencode(".bmp",im)[1].tofile(str(path))
            cam.file(path)
            imgs=cam.grab(3)
            eq=all(np.array_equal(x,im)for x in imgs)
            assert eq
            try:report=inspect(data,imgs,after=3 if name.endswith("Output")else 0)
            except ValueError as e:
                station='drop' if name.endswith('Output') else 'pick'
                expected=f'{label} {station}: presence or texture mismatch ['
                assert req=='reject' and str(e).startswith(expected),e
            else:
                assert req!='reject' and report["status"]==req,(name,req,report["status"])
            results["cases"].append(dict(sample=name,frames=len(imgs),pixel_match=eq,result=req))
            print(name,req,flush=True)
        results["camera"]=cam.meta()
    return results
def run():
    cv.setNumThreads(2)
    write(ROOT/"verification"/"CameraEmu.json",test('example'))
    write(ROOT/'mechanical'/'B99'/'CameraEmu.json',[test(k)for k in ('B99-S2','B99-FIO')])
if __name__=="__main__":run()
