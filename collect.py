from urllib.request import urlopen
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
import re,json,csv,io,time
from pathlib import Path
m=json.load(open('schedule.json'))['matches']
ids=sorted({x.group(1) for g in m if '台大經濟OB' in (g['awayTeam'],g['homeTeam']) and g['date'][:4]>='2014' and (x:=re.search(r'/spreadsheets/d/([\w-]+)',g['link']))})
def run(id):
 p=Path('raw')/(id+'.csv')
 if p.exists():return
 u='https://docs.google.com/spreadsheets/d/'+id+'/gviz/tq?'+urlencode({'tqx':'out:csv','sheet':'紀錄單送出','range':'A1:AJ55','headers':'0'})
 for n in range(3):
  try:
   with urlopen(u,timeout=30) as r:b=r.read()
   rows=list(csv.reader(io.StringIO(b.decode('utf-8-sig'))))
   if len(rows)<20 or len(rows[0])<20: raise ValueError('unexpected response')
   p.write_bytes(b);return
  except Exception as e:
   if n==2: print(id,repr(e),flush=True)
   else:time.sleep(1+n)
with ThreadPoolExecutor(max_workers=12) as ex:list(ex.map(run,ids))
print(len(ids),len(list(Path('raw').glob('*.csv'))))
