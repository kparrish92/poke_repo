#!/usr/bin/env python3
"""Compare a new TCGPlayer clean snapshot against recent *prior* prices.

A card-condition is a potential deal if its current listing is <= 60% of
its median over the three latest prior distinct dates within 365 days.
Also mark whether it qualifies under a 55% online threshold.
No external dependencies.
"""
from __future__ import annotations
import csv
from collections import defaultdict
from datetime import datetime, timedelta
from io import StringIO
from pathlib import Path
from statistics import median, mean, pstdev
from zipfile import ZipFile

from update_history import CONDITIONS, snapshot_name, clean_input

ID = ('set_name', 'product_name', 'number', 'rarity')
COLS = ['snapshot_date', *ID, 'condition', 'current_price', 'historical_median',
        'prior_price_1', 'prior_price_2', 'prior_price_3', 'prior_dates',
        'price_drop_pct', 'online_buy_limit_55', 'in_person_buy_limit_60',
        'qualifies_online', 'qualifies_in_person', 'historical_observations']


def date_of(filename):
    name = snapshot_name(filename)
    return datetime.strptime(name, '%m_%d_%Y.csv').date()


def rows_for_csv(text):
    return csv.DictReader(StringIO(text))


def read_previous(history, wanted=None, min_day=None, max_day=None):
    observations = defaultdict(dict)
    if not Path(history).exists():
        return observations
    with ZipFile(history) as z:
        for item in z.namelist():
            if not item.lower().endswith('.csv'):
                continue
            try:
                day = date_of(Path(item).name)
            except ValueError:
                continue
            if min_day is not None and day < min_day:
                continue
            if max_day is not None and day >= max_day:
                continue
            with z.open(item) as f:
                import io
                for row in csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig')):
                    key = tuple((row.get(k) or '').strip().casefold() for k in ID)
                    for cond in CONDITIONS:
                        if wanted is not None and (key, cond) not in wanted:
                            continue
                        try:
                            val = float(row.get(cond) or '')
                        except ValueError:
                            continue
                        if 0 < val < float('inf'):
                            observations[(key, cond)][day] = val
    return observations


def historical_baseline(values):
    """Upper-tail-only population 2 SD filtering, with at least 4 points."""
    if len(values) < 4:
        return values
    avg = mean(values)
    sd = pstdev(values)
    return [v for v in values if not sd or v <= avg + 2 * sd]


def scan_snapshot(clean_csv, day, previous, lookback_days=365):
    deals = []
    prior_start = day - timedelta(days=lookback_days)
    for row in rows_for_csv(clean_csv):
        key = tuple((row.get(k) or '').strip().casefold() for k in ID)
        for cond in CONDITIONS:
            try:
                current = float(row.get(cond) or '')
            except ValueError:
                continue
            if not (0 < current < float('inf')):
                continue
            dated = sorted(((d, p) for d, p in previous[(key, cond)].items()
                            if prior_start <= d < day), reverse=True)
            # Outlier screening on the full 12-month prior population; never on
            # today's price. Use only three *recent valid* prior observations.
            all_values = [p for _, p in dated]
            allowed = historical_baseline(all_values)
            # Remove high outliers by matching occurrence counts (prices may repeat).
            from collections import Counter
            keep = Counter(allowed)
            filtered = []
            for d, p in dated:
                if keep[p]:
                    filtered.append((d, p)); keep[p] -= 1
            latest = filtered[:3]
            if len(latest) < 3:
                continue
            reference = median([p for _, p in latest])
            online = round(reference * .55, 2)
            show = round(reference * .60, 2)
            if current > show:
                continue
            prices = [p for _, p in latest]
            deals.append({
                'snapshot_date': day.isoformat(),
                **{k: row.get(k, '') for k in ID},
                'condition': cond, 'current_price': f'{current:.2f}',
                'historical_median': f'{reference:.2f}',
                'prior_price_1': f'{prices[0]:.2f}',
                'prior_price_2': f'{prices[1]:.2f}',
                'prior_price_3': f'{prices[2]:.2f}',
                'prior_dates': ' | '.join(d.isoformat() for d, _ in latest),
                'price_drop_pct': f'{(current/reference - 1)*100:.1f}',
                'online_buy_limit_55': f'{online:.2f}',
                'in_person_buy_limit_60': f'{show:.2f}',
                'qualifies_online': 'yes' if current <= online else 'no',
                'qualifies_in_person': 'yes',
                'historical_observations': str(len(filtered)),
            })
    return sorted(deals, key=lambda r: (float(r['price_drop_pct']), -float(r['historical_median'])))


def add_snapshot_to_previous(clean_csv, day, previous):
    for row in rows_for_csv(clean_csv):
        key = tuple((row.get(k) or '').strip().casefold() for k in ID)
        for cond in CONDITIONS:
            try:
                price = float(row.get(cond) or '')
            except ValueError:
                continue
            if 0 < price < float('inf'):
                previous[(key,cond)][day] = price


def write_csv(path, deals):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(deals)


def run_scans(history, inputs, reports_dir, latest_path):
    """Process dates in order, checking only cards present in new snapshots."""
    from datetime import timedelta
    prepared = []
    wanted = set()
    for src in sorted(inputs, key=lambda p: (date_of(Path(p).name), str(p))):
        day = date_of(Path(src).name)
        clean, count = clean_input(src)
        prepared.append((src, day, clean, count))
        for row in rows_for_csv(clean):
            key = tuple((row.get(k) or '').strip().casefold() for k in ID)
            for cond in CONDITIONS:
                if row.get(cond):
                    wanted.add((key, cond))
    if not prepared:
        return []
    oldest = min(day for _,day,_,_ in prepared)
    # History later than the last imported date cannot be used as a prior price.
    newest = max(day for _,day,_,_ in prepared)
    previous = read_previous(history, wanted, oldest-timedelta(days=365), newest)
    results = []
    for src, day, clean, count in prepared:
        deals = scan_snapshot(clean, day, previous)
        report = Path(reports_dir) / f'{day.isoformat()}_deals.csv'
        write_csv(report, deals)
        print(f'{Path(src).name}: {count:,} cards, {len(deals):,} flagged card-condition prices -> {report}')
        add_snapshot_to_previous(clean, day, previous)
        results.append((day, deals))
    _, latest = max(results, key=lambda x:x[0])
    write_csv(latest_path, latest)
    return results
