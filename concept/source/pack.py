from pathlib import Path
from arm import OUT
import json,shutil
detail=Path('detail.html')
s=Path('front.html').read_text(encoding='utf8').replace('<!--DETAIL-->',detail.read_text(encoding='utf8')if detail.exists() else '')
s=s.replace('@@links@@',Path('links.txt').read_text(encoding='utf8')).replace('@@cost@@',Path('cost.txt').read_text(encoding='utf8'))
js=Path('view.min.js').read_text(encoding='utf8').replace('</script','<\\/script')
s=s.replace('/*APP*/',js)
(OUT/'A350.html').write_text(s,encoding='utf8')
shutil.copyfile('package/LICENSE',OUT/'Three-LICENSE.txt')
(OUT/'views').mkdir(exist_ok=True)
