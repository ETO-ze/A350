"""Load test patterns into Basler's camera emulator. No physical device open."""
from a350.camera import open_camera
from a350.vision import cv,image,read,write,inspect,np
from a350.spec import ROOT
def run():
    folder=ROOT/"vision"/"example"
    data=read(folder/"Synthetic.json")
    out=ROOT/"build"/"capture"
    out.mkdir(exist_ok=True,parents=True)
    results={"scope":"BaslerCamEmu only","cases":[]}
    with open_camera(emulate=True)as cam:
        for name,req in [("Empty","empty"),("Input","ready"),("Output","delivered")]:
            im=image(folder/(name+".png"))
            path=out/(name+".bmp")
            cv.imencode(".bmp",im)[1].tofile(str(path))
            cam.file(path)
            imgs=cam.grab(3)
            eq=all(np.array_equal(x,im)for x in imgs)
            assert eq
            report=inspect(data,imgs,after=3 if name=="Output"else 0)
            assert report["status"]==req
            results["cases"].append(dict(sample=name,frames=len(imgs),pixel_match=eq,result=req))
            print(name,req,flush=True)
        results["camera"]=cam.meta()
    write(ROOT/"verification"/"CameraEmu.json",results)
if __name__=="__main__":run()
