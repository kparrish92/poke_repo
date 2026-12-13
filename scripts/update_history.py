#!/usr/bin/env python3
"""Convert TCGPlayer inventory CSVs into dated, wide-condition historical snapshots.

Usage:
    python scripts/update_history.py --input incoming/2_3_26.zip --history data/history.zip
    python scripts/update_history.py --input /path/to/2_3_26.csv --history data/history.zip
    python scripts/update_history.py --incoming incoming --history data/history.zip
"""
from __future__ import annotations
import argparse
import csv
from collections import defaultdict
from datetime import datetime
from io import StringIO, TextIOWrapper
from pathlib import Path
import re
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

CONDITIONS = ['near_mint', 'lightly_played', 'moderately_played', 'heavily_played', 'damaged']
FIELDS = ['set_name', 'product_name', 'number', 'rarity', *CONDITIONS]
EXCLUDED_SETS = {'Pokemon VS', 'smI: Flareon-GX, Vaporeon-GX & Jolteon-GX Starter Sets'}
DATE_RE = re.compile(r'(?<!\d)(\d{1,2})_(\d{1,2})_(\d{2,4})(?!\d)')


def snapshot_name(path):
    m = DATE_RE.search(Path(path).stem)
    if not m:
        raise ValueError(f'{path}: use a dated filename such as 2_3_26.csv or 2_3_26.zip')
    mo, day, year = map(int, m.groups())
    year += (2000 if year < 70 else 1900) if year < 100 else 0
    datetime(year, mo, day)  # validate
    return f'{mo}_{day}_{year}.csv'


def clean_reader(reader):
    names = set(reader.fieldnames or [])
    # Support both the original R style names and current raw TCGPlayer CSV headers.
    specs = {
        'set': ['Set Name', 'Set.Name'],
        'name': ['Product Name', 'Product.Name'],
        'number': ['Number'],
        'rarity': ['Rarity'],
        'condition': ['Condition'],
        'price': ['TCG Low Price', 'TCG.Low.Price'],
    }
    keys = {}
    for k, candidates in specs.items():
        keys[k] = next((x for x in candidates if x in names), None)
        if keys[k] is None:
            raise ValueError(f'Missing required {k} column; expected one of {candidates}')

    grouped = defaultdict(lambda: {c: None for c in CONDITIONS})
    for row in reader:
        set_name = (row.get(keys['set']) or '').strip()
        product_name = (row.get(keys['name']) or '').strip()
        condition = (row.get(keys['condition']) or '').strip()
        if not set_name or not product_name or set_name in EXCLUDED_SETS or 'Unopened' in condition:
            continue
        grade = next((g for prefix, g in [('Near Mint', 'near_mint'), ('Lightly Played', 'lightly_played'), ('Moderately Played', 'moderately_played'), ('Heavily Played', 'heavily_played'), ('Damaged', 'damaged')] if prefix in condition), None)
        if not grade:
            continue
        try:
            price = float((row.get(keys['price']) or '').replace('$', '').replace(',', '').strip())
            if not (0 < price < float('inf')):
                price = None
        except ValueError:
            price = None
        variant = []
        if '1st Edition' in condition:
            variant.append('1st Edition')
        if 'Reverse Holofoil' in condition:
            variant.append('Reverse Holo')
        elif 'Holofoil' in condition:
            variant.append('Holo')
        full_name = product_name + ((' ' + ' '.join(variant)) if variant else '')
        key = (set_name, full_name, (row.get(keys['number']) or '').strip(), (row.get(keys['rarity']) or '').strip())
        old = grouped[key][grade]
        if price is not None and (old is None or price < old):
            grouped[key][grade] = price
    if not grouped:
        raise ValueError('No usable Pokémon price records found.')
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator='\n')
    writer.writeheader()
    for k, grades in sorted(grouped.items()):
        writer.writerow({**dict(zip(FIELDS[:4], k)), **{c: '' if grades[c] is None else f'{grades[c]:.4f}'.rstrip('0').rstrip('.') for c in CONDITIONS}})
    return out.getvalue(), len(grouped)


def clean_input(path):
    path = Path(path)
    if path.suffix.lower() == '.zip':
        with ZipFile(path) as archive:
            members = [x for x in archive.namelist() if x.lower().endswith('.csv') and not x.startswith('__MACOSX')]
            if len(members) != 1:
                raise ValueError(f'{path}: upload a ZIP containing exactly one raw TCGPlayer CSV')
            with archive.open(members[0]) as f:
                text = TextIOWrapper(f, encoding='utf-8-sig', newline='')
                return clean_reader(csv.DictReader(text))
    else:
        with path.open(encoding='utf-8-sig', newline='') as f:
            return clean_reader(csv.DictReader(f))


def replace_history(history, updates):
    history = Path(history)
    history.parent.mkdir(parents=True, exist_ok=True)
    # Store updates under matching names used by the existing browser date parser.
    names = {snapshot_name(p): p for p in updates}
    with tempfile.NamedTemporaryFile(dir=history.parent, prefix='history-', suffix='.zip', delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        with ZipFile(temporary, 'w', compression=ZIP_DEFLATED, compresslevel=6) as dst:
            if history.exists():
                with ZipFile(history) as src:
                    seen = set()
                    for info in src.infolist():
                        if info.is_dir() or not info.filename.lower().endswith('.csv'):
                            continue
                        basename = Path(info.filename).name
                        try:
                            normalized = snapshot_name(basename)
                        except ValueError:
                            normalized = basename
                        if normalized in names or normalized in seen:
                            continue
                        dst.writestr(f'poke_hist_clean/{basename}', src.read(info))
                        seen.add(normalized)
            for name, path in names.items():
                content, n = clean_input(path)
                dst.writestr(f'poke_hist_clean/{name}', content)
                print(f'{Path(path).name} -> {name}: {n:,} card rows')
        temporary.replace(history)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, action='append', default=[])
    parser.add_argument('--incoming', type=Path, help='process all CSV and ZIP files in a folder')
    parser.add_argument('--history', type=Path, default=Path('data/history.zip'))
    args = parser.parse_args()
    paths = list(args.input)
    if args.incoming and args.incoming.exists():
        paths.extend(p for p in args.incoming.iterdir() if p.is_file() and p.suffix.lower() in ('.csv', '.zip'))
    if not paths:
        print('No incoming price files to process.')
        return
    replace_history(args.history, paths)

if __name__ == '__main__':
    main()
