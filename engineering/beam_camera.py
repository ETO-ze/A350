"""Print a small checker for the independent bench and test a full intrinsic fit."""
from pathlib import Path
from tempfile import TemporaryDirectory
import cv2 as cv
import numpy as np
from .paper import Sheet,BK,WT,R,T,audit
from a350.beamphoto import calibrate,intrinsic,project,save_new
from a350.vision import write
from a350.beamcheck import OUT
PITCH=12.
COLS,ROWS=11,8
PDF=OUT/'A350-GB-Camera.pdf'
def draw():
    p=Sheet(PDF,'A350   /   GB 相机标定','GB-CAM',(210.,297.))
    p.text(14,19,'A350',20,R,'Mono')
    p.text(47,19,'GB   /   离机相机标定板',16,BK,'Bold')
    p.line(14,25,196,25,BK,.34)
    p.text(14,34,'A4    /    100%    /    11 × 8     /     P12.00    /    10 × 7',11,T,'Mono')
    p.text(14,41,'黑白方格共 11 列、8 行。内角点 10 列、7 行。',10,BK)
    for j in range(ROWS):
        for i in range(COLS):
            if (i+j)%2==0:p.rect(39.+PITCH*i,65.+PITCH*j,PITCH,PITCH,'000000')
    for j in range(11):
        x=45+PITCH*j
        p.line(x,185.,x,190.,BK,.2)
    p.line(45.,187.5,165.,187.5,BK,.22)
    p.text(105,197,'120.00 mm',10,BK,'Mono','C')
    p.text(14,215,'打印和测量',13,R,'Bold')
    p.para(14,224,'原尺寸打印在哑光白纸上，贴到平整刚性底板。复测横向 11 格与纵向 8 格，分别为 132 和 96 mm。取实测单格节距，两向偏差或翘曲明显时重做。拍摄时不裁掉周围白边。',182,10.5,5.7,end=242)
    p.text(14,251,'拍摄',13,R,'Bold')
    p.para(14,260,'固定焦距、对焦和分辨率。绕两个方向倾斜标定板，让角点覆盖画面四周，留 15 至 80 张不同原图。每套镜头单独标定。此页只供离机量座，工位标定另用大靶。',182,10.5,5.7,end=278)
    p.line(14,282,196,282,BK,.22)
    p.text(14,289,'A350    /    GB-CAM      ·      DR1',9,T,'Mono')
    p.c.save()
    assert not p.unsupported,p.unsupported
    assert audit(PDF,(210.,297.))==1
def recover():
    import fitz
    r=[];doc=fitz.open(PDF)
    for dpi in (150,300):
        pix=doc[0].get_pixmap(dpi=dpi,colorspace=fitz.csGRAY)
        image=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)
        ok,a=cv.findChessboardCornersSB(image,(10,7),flags=cv.CALIB_CB_NORMALIZE_IMAGE)
        assert ok,dpi
        pts=a.reshape(7,10,2)*25.4/dpi
        spacing=np.r_[np.linalg.norm(np.diff(pts,axis=0),axis=2).ravel(),
                      np.linalg.norm(np.diff(pts,axis=1),axis=2).ravel()]
        assert abs(spacing.mean()-12.)<.04 and np.max(abs(spacing-12.))<.23
        r.append(dict(dpi=dpi,points=len(a),mean_mm=round(float(spacing.mean()),6),
                      min_mm=round(float(min(spacing)),5),max_mm=round(float(max(spacing)),5)))
    doc.close()
    return r
def targets(tmp):
    K=np.array([[2091.,0.,779.],[0.,2084.,565.],[0.,0.,1.]])
    D=np.array([-.042,.001,.00023,-.00031,0.])
    size=(1536,1152)
    files=[]
    rng=np.random.default_rng(7123)
    for j in range(20):
        # Oblique checker on a white unbounded plane. Oversample the vector cells.
        rot=rng.uniform(-.385,.385,3)
        rot[2]*=.40
        pos=np.array([(-1 if j%2 else 1)*rng.uniform(27.,44.),
                      (-1 if (j//2)%2 else 1)*rng.uniform(19.,30.),rng.uniform(328.,381.)])
        board=np.full((size[1]*3,size[0]*3),232,np.uint8)
        contour=np.array([[-1,-1],[1,-1],[1,1],[-1,1]],float)*6.
        for v in range(ROWS):
            for u in range(COLS):
                if (u+v)%2:continue
                xyz=np.column_stack([contour+[(u-5)*12.,(v-3.5)*12.],np.zeros(4)])
                uv=project(xyz,K,D,rot,pos)
                assert uv.min()>4 and np.min(np.array(size)-uv)>4,(j,uv)
                cv.fillConvexPoly(board,np.rint((uv*3.-.5)*16).astype('i'),14,shift=4)
        image=cv.GaussianBlur(cv.resize(board,size,interpolation=cv.INTER_AREA),(5,5),.72)
        path=tmp/f'{j:02}.png'
        path.write_bytes(cv.imencode('.png',image)[1].tobytes())
        files.append(path)
    return files,K,D
def fit():
    with TemporaryDirectory()as t:
        files,k,d=targets(Path(t))
        for f in (files[:14],[files[0]]*15):
            try:calibrate(f,'SYNTHETIC',PITCH)
            except ValueError:pass
            else:raise AssertionError('repeated or insufficient checker views')
        record=calibrate(files,'SYNTHETIC',PITCH)
        shape,K,D=intrinsic(record)
        assert shape==(1536,1152)and abs((K-k)[:2,:2]).max()<5 and abs(K-k).max()<6
        return dict(views=len(files),rms=round(record['rms_px'],6),
                    largest_view_rms=round(max(q['rms_px']for q in record['frames']),6),
                    fx_rel=round(float(K[0,0]/k[0,0]-1.),7),fy_rel=round(float(K[1,1]/k[1,1]-1.),7),
                    cx_diff=round(float(K[0,2]-k[0,2]),5),cy_diff=round(float(K[1,2]-k[1,2]),5))
def main():
    cv.setNumThreads(2)
    draw();checks=recover();print(checks,flush=True)
    virtual=fit();print(virtual,flush=True)
    write(OUT/'Camera.json',dict(printed_pdf=checks,synthetic=virtual,
        scope='Synthetic projection and PDF raster checks. No camera parameters for use on hardware.'))
if __name__=='__main__':main()
