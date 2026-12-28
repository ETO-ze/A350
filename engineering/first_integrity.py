"""Compare a fresh extraction with its file inventory. Never remove user results."""
from pathlib import Path, PurePosixPath
import hashlib
import re
import sys


EXPECTED_COUNT = 0  # filled at packaging time


def main():
    root = Path(__file__).resolve().parent
    rows = (root/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines()
    seen, errors = set(), 0
    for r in rows:
        if not re.fullmatch('[a-f0-9]{64}  .+',r):
            raise ValueError('清单行格式不符')
        want, name = r.split('  ',1)
        rel = PurePosixPath(name)
        path = (root/rel).resolve()
        if (not path.is_relative_to(root) or rel.is_absolute() or '..' in rel.parts or
                '\\' in name or ':' in name or name.casefold() in seen):
            raise ValueError('清单文件名不符')
        seen.add(name.casefold())
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=want:
            print('缺少或已变动',name)
            errors+=1
    if len(rows)!=EXPECTED_COUNT:
        raise ValueError('清单行数不符')
    print('F1 | 原始文件',len(rows),'异常',errors)
    return 2 if errors else 0


if __name__=='__main__':
    sys.exit(main())
