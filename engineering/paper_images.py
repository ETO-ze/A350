"""Keep all pixels, text, pages, outlines and internal link destinations on export."""
from pathlib import Path
import tempfile
import fitz

def pack(path):
    path=Path(path)
    before=path.stat().st_size
    with tempfile.TemporaryDirectory(dir=path.parent,prefix='pack-')as f:
        out=Path(f)/path.name
        with fitz.open(path) as src:
            src.rewrite_images(dpi_threshold=5000,dpi_target=4600,quality=96)
            src.save(out,garbage=4,deflate=True,no_new_id=True)
        with fitz.open(path)as src,fitz.open(out)as dst:
            assert len(src)==len(dst)==len(dst.get_toc()) and src.get_toc()==dst.get_toc()
            for a,b in zip(src,dst):
                assert a.rect==b.rect and a.get_text()==b.get_text()
                assert sorted(t[2:4]for t in a.get_images())==sorted(t[2:4]for t in b.get_images())
                assert [r.get('page')for r in a.get_links()]==[r.get('page')for r in b.get_links()]
        if out.stat().st_size<before:out.replace(path)
    print(path.name,before,'=>',path.stat().st_size,flush=True)
