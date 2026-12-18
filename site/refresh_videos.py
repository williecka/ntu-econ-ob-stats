"""Collect public team video links from the two configured YouTube channels."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import json
from pathlib import Path
import re
import sys
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
DEST = BASE / 'dist/videos.js'
PREFIX = 'window.GAME_VIDEOS='
YT = 'https://www.youtube.com'
CHANNELS = {
    'league': ('channel-wk7bj', 'UC_nwrrgf01VhktVE3mMpFuA', '新和野球聯盟'),
    'jim': ('jimcytsai', 'UCEVcHa6PSLmOpUmsqjjT6zg', 'Jim’s Baseball Channel'),
}
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}
VID = re.compile(r'[\w-]{11}',re.ASCII)
TEAM = re.compile(r'(?:台大經濟(?:系)?|台大經|經濟)ob',re.I)
VS = re.compile(r'vs\.?|對上|對戰', re.I)
CODE = re.compile(r'\bno[.\s#：:]*(20\d{5})(?!\d)',re.I)
TERMS = ('台大經濟OB','台大經濟','臺大經濟','台大經OB','經濟OB','台大','經濟')

def fetch(url):
    req = Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'zh-TW,zh;q=0.9'})
    with urlopen(req, timeout=18) as r:
        return r.read().decode('utf-8')

def compact(text):
    return re.sub(r'[^\w\u3400-\u9fff]+','',unicodedata.normalize('NFKC', text)).lower().replace('臺','台').replace('飛尼克斯','菲尼克斯').replace('10號','十號').replace('永春ob','永春tb')

def opponent_key(title):
    return compact(title).replace('台大醫學院棒','醫學院棒')

def accepted(title):
    t = compact(title)
    return bool(TEAM.search(t) and VS.search(t) and '季後賽' not in t and '冠軍賽' not in t and '友誼賽' not in t and '熱身賽' not in t)

def rows_from_title(channel,title,name):
    if VID.fullmatch(channel) and accepted(title):
        yield {'id':channel,'title':title.strip(),'source':name}

def text_of(x):
    return x.get('simpleText') or x.get('content') or ''.join(r.get('text','') for r in x.get('runs',[]))

def dicts(x):
    if isinstance(x,dict):
        yield x
        for v in x.values(): yield from dicts(v)
    elif isinstance(x,list):
        for v in x: yield from dicts(v)

def transient(exc):
    return not isinstance(exc, HTTPError) or exc.code in (408,500,502,503,504)

def page_data(url):
    for attempt in range(3):
        try:
            s = fetch(url)
            m = re.search(r'var ytInitialData\s*=\s*',s)
            if not m: raise ValueError('public channel list has no data')
            d,_ = json.JSONDecoder().raw_decode(s[m.end():])
            return d
        except (URLError,TimeoutError,ConnectionError,ValueError) as exc:
            if attempt==2 or not transient(exc): raise
            print('PAGE_RETRY',url,attempt+1,str(exc),file=sys.stderr)
            time.sleep(2**attempt)

def page_rows(source,path):
    handle,identifier,_ = CHANNELS[source]
    d = page_data(f'{YT}/@{handle}/{path}')
    if d.get('metadata',{}).get('channelMetadataRenderer',{}).get('externalId') != identifier:
        raise ValueError('channel identity mismatch')
    ret=[]
    for node in dicts(d.get('contents',{})):
        for k in ('videoRenderer','gridVideoRenderer','lockupViewModel'):
            v=node.get(k,{})
            id=v.get('videoId') or v.get('contentId','')
            if not VID.fullmatch(id): continue
            t=text_of(v.get('title') or v.get('metadata',{}).get('lockupMetadataViewModel',{}).get('title',{}))
            if t: ret.extend(rows_from_title(id,t,source))
    return ret

def atom_rows(source,query):
    _,identifier,_=CHANNELS[source]
    root=ET.fromstring(fetch(f'{YT}/feeds/videos.xml?{query}'))
    if root.tag != '{'+NS['a']+'}feed': raise ValueError('expected YouTube Atom feed')
    entries=root.findall('a:entry', NS)
    if not entries: raise ValueError('empty YouTube feed')
    rows=[]
    for entry in entries:
        if entry.findtext('yt:channelId',namespaces=NS) != identifier: raise ValueError('feed channel identity mismatch')
        video=entry.findtext('yt:videoId',default='',namespaces=NS)
        title=entry.findtext('a:title',default='',namespaces=NS)
        if not VID.fullmatch(video) or not title.strip(): raise ValueError('incomplete YouTube feed')
        for v in rows_from_title(video,title,source):
            published=entry.findtext('a:published',default='',namespaces=NS)[:10]
            if published: v['published']=published
            rows.append(v)
    return rows

def uploads_rows(source,playlist):
    """Replace the 15-item Atom window only with verified public uploads."""
    identifier=CHANNELS[source][1]
    data=page_data(f'{YT}/playlist?list={playlist}')
    if not any(n.get('playlistId')==playlist for n in dicts(data.get('header',{}))):
        raise ValueError('wrong uploads playlist')
    rows=[]
    seen=set()
    for node in dicts(data.get('contents',{})):
        item=node.get('lockupViewModel',{})
        if item.get('contentType')!='LOCKUP_CONTENT_TYPE_VIDEO': continue
        video=item.get('contentId','')
        title=text_of(item.get('metadata',{}).get('lockupMetadataViewModel',{}).get('title',{}))
        owners={n['browseId'] for n in dicts(item) if 'browseId' in n}
        if owners!={identifier} or not VID.fullmatch(video) or not title.strip():
            raise ValueError('unverified uploads entry')
        if video in seen: continue
        seen.add(video)
        rows.extend(rows_from_title(video,title,source))
        if len(seen)==15: return rows
    raise ValueError('incomplete uploads window')

def feed_rows(source):
    identifier=CHANNELS[source][1]
    playlist='UU'+identifier[2:]
    # Retry transient transport failures only. Identity and parsing errors are fatal.
    for attempt,query in enumerate((f'channel_id={identifier}',f'channel_id={identifier}',
                                    f'playlist_id={playlist}')):
        try:
            rows=atom_rows(source,query)
        except (URLError,TimeoutError,ConnectionError) as exc:
            if not transient(exc): raise
            print('FEED_RETRY',source,attempt+1,str(exc),file=sys.stderr)
            time.sleep(2**attempt)
        else:
            if attempt: print('FEED_RECOVERED',source,'uploads-atom' if attempt==2 else 'channel-atom')
            return rows
    rows=uploads_rows(source,playlist)
    print('FEED_RECOVERED',source,'verified-uploads-page')
    return rows

def source_roles(match):
    h=match.get('homeTeam',''); a=match.get('awayTeam','')
    if compact(h)=='台大經濟ob': return a
    if compact(a)=='台大經濟ob': return h
    return ''

def league_schedule():
    paths=[]
    try:
        paths.append(json.loads(fetch('https://xinheyakiugang1.surge.sh/Schedule.Json')))
    except Exception as e: print('SCHEDULE_FALLBACK',str(e),file=sys.stderr)
    for p in ('weekly-new-schedule.json','schedule.json'):
        try: paths.append(json.loads((BASE.parent/p).read_text()))
        except (OSError,ValueError): continue
    out={}
    for s in paths:
        for r in s.get('matches',[]):
            opp=source_roles(r); k=str(r.get('gameCode','')); d=r.get('date','').replace('/','-')
            if opp and re.fullmatch(r'20\d{5}',k) and re.fullmatch(r'20\d\d-\d\d-\d\d',d):
                out.setdefault(k, {'code':k,'date':d,'opponent':opp})
    return out

def classify(v, schedule):
    title=unicodedata.normalize('NFKC',v['title'])
    t=opponent_key(title); code=CODE.search(title)
    # The previously excluded April 11 postseason is never listed.
    if '0411' in t and '永春tb' in t and '季後' in t: return None
    # Ignore league game numbers when looking for dates; prefer the last valid 4/6/8 digit token.
    dated=CODE.sub('',title)
    dated=re.sub(r'(?<!\d)(20\d{2})[./-](\d{1,2})[./-](\d{1,2})(?!\d)', lambda m:m[1]+m[2].zfill(2)+m[3].zfill(2),dated)
    date_tokens=re.findall(r'(?<!\d)(?:20\d{6}|\d{6}|\d{4})(?!\d)',dated)
    def valid(s):
        try:
            yy=int(s[:-4]) + (2000 if len(s)==6 else 0) if len(s)>4 else 2000
            return dt.date(yy,int(s[-4:-2]),int(s[-2:]))
        except ValueError: return None
    dates=[(s,valid(s)) for s in date_tokens if valid(s)]
    ds,raw=dates[-1] if dates else ('',None)
    m=None
    if code:
        row=schedule.get(code[1])
        # If this official number is absent or the opponent disagrees, don't group it automatically.
        if row and opponent_key(row['opponent']) in t: m=row
        elif row: return None
    elif raw:
        want=raw.strftime('%m-%d')
        hits=[r for r in schedule.values() if r['date'][5:]==want and (len(ds)==4 or r['date']==raw.isoformat()) and opponent_key(r['opponent']) in t]
        if len(hits)>1 and v.get('published'):
            try:
                pub=dt.date.fromisoformat(v['published'])
                near=[r for r in hits if -1<=(pub-dt.date.fromisoformat(r['date'])).days<=35]
                if len(near)==1: hits=near
            except ValueError: pass
        if len(hits)==1: m=hits[0]
    if m: v.update(m)
    return v

def load_current():
    try:
        return {v['id']:v for v in json.loads(DEST.read_text().removeprefix(PREFIX).strip().removesuffix(';'))}
    except FileNotFoundError: return {}

def save(rows):
    content=PREFIX+json.dumps(rows,ensure_ascii=False,sort_keys=True,separators=(',',':'))+';\n'
    if not DEST.exists() or DEST.read_text()!=content:
        tmp=DEST.with_suffix('.tmp')
        tmp.write_text(content,encoding='utf-8');tmp.replace(DEST)
        return True
    return False

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--backfill',action='store_true',help='search the two public archives by team name')
    a=ap.parse_args()
    current=load_current(); incoming={}; failures=[]; seen=set()
    jobs=[(s,'feed','') for s in CHANNELS]+[(s,'page','videos') for s in CHANNELS]+[(s,'page','streams') for s in CHANNELS]
    terms=TERMS if a.backfill else ('台大經濟OB','台大經OB')
    jobs += [(s,'page','search?'+urlencode({'query':t})) for s in CHANNELS for t in terms]
    done=[]
    with ThreadPoolExecutor(max_workers=6) as pool:
        tasks=[(s,k,p,pool.submit(feed_rows,s) if k=='feed' else pool.submit(page_rows,s,p)) for s,k,p in jobs]
        schedule=league_schedule()
        for s,k,p,f in tasks:
            try:
                candidates=f.result()
                if k=='feed' or p=='videos': seen.add(s)
                done.append((s,k,p,len(candidates)))
                for rec in candidates:
                    id=rec['id']; incoming[id]={**incoming.get(id,{}),**rec}
            except Exception as e: failures.append((s,k,p,str(e)))
        # A small number of exact league game-code lookups recovers additional innings
        # without attempting to crawl either entire channel.
        if a.backfill:
            codes=sorted({m[1] for v in incoming.values() if (m:=CODE.search(v['title'])) and m[1] in schedule} | ({'2025123','2026161'} & schedule.keys()))
            tasks=[(c,pool.submit(page_rows,'league','search?'+urlencode({'query':c}))) for c in codes[:40]]
            for c,f in tasks:
                try:
                    recs=f.result()
                    for v in recs:
                        if (m:=CODE.search(v['title'])) and m[1]==c: incoming[v['id']]={**incoming.get(v['id'],{}),**v}
                except Exception as e: failures.append(('league','code',c,str(e)))
    out=dict(current)
    for id,v in incoming.items():
        r=classify({**{k:x for k,x in current.get(id,{}).items() if k=='published'},**v},schedule)
        if r:
            if 'code' not in r and current.get(id,{}).get('code'):
                r.update({k:current[id][k] for k in ('code','opponent','date')})
            out[id]=r
    data=sorted(out.values(),key=lambda v:v['id'])
    for f in failures: print('SOURCE_WARNING',*f,file=sys.stderr)
    for s in CHANNELS:
        print(s, sum(v['source']==s for v in data), 'collected', sum(v['source']==s for v in incoming.values()), 'reachable', s in seen)
    if failures or seen!=set(CHANNELS):
        print('VIDEOS_FAILED keeping verified videos',file=sys.stderr)
        return 2
    changed=save(data) if data or seen else False
    print('VIDEOS_CHANGED' if changed else 'VIDEOS_UNCHANGED', 'total',len(data),'new',len(out.keys()-current.keys()),'matched',sum('code' in v for v in data))
    return 2 if not seen else 0

if __name__=='__main__': sys.exit(main())
