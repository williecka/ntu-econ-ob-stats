"""Safely merge verified candidate league tables and scorecards into the repo snapshot.
Never deletes historical raw scorecards or overwrites on incomplete/shrinking inputs.
"""
import argparse
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def read_csv_rows(path: Path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.reader(f))


def write_csv_rows(path: Path, rows):
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w', encoding='utf-8', newline='') as f:
        csv.writer(f).writerows(rows)
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path, help='Candidate directory from refresh_inputs.py')
    args = parser.parse_args()
    cand = args.candidate
    if not cand.is_dir():
        raise SystemExit(f'Candidate directory not found: {cand}')

    changed = []

    # 1. Validate official.csv
    old_off = read_csv_rows(BASE / 'official.csv')
    new_off = read_csv_rows(cand / 'official.csv')
    if len(new_off) < len(old_off) or new_off[0] != old_off[0]:
        raise ValueError(f'Refusing shrinking or mismatched official.csv ({len(new_off)} < {len(old_off)})')

    # 2. Validate standings.csv
    old_st = read_csv_rows(BASE / 'standings.csv')
    new_st = read_csv_rows(cand / 'standings.csv')
    if len(new_st) < len(old_st) or new_st[0] != old_st[0]:
        raise ValueError(f'Refusing shrinking or mismatched standings.csv ({len(new_st)} < {len(old_st)})')

    # 3. Validate schedule.json
    old_sched = json.loads((BASE / 'schedule.json').read_text(encoding='utf-8'))
    new_sched = json.loads((cand / 'schedule.json').read_text(encoding='utf-8'))
    if len(new_sched.get('matches', [])) < len(old_sched.get('matches', [])):
        raise ValueError('Refusing shrinking schedule.json')

    # 4. Validate every candidate raw scorecard before touching anything
    cand_raws = sorted((cand / 'raw').glob('*.csv'))
    raw_updates = []
    for rf in cand_raws:
        new_rows = read_csv_rows(rf)
        header_count = sum(len(r) > 4 and r[1] == '棒次' and r[4] == '球員' for r in new_rows)
        if header_count != 2:
            raise ValueError(f'Invalid scorecard headers ({header_count}) in {rf.name}')
        dest = BASE / 'raw' / rf.name
        if not dest.exists() or read_csv_rows(dest) != new_rows:
            raw_updates.append((dest, new_rows))

    # 5. Apply only genuine content changes (ignoring line-ending differences)
    if new_off != old_off:
        write_csv_rows(BASE / 'official.csv', new_off)
        changed.append('official.csv')
    if new_st != old_st:
        write_csv_rows(BASE / 'standings.csv', new_st)
        changed.append('standings.csv')
    if new_sched != old_sched:
        tmp = (BASE / 'schedule.json').with_suffix('.json.tmp')
        tmp.write_text(json.dumps(new_sched, ensure_ascii=False), encoding='utf-8')
        tmp.replace(BASE / 'schedule.json')
        changed.append('schedule.json')
    for dest, rows in raw_updates:
        write_csv_rows(dest, rows)
        changed.append(f'raw/{dest.name}')

    if changed:
        print('INPUTS_CHANGED', len(changed), ','.join(changed))
    else:
        print('INPUTS_UNCHANGED')


if __name__ == '__main__':
    main()
