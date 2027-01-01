"""Rebuild the Q26.1 public downloads from this checkout and nine checked workshop kits."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import zipfile

from engineering import q26_release as pack


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, default=pack.DEST / 'Public')
    args = cli.parse_args()
    pack.require(not sys.flags.optimize, 'Assertions must remain enabled')
    paths = pack.tracked()
    refs = pack.check_inputs(paths)
    ledger = 'verification/Final/Files.csv'
    evidence = {row['path'] for row in pack.read(ledger)} | {ledger}
    pack.require(evidence <= paths, 'Missing tracked evidence', evidence - paths)
    pack.call(pack.R, ['-m', 'engineering.final_verify'])
    args.out.mkdir(parents=True, exist_ok=True)
    for kind in (pack.FIELD, pack.WB):
        chosen = pack.pick(kind, paths, refs)
        if kind == pack.WB:
            chosen.update(evidence)
        print(kind, len(chosen), 'source files', flush=True)
        with tempfile.TemporaryDirectory(dir=args.out) as temp:
            tmp = Path(temp)
            archive = tmp / (kind + '.zip')
            table = pack.save(kind, chosen, refs, archive)
            report = pack.check(archive, kind, table, tmp)
            if kind == pack.WB:
                # The stock pack test deliberately corrupts a separate unpacked copy.
                with zipfile.ZipFile(archive) as z:
                    z.extractall(tmp)
                for args2, expected in [([], 0), (['--require-release'], 2)]:
                    output = pack.call(tmp / kind, ['-m', 'engineering.final_verify', *args2], (expected,))
                    pack.require('Evidence integrity OK' in output and 'HOLD' in output, output)
                report.update(verification_files=len(evidence) - 1, status='HOLD')
            target = args.out / archive.name
            archive.replace(target)
            target.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
            target.with_suffix('.sha256').write_text(report['sha256'] + '  ' + target.name + '\n', encoding='utf-8', newline='\n')
            print(kind, report, flush=True)


if __name__ == '__main__':
    main()
