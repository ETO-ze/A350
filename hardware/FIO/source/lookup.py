from pathlib import Path
import subprocess,json,sys
import os
exe=os.environ["LCEDA_PRO_CLI"]
def call(*args,timeout=55):
 r=subprocess.run([exe,*map(str,args)],capture_output=True,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
 val=r.stdout.decode('utf8','replace').strip()
 try:o=json.loads(val)
 except Exception as ex: raise ValueError((args,val[:400],r.stderr[:250])) from ex
 if not o.get('ok'): raise ValueError(o.get('error',o))
 return o['value']
