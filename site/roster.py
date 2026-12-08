"""Reconcile game identities with the verified public roster, never by jersey."""
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

def normal_name(text):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC',text)).casefold()

def merge_roster(games, historical, roster):
    official={r['id']:r for r in roster}
    name_to_official=defaultdict(set)
    for r in roster:
        name_to_official[normal_name(r['name'])].add(r['id'])
    appearances=defaultdict(set)
    for g in games:
        for row in g['b']+g['p']:
            appearances[row[0]].add(g['id'])
    groups=defaultdict(list)
    for ident,p in historical.items():
        name=max(p['names'],key=p['names'].get)
        groups[normal_name(official.get(ident,{}).get('name',name))].append(ident)
    redirects={}
    for name, ids in groups.items():
        listed=name_to_official[name]|{i for i in ids if i in official}
        # Separate possible namesakes: multiple league identities, or two IDs in the same game.
        seen=set()
        overlap=False
        for ident in ids:
            if seen & appearances[ident]:
                overlap=True
                break
            seen.update(appearances[ident])
        if len(listed)>1 or overlap:
            continue
        target=next(iter(listed)) if listed else sorted(ids,key=lambda i:(-len(appearances[i]),i))[0]
        redirects.update({i:target for i in ids if i!=target})
    result={r['id']:{'name':r['name'],'no':r['no'],'rank':r['rank'],'numberSource':'league'} for r in roster}
    fallback={}
    for ident,p in historical.items():
        target=redirects.get(ident,ident)
        if target in official:
            continue
        candidate=(p.get('latest_no',('','')),max(p['names'],key=p['names'].get),ident)
        if candidate>fallback.get(target,(('',''),'','')):
            fallback[target]=candidate
    for target,((_,number),name,_) in fallback.items():
        result[target]={'name':name,'no':number,'rank':'舊成員','numberSource':'report'}
    for g in games:
        for row in g['b']+g['p']:
            row[0]=redirects.get(row[0],row[0])
            assert row[0] in result
    return result

def load_roster(games, historical):
    p=Path(__file__).parent/'reference'/'ntu-econ-roster.json'
    return merge_roster(games,historical,json.loads(p.read_text())['players'])
