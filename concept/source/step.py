"""STEP envelope export only. Requires cadquery-ocp (Open CASCADE) and NumPy."""
import sys, pathlib, json,numpy as np

from OCP.gp import gp_Pnt,gp_Ax2,gp_Dir
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeBox
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs,STEPControl_Reader
from OCP.XCAFDoc import XCAFDoc_DocumentTool,XCAFDoc_ColorType
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color,Quantity_TOC_sRGB
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from arm import OUT
def shape(record):
 n,t,col,c,d,x,z=record
 x,z,c=map(np.array,(x,z,c))
 y=np.cross(z,x)
 start=c-z*d[-1]/2
 if t=='b':start-=x*d[0]/2+y*d[1]/2
 ax=gp_Ax2(gp_Pnt(*start),gp_Dir(*z),gp_Dir(*x))
 return (BRepPrimAPI_MakeBox if t=='b' else BRepPrimAPI_MakeCylinder)(ax,*d).Shape()
def model(blocks,filename):
 docx=TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF'));d=docx.Main()
 shapes=XCAFDoc_DocumentTool.ShapeTool_s(d);colors=XCAFDoc_DocumentTool.ColorTool_s(d)
 for i,r in enumerate(blocks):
  part=shape(r)
  assert BRepCheck_Analyzer(part).IsValid(),r
  l=shapes.AddShape(part,False)
  TDataStd_Name.Set_s(l,TCollection_ExtendedString(f'{i+1:03d} '+r[0]))
  colors.SetColor(l,Quantity_Color(*(int(r[2][j:j+2],16)/255 for j in [0,2,4]),Quantity_TOC_sRGB),XCAFDoc_ColorType.XCAFDoc_ColorGen)
 path=str(OUT/filename)
 wr=STEPCAFControl_Writer();wr.SetColorMode(True);wr.SetNameMode(True)
 assert wr.Transfer(docx,STEPControl_AsIs) and wr.Write(path)==IFSelect_RetDone
 rd=STEPControl_Reader();assert rd.ReadFile(path)==IFSelect_RetDone
 rd.TransferRoots();sh=rd.OneShape();assert BRepCheck_Analyzer(sh).IsValid()
 exp=TopExp_Explorer(sh,TopAbs_SOLID);num=0
 while exp.More():num+=1;exp.Next()
 assert num==len(blocks)
 print('PASS STEP',filename,num,flush=True)
if __name__=='__main__':
 a=json.loads(pathlib.Path('scene.json').read_text(encoding='utf8'))
 model(a['fixed']+a['poses'][0]['pieces'],'A350-Station.step')

