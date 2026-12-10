from pathlib import Path
from collections import Counter,defaultdict
from urllib.parse import urlencode
import csv, json, re, sys
from datetime import date
from reconcile_2017 import recover_2017185
from roster import load_roster
src=Path(sys.argv[1] if len(sys.argv)>1 else '..')
team='台大經濟OB'
cols='pa ab h h1 h2 h3 hr sh so free rbi r sb cs'.split()
pcols='outs bf k free h hr r er g w l t sv'.split()
games=[]; players={}
def number(x):
 if str(x).strip()=='': return None
 try:
  a=float(x)
  if a>=0 and a.is_integer(): return int(a)
 except (ValueError,TypeError):pass
 return None
def key(row,offset,day):
 ident=row[offset].strip(); name=row[offset+4 if offset==0 else 22].strip()
 if not ident or not name or name in ('球員','投手姓名','合計','總計') or name.startswith('#') or not re.fullmatch('[A-Za-z0-9_-]+',ident):return None
 info=players.setdefault(ident,{'names':{}})
 info['names'][name]=info['names'].get(name,0)+1
 no=row[3 if offset==0 else 21].strip()
 if no and day>info.get('latest_no',('',''))[0]:info['latest_no']=(day,no)
 return ident
start=2015
# ScoreCardList filters by column A (official game-code prefix), not column B (actual date).
with (src/'official.csv').open(encoding='utf-8-sig',newline='') as f:
 rows=list(csv.reader(f))
 assert rows[0][:3]==['場編','日期','球場']
 raw_fixtures=[]
 scored_dates=[]
 scored_seasons=[2026]
 for row in rows[1:]:
  code,day,field,_,_,away,home,ar,hr,link=(row+['']*10)[:10]
  if team not in (away,home): continue
  d=date(*map(int,day.split('/'))).isoformat()
  m=re.match(r'^((?:19|20)\d{2})',code)
  season=m[1] if m else None
  if season and int(season)<start:continue
  if number(ar) is not None and number(hr) is not None and (d,away,home,ar,hr)!=('2026-04-11','永春TB',team,'17','10'):
   scored_dates.append(d)
   if season: scored_seasons.append(int(season))
  raw_fixtures.append((d,code,season,field,away,home,ar,hr,link))
 end=max(scored_seasons)
 asof=max(scored_dates) if scored_dates else '2026-12-03'
 fixtures=[r for r in raw_fixtures if not r[2] or start<=int(r[2])<=end]
 assert len({r[1] for r in fixtures if r[1]})==sum(bool(r[1]) for r in fixtures)
