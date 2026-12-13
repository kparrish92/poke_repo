#!/usr/bin/env python3
"""Build a public fingerprint from the price history ZIP for GitHub Pages."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
from datetime import datetime
from zipfile import ZipFile
from update_history import snapshot_name


def build_version(history: Path, output: Path) -> dict:
    if not history.is_file():
        raise FileNotFoundError(f'Missing price history archive: {history}')
    dates = []
    with ZipFile(history) as archive:
        for n in archive.namelist():
            if not n.lower().endswith('.csv'):
                continue
            try:
                dates.append(datetime.strptime(snapshot_name(Path(n).name), '%m_%d_%Y.csv').date())
            except (ValueError, OSError):
                continue
    digest = hashlib.sha256()
    with history.open('rb') as source:
        for chunk in iter(lambda: source.read(2 * 1024 * 1024), b''):
            digest.update(chunk)
    data = {
        'latest_snapshot': max(dates).isoformat() if dates else None,
        'earliest_snapshot': min(dates).isoformat() if dates else None,
        'snapshot_count': len(set(dates)),
        'history_sha256': digest.hexdigest(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    print(f"Database: {data['snapshot_count']} dates; latest {data['latest_snapshot']}; fingerprint {digest.hexdigest()[:10]}")
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--history', type=Path, default=Path('data/history.zip'))
    ap.add_argument('--output', type=Path, default=Path('data/version.json'))
    args = ap.parse_args()
    build_version(args.history, args.output)

if __name__ == '__main__':
    main()
