"""Independent camera tests, including plausible but incorrectly ordered evidence."""
from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from unittest.mock import patch
import json
import numpy as np
import cv2 as cv
from a350 import beamphoto as b
from a350.vision import write
from .beam_test import output,fill

def pick(k):return b.gray_image(b.DEMO/(k+'.png'))
def raw(*a):return [pick(n)for n in a]
def bad_patch(data,x,y,z,dx,dy,level,height):
    # A controlled test failure in memory at a known world location.
    # The original capture files are never modified.
    q=data.copy()
    s=55.*q.shape[1]/36./(height-z)
    cols,rows=np.meshgrid(np.arange(q.shape[1]),np.arange(q.shape[0]))
    q[(abs(cols+.5-q.shape[1]/2.-s*x)<dx*s/2.)&
      (abs(rows+.5-q.shape[0]/2.+s*y)<dy*s/2.)]=level
    return q
def fixture(setup,pose):
    # Independent pinhole projections of GB2, GB1 and B99 ID patterns.
    shape,K,D=b.synthetic()
    canvas=np.full(shape[::-1],150,np.uint8)
    def tag(key,pt,span,z,rot,frame):
        pattern=cv.aruco.generateImageMarker(b.m.dictionary()if frame else b.ARUCO,key,140 if frame else 120)
        for width,grid in ((span+3.6,np.full((64,64),239,np.uint8)),(span,pattern)):
            u=b.m.corners(pt,width)@b.rotate(-rot).T
            xy=(u*[1.,-1.]*K[0,0]/(540.-z))+K[:2,2]-.5
            a=grid.shape[0]
            H=cv.getPerspectiveTransform(np.float32([[-.5,-.5],[a-.5,-.5],[a-.5,a-.5],[-.5,a-.5]]),xy.astype('f'))
            cv.warpPerspective(grid,H,shape,dst=canvas,borderMode=cv.BORDER_TRANSPARENT)
    for group in ('GB1','GB2'):
        for key,pt in b.m.ANCHORS[group].items():
            tag(key,pt,b.m.INK,b.m.Z[group],0. if group=='GB1'else b.VIEWS[pose],True)
    for n in b.LAYOUTS[setup].pair:
        _,size,x,y,z=b.LAYOUTS[setup].pieces[n]
        tag(n,(x,y),size,z+1.5,b.VIEWS[pose],False)
    return cv.GaussianBlur(canvas,(5,5),.6)
