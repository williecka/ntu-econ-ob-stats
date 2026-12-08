from roster import merge_roster

def game(i,*ids):
    return {'id':i,'b':[[x,None,1] for x in ids],'p':[]}
same=lambda no:{'names':{'王小明':1},'latest_no':('2025-01-01',no)}
r=[{'id':'NTE010','name':'王小明','rank':'一軍','no':'6'}]
g=[game('2024014','OLD77'),game('2026011','NTE010')]
v=merge_roster(g,{'OLD77':same('77'),'NTE010':same('6')},r)
assert len(v)==1 and v['NTE010']['no']=='6'
assert all(x['b'][0][0]=='NTE010' for x in g)
g=[game('2026011','OLD77','NTE010')]
v=merge_roster(g,{'OLD77':same('77'),'NTE010':same('6')},r)
assert len(v)==2 and g[0]['b'][0][0]=='OLD77'
r.append({'id':'NTE011','name':'王小明','rank':'二軍','no':'77'})
g=[game('2026011','OLD77'),game('2026014','NTE010'),game('2026015','NTE011')]
v=merge_roster(g,{'OLD77':same('77'),'NTE010':same('6'),'NTE011':same('77')},r)
assert len(v)==3 and g[0]['b'][0][0]=='OLD77'
print('Identity merges use names and league codes; concurrent or ambiguous names are not merged.')
