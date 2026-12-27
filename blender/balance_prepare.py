"""Packets of the seven interchangeable P1 carriers. Build the arm separately."""
from .prepare import OUT,solids
from engineering.assembly import assembly
from engineering.cal_block import VARIANTS,variant
import json,gzip

def main():
    A=assembly()
    OUT.mkdir(parents=True,exist_ok=True)
    for name in VARIANTS:
        d=solids(variant(A,name))
        for key,finish in [('P14','Steel'),('P15','Champagne'),('P16','Nickel')]:
            if key in d['parts']:d['parts'][key]['cmf']=finish
        packet=OUT/('Balance-'+name+'.json.gz')
        packet.write_bytes(gzip.compress(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
        print(name,len(d['items']),packet.stat().st_size,flush=True)
if __name__=='__main__':main()
