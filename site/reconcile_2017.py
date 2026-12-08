"""Reconstruct a missing box score from the league's player-by-season totals."""
import json
from pathlib import Path
from collections import Counter, defaultdict

def recover_2017185(games, players, bat, pitch):
    source=json.loads((Path(__file__).parent/'reference/2017-ntu-econ-season.json').read_text())
    season=source['season']
    rows=source['rows']
    fixtures=[g for g in games if g['y']==season and not g.get('postseason')]
    [missing]=[g for g in fixtures if g['id']=='2017185']
    known=[g for g in fixtures if g is not missing]
    verified={r[0]:r for r in rows}
    assert len(verified)==len(rows)
    # That game reached the home half of inning 7, so the opponent completed
    # all 21 outs. The other three pitchers account for 17. The original
    # box prints FET030 as 1.300 (rounded 1.333), and he has no other 2017 appearance.
    [other]=[g for g in known if g['id']=='2017072']
    [bad]=[p for p in other['p'] if p[0]=='FET030']
    if bad[1] is None:
        assert all(p[1] is not None for p in other['p'] if p is not bad)
        remaining=21-sum(p[1] for p in other['p'] if p is not bad)
        assert remaining==4 and round(float(verified['FET030'][18])*3)==remaining
        assert sum(p[0]=='FET030' for g in known for p in g['p'])==1
        bad[1]=remaining
        other['flags']=[f for f in other['flags'] if f!='原戰報投球局數異常或無法判讀']
        other['flags']+=['郭俊佑局數依聯盟總表與七局紀錄校正為 1.1 局','投手失分合計與對戰表比分不一致']
    if missing['b'] and missing['p']:
        return  # The corrected official box supersedes the reconstruction.
    assert len(fixtures)==20 and missing['s']==[5,2] and not missing['b'] and not missing['p']
    assert all(g['b'] and g['p'] for g in known)
    resolved={}
    for kind, keys in [('b',bat+['g']),('p',pitch)]:
        original=defaultdict(Counter)
        for g in known:
            seen=set()
            for p in g[kind]:
                seen.add(p[0])
                values=p[2:] if kind=='b' else p[1:]
                assert all(isinstance(v,int) and v>=0 for v in values)
                original[p[0]].update(dict(zip(keys,values)))
            if kind=='b':
                for ident in seen:original[ident]['g']+=1
        assert set(original)<=set(verified)
        differences=[]
        for ident,r in verified.items():
            raw=r[2:17] if kind=='b' else r[18:31]
            assert len(raw)==len(keys)
            nums=[float(v or 0) for v in raw]
            if kind=='p':nums[0]*=3
            assert all(abs(v-round(v))<(0.11 if kind=='p' and i==0 else 1e-6) for i,v in enumerate(nums))
            diff={k:round(v)-original[ident][k] for k,v in zip(keys,nums)}
            if not any(diff.values()):continue
            assert diff['g']==1 and min(diff.values())>=0
            if kind=='b':
                assert diff['pa']==diff['ab']+diff['free']+diff['sh']
                assert diff['h']==sum(diff[k] for k in ('h1','h2','h3','hr'))<=diff['ab']
                added=[ident,None,*[diff[k] for k in bat]]
            else:
                assert diff['er']<=diff['r'] and diff['k']<=diff['outs']<=21
                added=[ident,*[diff[k] for k in pitch]]
            differences.append((added,diff))
            if ident not in players:players[ident]={'names':{r[1]:1},'nos':{}}
        resolved[kind]=differences
    b,p=resolved['b'],resolved['p']
    assert sum(diff['r'] for _,diff in b)==missing['s'][0]
    assert sum(diff['r'] for _,diff in p)==missing['s'][1]
    assert sum(diff['outs'] for _,diff in p)==21
    assert sum(diff['w'] for _,diff in p)==1
    missing['b']=[r for r,_ in b];missing['p']=[r for r,_ in p]
    missing['reconstructed']=True
    missing['status']='以聯盟年度總計回推'
    missing['flags']=['原戰報誤連其他場次','打擊棒次無法確認']
    missing.pop('url',None)
