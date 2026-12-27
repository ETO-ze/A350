"""Basler capture with fixed serial and geometry. No implicit first-device fallback."""
from contextlib import contextmanager
from pathlib import Path
import os
from .vision import SIZE,gray,write,cv

DEV="BaslerCamEmu"
class Camera:
    def __init__(self,pylon,camera,emu):
        self.device=camera
        self.pylon=pylon
        self.converter=pylon.ImageFormatConverter()
        self.converter.OutputPixelFormat=pylon.PixelType_Mono8
        self.converter.OutputBitAlignment=pylon.OutputBitAlignment_MsbAligned
        self.emulated=emu
    def meta(self):
        cam=self.device
        d=cam.GetDeviceInfo()
        def node(key):
            try:return getattr(cam,key).Value
            except (AttributeError,RuntimeError,self.pylon.LogicalErrorException):return None
        return dict(model=d.GetModelName(),serial=d.GetSerialNumber(),device=d.GetDeviceClass(),
                    emulated=self.emulated,geometry={key:node(key)for key in (
                    "Width","Height","OffsetX","OffsetY","PixelFormat","ReverseX","ReverseY",
                    "BinningHorizontal","BinningVertical","DecimationHorizontal","DecimationVertical")},
                    exposure={key:node(key)for key in ("ExposureTime","ExposureTimeAbs","ExposureAuto",
                        "Gain","GainRaw","GainAuto","BlackLevel","BlackLevelRaw","Gamma","GammaEnable")})
    def file(self,filename):
        if not self.emulated:raise RuntimeError("virtual camera only")
        cam=self.device
        cam.TestImageSelector.Value="Off"
        cam.PixelFormat.Value="Mono8"
        cam.ImageFileMode.Value="Off"
        cam.ImageFilename.Value=str(Path(filename).resolve())
        cam.ImageFileMode.Value="On"
        cam.Width.Value=SIZE[0];cam.Height.Value=SIZE[1]
    def grab(self,count=5):
        if not 1<=count<=32:raise ValueError("1 to 32 fresh frames")
        cam=self.device
        if (cam.Width.Value,cam.Height.Value)!=SIZE:raise ValueError("restore calibrated camera ROI")
        if not self.emulated:
            if cam.TriggerMode.Value!="Off" or cam.ExposureAuto.Value!="Off"or cam.GainAuto.Value!="Off":
                raise ValueError("lock manual exposure and gain, disable camera hardware trigger")
        frames=[];keys=set()
        cam.StartGrabbingMax(count+1)
        try:
            while cam.IsGrabbing():
                with cam.RetrieveResult(2000,self.pylon.TimeoutHandling_ThrowException)as result:
                    if not result.GrabSucceeded():raise RuntimeError("camera transport")
                    stamp=int(result.GetBlockID())
                    if stamp in keys:raise RuntimeError("duplicate camera frame")
                    keys.add(stamp)
                    if len(keys)==1:continue
                    if result.GetPixelType()==self.pylon.PixelType_Mono8:
                        arr=result.Array.copy()
                    else:
                        converted=self.converter.Convert(result)
                        arr=converted.GetArray().copy()
                    frames.append(gray(arr))
        finally:
            if cam.IsGrabbing():cam.StopGrabbing()
        if len(frames)!=count:raise RuntimeError("incomplete burst")
        return frames

@contextmanager
def open_camera(serial=None,*,emulate=False):
    if not serial and not emulate:raise ValueError("camera serial required")
    if emulate:os.environ["PYLON_CAMEMU"]="1"
    from pypylon import pylon as py
    f=py.TlFactory.GetInstance()
    candidates=[d for d in f.EnumerateDevices()if
        (d.GetDeviceClass()==DEV if emulate else
         d.GetSerialNumber()==serial and d.GetModelName()=="acA2440-35uc" and d.GetDeviceClass()!=DEV)]
    if len(candidates)!=1:raise ValueError("expected exactly one camera of specified class and serial")
    cam=py.InstantCamera(f.CreateDevice(candidates[0]))
    cam.Open()
    try:
        yield Camera(py,cam,emulate)
    finally:
        cam.Close()

def capture(serial,folder,count):
    path=Path(folder);path.mkdir(parents=True,exist_ok=True)
    if any(path.iterdir()):raise ValueError("new capture directory required")
    with open_camera(serial)as camera:
        frames=camera.grab(count)
        write(path/"Camera.json",camera.meta())
        for i,im in enumerate(frames):
            ok,enc=cv.imencode(".png",im)
            if not ok:raise ValueError("image write")
            enc.tofile(str(path/f"frame-{i:02d}.png"))
    return {"camera":serial,"files":len(frames),"folder":str(path)}
