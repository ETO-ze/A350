from board import PRJ
from native import *
cur=Path(__file__).resolve().parent
t=sys.argv[1];mode=sys.argv[2]
assert mode in ('read','preview','final','export')
tag=sys.argv[3]if len(sys.argv)>3 else mode
proj=base/'tests'/t/PRJ
if not tag.isalnum() or not t.isalnum():raise ValueError('alphanumeric build id required')
try:
 r=run(proj,cur/'verify.js',mode,tag)
except Exception as e:
 print(type(e).__name__,str(e)[:620]);raise SystemExit(1)
for k in ('erc','drc','rats','fillcount','finalDrc','finalRats','moved','netdiff','saved','poured','camFail'):
 if k in r:print(k,str(r[k])[:250])
for k in ['sch','nets','after','svg','ipc','cam','pnp']:
 if k in r:print(k,len(r[k]))
