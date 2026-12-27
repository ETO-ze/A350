"""Build the small, client-side-only supplier exchange packet locally."""
import hashlib,zipfile,io
from .qc_request import *
from .qc_solid import reference
from .paper import audit

def content():
    src={'Exchange.md':'Exchange.md','A350-QC11.pdf':'A350-QC11.pdf',
         'Index-C.csv':'Index-C.csv','Return.csv':'Return.csv','Stations.csv':'Stations.csv'}
    for tag in GROUPS:
        f=('Umbilical-C' if tag=='Umbilical'else tag)+'.step'
        src[f]=f
    if read(RF/'Return.csv')!=[HEAD]+[f.blank() for f in fields()]:
        raise ValueError('拒绝输出已填写或不同版回件表')
    data={n:(RF/f).read_bytes()for n,f in src.items()}
    lines=[hashlib.sha256(data[n]).hexdigest()+'  '+n for n in sorted(data)]
    data['SHA256SUMS.txt']=('\n'.join(lines)+'\n').encode('utf8')
    return data

def build(data):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w')as z:
        for k,v in sorted(data.items()):
            info=zipfile.ZipInfo(k,(2026,12,27,0,0,0))
            info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return out.getvalue()

def main():
    reference()
    audit(RF/'A350-QC11.pdf')
    d=content();b=build(d)
    assert b==build(d)
    with zipfile.ZipFile(io.BytesIO(b))as z:
        assert z.testzip()is None and len(z.namelist())==16
        assert all(z.read(k)==v for k,v in d.items())
    dest=DEST/'A350-Q1C-RFQ.zip'
    dest.write_bytes(b)
    print('Verified',dest.name,len(b),sha(dest))
if __name__=='__main__':main()