class Optical(TestCase):
    @classmethod
    def setUpClass(cls):
        cv.setNumThreads(2)
        cls.cal=b.synthetic()
        cls.empty,cls.full,cls.two,cls.four=raw('zero','six','two','four')
        cls.angles=raw('XP','XM','YP','YM')
    def test_export(self):
        d=b.sample()
        self.assertFalse(d['enable_motion'])
        self.assertEqual([v['count']for v in d['open'].values()],[0,2,4,6])
        for k,v in d['angles'].items():
            self.assertEqual(v['toward_pan'],k)
            self.assertLess(v['pan_error_mm'],.3)
            self.assertLess(v['carrier_error_mm'],.3)
            self.assertGreater(min(v['lid_contrast']),140.)
        self.assertEqual(d['oblique']['toward_pan'],'Y+')
        self.assertTrue(np.max(abs(np.array(d['oblique']['camera_mm'])-[-22.,-36.,525.]))<.4)
        self.assertLess(max(abs(np.array(d['open']['six-tilt']['camera_mm'])-[-17,22,375])),.4)
        write(b.w.OUT/'Examples'/'Results.json',d)
    def test_board(self):
        for setup in ('B99-S2','B99-FIO'):
            for direction in b.VIEWS:
                image=fixture(setup,direction)
                self.assertEqual(b.angle(image,self.cal,setup)['toward_pan'],direction)
                self.assertRaises(ValueError,b.angle,image,self.cal,'C6')
    def test_wrong(self):
        for i,j in ((0,1),(0,2),(0,3),(1,2),(1,3),(2,3)):
            wrong=self.angles.copy()
            wrong[i],wrong[j]=wrong[j],wrong[i]
            self.assertRaises(ValueError,b.sequence,wrong,self.cal,'C6')
        self.assertRaises(ValueError,b.sequence,self.angles[:3],self.cal,'C6')
        self.assertRaises(ValueError,b.sequence,self.angles[:3]+self.angles[:1],self.cal,'C6')
        self.assertRaises(ValueError,b.angle,pick('P1'),self.cal,'C6')
        self.assertRaises(ValueError,b.angle,self.angles[0],self.cal,'300g')
        self.assertRaises(ValueError,b.angle,self.angles[0],self.cal,'B99-FIO')
        self.assertRaises(ValueError,b.angle,self.full,self.cal,'C6')
        self.assertRaises(ValueError,b.angle,self.angles[0][20:],self.cal,'C6')
        self.assertRaises(ValueError,b.angle,self.angles[0][:,::-1].copy(),self.cal,'C6')
    def test_obstruction(self):
        for x,y,z in [(-62.5,62.5,16.25),(123.,-43.,8.15),(-19.,0.,34.3),(29.,0.,34.3),
                      *((x,y,27.7)for x,y in b.c6marks.CENTRES)]:
            u=bad_patch(self.angles[0],x,y,z,11.,11.,148,540.)
            self.assertRaises(ValueError,b.angle,u,self.cal,'C6')
        v=b.register(self.four,self.cal,'GB2',False)
        for x,y,dx,dy in [(16.,7.2,4.,4.),(-16.,-7.2,4.,4.),(0.,-7.2,8.,8.),
                          (24.,7.2,10.,4.),(-26.,36.,7.,8.)]:
            u=bad_patch(self.four,x,y,25.85,dx,dy,188 if abs(x)<24 or y>30 else 62,350.)
            self.assertRaises(ValueError,b.prelid,self.empty,self.full,u,self.cal)
        self.assertRaises(ValueError,b.prelid,self.empty,self.full,self.two,self.cal,'011110')
        self.assertRaises(ValueError,b.prelid,self.empty,self.full,self.full,self.cal)
        self.assertRaises(ValueError,b.prelid,self.full,self.empty,self.two,self.cal)
        self.assertRaises(ValueError,b.prelid,self.empty,self.two,self.four,self.cal)
    def test_series(self):
        with TemporaryDirectory()as t:
            f=Path(t);a=Namespace(action='beam-photo',tray=b.DEMO/'six-tilt.png',empty=b.DEMO/'zero.png',
                full=b.DEMO/'six.png',angles=[b.DEMO/(s+'.png')for s in ('XP','XM','YP','YM')],
                save=f/'report.json',example=False,setup='C6',batch=f/'weigh.csv',camera=f/'K.json',tray_camera=None)
            b.save_new(a.camera,{'test':True})
            self.assertRaises(ValueError,b.intrinsic,{'test':True})
            output(a.batch,fill())
            with patch.object(b,'intrinsic',return_value=self.cal):
                result=b.run(a)
                self.assertFalse(result['enable_motion'])
                self.assertEqual(result['status'],'photo_consistent')
                self.assertEqual(result['weigh']['status'],'within_screen')
                self.assertEqual(result,json.loads(a.save.read_bytes()))
                self.assertRaises(FileExistsError,b.save_new,a.save,result)
                a.save=None
                a.tray=b.DEMO/'four.png'
                self.assertRaisesRegex(ValueError,'槽位',b.run,a)
                a.tray=b.DEMO/'six-tilt.png'
                table=fill()
                next(i for i in table if i[0]=='CAP')[4]='600'
                output(a.batch,table)
                self.assertEqual(b.run(a)['status'],'hold')
                a.example=True
                self.assertRaises(ValueError,b.run,a)
if __name__=='__main__':main()
