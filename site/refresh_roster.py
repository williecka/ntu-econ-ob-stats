"""Refresh the public league's roster without keeping unrelated player details."""
import json
import re
from pathlib import Path
from urllib.request import urlopen

URL='https://xinheyakiugang1.surge.sh/Playerlist.Json'
TEAM='台大經濟OB'
SNAPSHOT=Path(__file__).parent/'reference'/'ntu-econ-roster.json'
TIERS={'一軍','二軍','退役'}

def refresh():
    with urlopen(URL,timeout=25) as response:
        items=json.load(response)['players']
    roster=[]
    for item in items:
        if item.get('team')!=TEAM:
            continue
        ident,name,number,rank=[str(item.get(k) if item.get(k) is not None else '').strip() for k in ('code','name','number','rank')]
        if not re.fullmatch(r'[\w-]+',ident,flags=re.ASCII) or not name or rank not in TIERS or (number and not re.fullmatch(r'[0-9]+',number)):
            raise ValueError('Unexpected target-team roster fields; keeping the last verified roster')
        roster.append({'id':ident,'name':name,'no':number,'rank':rank})
    if not TIERS<=set(r['rank'] for r in roster) or len({r['id'] for r in roster})!=len(roster):
        raise ValueError('Incomplete or duplicate league roster; keeping the last verified roster')
    roster.sort(key=lambda r:r['id'])
    if SNAPSHOT.exists():
        prior=json.loads(SNAPSHOT.read_text())['players']
        if len(roster)<len(prior)*0.75:
            raise ValueError('Unexpectedly short roster; keeping the last verified roster')
    new=json.dumps({'source':URL,'team':TEAM,'players':roster},ensure_ascii=False,separators=(',',':'))+'\n'
    if not SNAPSHOT.exists() or SNAPSHOT.read_text()!=new:
        pending=SNAPSHOT.with_suffix('.tmp')
        pending.write_text(new)
        pending.replace(SNAPSHOT)
        print('ROSTER_CHANGED')
    else:
        print('ROSTER_UNCHANGED')

if __name__=='__main__':
    refresh()
