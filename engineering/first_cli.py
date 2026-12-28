"""Portable subset of the A350 CLI in the first-fit ZIP. Requires only the Python standard library."""
import argparse
import json
import sys


def main():
    if __package__ != 'a350':
        raise SystemExit('The first-fit CLI is installed as a350/__main__.py by engineering.first_release.')
    import precut
    from . import continuity
    cli = argparse.ArgumentParser(prog='python -m a350', description='A350 · 首件备料与无源线束核对')
    sub = cli.add_subparsers(dest='action', required=True)
    precut.command(sub)
    continuity.command(sub)
    a = cli.parse_args()
    if a.action=='precut':
        return precut.execute(a)
    try:
        d = continuity.run(a)
        print(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False))
        return 2 if d['status']=='hold' else 0
    except (ValueError, OSError, KeyError, ArithmeticError) as exc:
        print('loom-check | '+str(exc), file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())
