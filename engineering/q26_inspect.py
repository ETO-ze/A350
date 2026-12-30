"""Local SHA-256 check for an extracted A350 distribution. No network I/O."""
from __future__ import annotations
import hashlib
import re
import sys
from pathlib import Path,PurePosixPath,PureWindowsPath


def item(s):
    digest,sep,name=s.partition('  ')
    p=PurePosixPath(name)
    if (not sep or not re.fullmatch('[0-9a-f]{64}',digest)or p.is_absolute() or
            PureWindowsPath(name).anchor or '\\'in name or ':'in name or not p.parts or
            p.as_posix()!=name or '..' in p.parts or any(t.endswith((' ','.'))for t in p.parts)):
        raise ValueError('invalid entry '+s[:46])
    return digest,name


def audit(root):
    root=Path(root).resolve(strict=True)
    size,n,seen,fail=0,0,set(),[]
    for row in (root/'SHA256.txt').read_text(encoding='utf-8-sig').splitlines():
        d,s=item(row)
        if s.casefold()in seen:raise ValueError('duplicate '+s)
        seen.add(s.casefold())
        f=root/s
        if not f.resolve().is_relative_to(root)or f.is_symlink()or not f.is_file():
            fail.append(s)
            continue
        h=hashlib.sha256()
        with f.open('rb')as stream:
            while buf:=stream.read(1024*1024):
                h.update(buf)
                size+=len(buf)
        n+=1
        if h.hexdigest()!=d:fail.append(s)
    if not seen:raise ValueError('empty manifest')
    return n,size,fail


def main():
    try:
        n,b,bad=audit(Path(__file__).parent)
    except (ValueError,OSError)as e:
        print(e,file=sys.stderr)
        return 2
    print(f'A350  |  {n} files  |  {b} bytes  |  {len(bad)} missing or changed')
    for k in bad:print('CHECK',k)
    print('File integrity only. No hardware approval.')
    return 1 if bad else 0


if __name__=='__main__':sys.exit(main())