for i,(d,code,y,field,away,home_name,ar,hr,link) in enumerate(sorted(fixtures)):
 home=home_name==team
 scores=list(map(number,(hr,ar) if home else (ar,hr)))
 if d>asof and not all(v is not None for v in scores):continue  # Scheduled games only become public after a result.
 mm=re.search(r'/spreadsheets/d/([\w-]+)',link)
 x={'id':code or f'unassigned-{i}','d':d,'y':y,'code':code,'o':away if home else home_name,'home':home,'s':scores,'field':field,'b':[],'p':[],'status':'無戰報','flags':[]}
 # The team confirmed this uncoded matchup was postseason, not a regular-season fixture.
 if (d,away,home_name,ar,hr)==('2026-04-11','永春TB',team,'17','10'):
  continue  # Keep this game in the original input only; do not publish it.
 if (code,d,away,home_name)==('2021093','2021-05-15',team,'MIX'):
  assert scores==[7,0]
  x.update(forfeit=True,status='對手棄賽，7：0 獲勝')
  if mm:x['url']='https://xinheyakiugang1.surge.sh/GameBox.html?'+urlencode({'gameId':code,'gameUri':'https://docs.google.com/spreadsheets/d/'+mm[1]})
  games.append(x)
  continue
 if not y:x['flags'].append('聯盟對戰表未列有效場編，不納入各季戰績')
 if mm:
  x['url']='https://xinheyakiugang1.surge.sh/GameBox.html?'+urlencode({'gameId':code,'gameUri':'https://docs.google.com/spreadsheets/d/'+mm[1]})
  f=src/'raw'/f'{mm[1]}.csv'
  if code=='2017185' and mm[1]=='1PGH31Uf3U2Ac-T0AgOHYoejWuJi6hcxT9KLzbfuUnZw':
   x['status']='原戰報連到其他球隊，不納入球員統計'
  elif f.exists():
   rows=list(csv.reader(f.open(encoding='utf-8-sig',newline='')))
   headers=[i for i,row in enumerate(rows) if len(row)>4 and row[1]=='棒次' and row[4]=='球員']; hi=headers[int(home)] if len(headers)==2 else len(rows)
   if len(rows)>hi and rows[hi][1:2]==['棒次'] :
    for row in rows[hi+1:len(rows) if home else headers[1]]:
     row=(row+['']*36)[:36]
     if not any(row):continue
     slot=number(row[1])
     if (slot is not None and slot>0) or row[1].strip() in ('代','替','替補') or (row[0] and row[4] and number(row[19])):
      stats=[number(v) for v in row[5:19]]
      if stats[0] is not None or number(row[19])==1:
       ident=key(row,0,d)
       if ident:
        # GameBox displays blank event counts as zero. Preserve absent AB for recorded PAs.
        if stats[0] is None and stats[1] in (0,None) and not any(stats): stats=[0]*len(stats)
        if stats[0]==0 and stats[1] is None and not any(stats[2:]): stats[1]=0
        if stats[2] is None and (any(stats[3:7]) or stats[1]==0):
         stats[2]=sum(v or 0 for v in stats[3:7])
        for j in range(3,len(stats)):
         if stats[j] is None and row[5+j].strip()=='': stats[j]=0
        if stats[2] is not None and sum(v or 0 for v in stats[3:7])!=stats[2]:
         x['flags'].append('個別安打與長打拆分不一致')
         stats[3:7]=[None]*4
        x['b'].append([ident,slot if slot and slot>0 else None,*stats])
     if row[23] and number(row[31])==1:
      ident=key(row,20,d)
      try:
       ip=float(row[23]); outs=round(3*ip)
       if abs(3*ip-outs)>.025 or not 0<=outs<=60:outs=None
      except (ValueError,OverflowError):outs=None
      if outs is None and ident and '原戰報投球局數異常或無法判讀' not in x['flags']:x['flags'].append('原戰報投球局數異常或無法判讀')
      if ident:x['p'].append([ident,outs,*[0 if v.strip()=='' else number(v) for v in row[24:36]]])
    if x['b'] or x['p']:
     x['status']='有球員數據'
     if any(None in b[2:5] for b in x['b']):x['flags'].append('個別打席／打數／安打缺值')
     if x['b'] and scores[0] is not None and all(b[13] is not None for b in x['b']) and sum(b[13] for b in x['b'])!=scores[0]:x['flags'].append('球員得分與對戰表比分不一致')
    else:x['status']='戰報無可用球員列'
   else:x['status']='戰報格式待確認'
  else:x['status']='戰報無法讀取'
 if scores==[None,None] and not link:x['status']='未列比分'
 games.append(x)
recover_2017185(games,players,cols,pcols)
years=defaultdict(Counter); flags=Counter()
for g in games:
 years[g['y']][g['status']]+=1
 flags.update(g['flags'])
print({y:dict(v) for y,v in years.items()})
print('games',len(games),'players',len(players),'flags',flags)
print('sample',[(g['s'],len(g['b']),sum(b[4] or 0 for b in g['b']),g['flags'],[(b[1],b[2],b[3],b[4]) for b in g['b'] if b[0]=='NTE046']) for g in games if g['id']=='2026136'])
players=load_roster(games,players)
with (src/'standings.csv').open(encoding='utf-8-sig',newline='') as f:
 league={}
 reader=csv.reader(f)
 assert next(reader)[:4]==['排名','球隊','應賽','已賽']
 for r in reader:
  if len(r)<14 or r[1]!=team or not r[13].isdigit() or not start<=int(r[13])<=end:continue
  assert r[13] not in league
  rank,scheduled,played,w,l,t,points=map(number,[r[0],*r[2:8]])
  def decimal(v):
   try:return float(v)
   except ValueError:return None
  league[r[13]]={'rank':rank,
   'scheduled':scheduled,'g':played,'w':w,'l':l,'t':t,'points':points,
   'pct':decimal(r[8].rstrip('%')),'gb':decimal(r[9]),'raAvg':decimal(r[10]),'rsAvg':decimal(r[11])}
standings={y:[r['w'],r['l'],r['t']] for y,r in league.items()}
out={'games':games,'players':players,'start':start,'end':end,'asof':asof,'bat':cols,'pitch':pcols,'standings':standings,'league':league}
Path('dist/data.js').write_text('window.BOX='+json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+';\n',encoding='utf-8',newline='\n')
import hashlib
index_path=Path('dist/index.html')
if index_path.exists():
 html=index_path.read_text(encoding='utf-8')
 for asset in ('style.css','data.js','videos.js','app.js'):
  ap=Path('dist')/asset
  if ap.exists():
   ver=hashlib.sha256(ap.read_bytes()).hexdigest()[:8]
   html=re.sub(rf'((?:href|src)="){re.escape(asset)}(?:\?v=[0-9a-f]+)?(")',rf'\g<1>{asset}?v={ver}\g<2>',html)
 index_path.write_text(html,encoding='utf-8',newline='\n')
