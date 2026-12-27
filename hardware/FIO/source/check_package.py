"""Verify the order files without a CAD installation."""
from cam import *
from handoff import ipc_check
from tempfile import TemporaryDirectory
import hashlib
def check():
    folder=PARENT/'Fabrication'
    zpath=folder/(PRJ+'-Gerber.zip')
    summary=read(PARENT/'Documents/Checks.json')
    assert hashlib.sha256(zpath.read_bytes()).hexdigest()==summary['fab_zip_sha256']
    assert ipc_check(folder/(PRJ+'.ipc'))==344
    with TemporaryDirectory()as tmp,zipfile.ZipFile(zpath)as z:
        root=Path(tmp)/'cam';root.mkdir()
        assert len(z.namelist())==10 and z.testzip()is None
        for n in z.namelist():
            assert n==Path(n).name
            (root/n).write_bytes(z.read(n))
        assert not (root/'Drill_PTH_Through_Via.DRL').exists()
        r=validate(root,original=False)
        for k in ['opens','shorts','islands','nets','outline_mm','layers','mask_and_paste']:
            assert r[k]==summary[k],k
    print('Order package OK')
if __name__=='__main__':check()
