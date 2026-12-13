#!/usr/bin/env python3
"""One-click local TCGPlayer price updater for the Pokemon buylist.

Drop date-named raw CSV/ZIP files in incoming/, run this script. It cleans files
into data/history.zip, archives source files locally, locally. You commit and push yourself with GitHub Desktop.
"""
from __future__ import annotations
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from update_history import replace_history, snapshot_name
from find_deals import run_scans
from build_version import build_version


def main():
    incoming = ROOT / 'incoming'
    incoming.mkdir(exist_ok=True)
    files = sorted(p for p in incoming.iterdir() if p.is_file() and p.suffix.lower() in {'.csv', '.zip'})
    if not files:
        print('No new raw CSV or ZIP files in incoming/.')
        print('Put a file such as 12_13_2026.csv in that folder and run this updater again.')
        return 0

    # Validate all dates before making any updates.
    for file in files:
        snapshot_name(file.name)
    history = ROOT / 'data' / 'history.zip'
    print(f'Processing {len(files)} raw file(s)...')
    run_scans(history, files, ROOT / 'deal_reports', ROOT / 'data' / 'deals_latest.csv')
    replace_history(history, files)

    # Archive locally, not in git. File names are preserved; replacing the same
    # day's raw source is allowed and the cleaned history date is overwritten.
    archive = ROOT / 'processed_raw'
    archive.mkdir(exist_ok=True)
    for file in files:
        dest = archive / file.name
        if dest.exists():
            dest.unlink()
        shutil.move(str(file), str(dest))
    print(f'Updated {history.relative_to(ROOT)}; originals archived in processed_raw/.')

    build_version(history, ROOT / 'data' / 'version.json')
    print('\nLOCAL UPDATE COMPLETE.')
    print('Next: in GitHub Desktop, commit and push these files:')
    print('  data/history.zip')
    print('  data/deals_latest.csv')
    print('  data/version.json')
    print('After the GitHub Pages deployment succeeds, reload the site.')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as e:
        print(f'ERROR: {e}', file=sys.stderr)
        raise SystemExit(1)
