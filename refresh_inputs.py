"""Fetch candidate public league tables and game boxes to a new directory.
This does not overwrite the verified export or deploy a website.
"""
import argparse, csv, io, json, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
TEAM = '台大經濟OB'
LEAGUE = 'https://xinheyakiugang1.surge.sh'
CSV_ROOT = 'https://docs.google.com/spreadsheets/d/'
ID = re.compile(r'/spreadsheets/d/([A-Za-z0-9_-]+)')

def get(url):
    with urlopen(url, timeout=20) as res:
        return res.read().decode('utf-8-sig')

def csv_rows(sheet_id, sheet, cells):
    return list(csv.reader(io.StringIO(get(CSV_ROOT + sheet_id + '/gviz/tq?' +
             urlencode({'tqx':'out:csv','sheet':sheet,'range':cells,'headers':0})))))

def write_csv(path, rows):
    with path.open('x', encoding='utf-8', newline='') as f:
        csv.writer(f).writerows(rows)

def table(sheet_id, sheet, cells, cached, keycols, recognized):
    rows = csv_rows(sheet_id, sheet, cells)
    header = next(csv.reader((BASE/cached).open(encoding='utf-8-sig')))
    if len(rows)<2 or len(rows[0])!=len(header) or any(rows[0][i]!=header[i] for i in recognized):
        raise ValueError('Unrecognized league table: '+sheet)
    team_rows = [r for r in rows[1:] if any(len(r)>i and r[i]==TEAM for i in keycols)]
    if not team_rows:
        raise ValueError('League table has no team rows: '+sheet)
    return [header, *team_rows]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='New candidate directory')
    parser.add_argument('--season',type=int,required=True,help='League season to refresh; full standings/fixtures still captured')
    args=parser.parse_args()
    if args.output.exists(): parser.error('Output already exists')
    off=table('1ceWrqSPofsM8E2CgIMUglkiXLQAWpQ-7ZPqWB_ahhbs','全例行賽','A:S','official.csv',(5,6),(2,5,6,9))
    stand=table('1drN5UaTSu0mxLKnFkaPogdZLuZMZu-a7XeP1bW6xUUg','戰績表','A:P','standings.csv',(1,),(1,12,14))
    sched=json.loads(get(LEAGUE+'/Schedule.Json'))
    matches=[r for r in sched['matches'] if TEAM in (r.get('homeTeam'),r.get('awayTeam'))]
    if not matches: raise ValueError('Schedule has no team rows')
    (args.output/'raw').mkdir(parents=True,exist_ok=False)
    write_csv(args.output/'official.csv',off)
    write_csv(args.output/'standings.csv',stand)
    (args.output/'schedule.json').write_text(json.dumps({'matches':matches},ensure_ascii=False),encoding='utf-8')
    pending={}
    for r in off[1:]:
        if len(r)<=9 or not r[0].startswith(str(args.season)): continue
        if not r[7].strip().isdigit() or not r[8].strip().isdigit(): continue
        if m:=ID.search(r[9]): pending[m[1]]=r[0]
        else: print('MISSING_SCORECARD_LINK',r[0])
    def fetch_box(item):
        sheet,game=item
        try:
            rows=csv_rows(sheet,'紀錄單送出','A1:AJ55')
            if sum(len(r)>4 and r[1]=='棒次' and r[4]=='球員' for r in rows)!=2:
                raise ValueError('Expected two team headers')
            write_csv(args.output/'raw'/f'{sheet}.csv',rows)
        except Exception as exc:
            return game,type(exc).__name__
    with ThreadPoolExecutor(max_workers=5) as pool:
        failed=list(filter(None,pool.map(fetch_box,pending.items())))
    for game,error in failed: print('SCORECARD_REVIEW',game,error)
    print('CANDIDATE_ONLY',len(off)-1,len(stand)-1,len(matches),len(pending),len(failed))

if __name__=='__main__':
    main()
