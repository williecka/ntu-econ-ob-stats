'use strict';
const {games,players,bat,pitch,start,end,asof,league}=window.BOX;
const $=x=>document.getElementById(x), esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const sourceBase='https://xinheyakiugang1.surge.sh/';
const seasonSource=y=>sourceBase+'ScoreCardList.html?team1='+encodeURIComponent('台大經濟OB')+'&year='+y;
const standingsSource=y=>sourceBase+'Teamrecord.html?year='+y;
const reconstructionSource=sourceBase+'Teamstatistics.html';
const reconstructionNote='<p class="hint">2017/12/16 對 ALLSTAR：由<a href="'+reconstructionSource+'" target="_blank" rel="noopener">聯盟 2017 團隊數據</a>的逐人年度總計扣除其餘 19 場回推；原戰報誤連，棒次無法確認。</p>';
const years=Array.from({length:end-start+1},(_,i)=>String(end-i));
const recentYears=years.slice(0,3);
const recentLabel='近三年（'+recentYears.at(-1)+'–'+recentYears[0]+'）';
const yearsFor=scope=>scope==='recent'?recentYears:scope?[scope]:years;
const options=(el,items)=>$(el).innerHTML=items.map(([v,k])=>'<option value="'+esc(v)+'">'+esc(k)+'</option>').join('');
let tab=window.location?.hash==='#videos'?'videos':'team',kind='b',sort='pa',dir=-1;
const jersey=k=>/^\d+$/.test(players[k].no)?Number(players[k].no):Infinity;
const playerList=Object.keys(players).sort((a,b)=>(jersey(a)-jersey(b))||players[a].name.localeCompare(players[b].name,'zh-Hant')||a.localeCompare(b));
function playerTier(id){
 const rank=players[id]?.rank;
 return rank==='一軍'?'first':rank==='二軍'?'second':'past';
}
function refreshPlayerOptions(){
 const before=$('player').value, visible=playerList.filter(k=>{
  const tier=playerTier(k);
  return tier==='first'||(tier==='second'?$('reservePlayers').checked:$('allPlayers').checked);
 });
 options('player',[['','請選擇球員'],...visible.map(k=>[k,(players[k].no?'#'+players[k].no+' ':'')+players[k].name])]);
 $('player').value=visible.includes(before)?before:'';
}
const confirmed=games.filter(x=>x.s.every(Number.isInteger)&& (x.b.length||x.p.length|| x.s.some(v=>v>0)));
const slots=[...new Set(games.flatMap(g=>g.b.map(r=>r[1])).filter(Number.isInteger))].sort((a,b)=>a-b);
options('year',[['','全部賽事'],['recent',recentLabel],...years.map(y=>[y,y+' 球季']),...games.some(g=>!g.y&&!g.postseason)?[['unassigned','球季未註明']]:[]]);refreshPlayerOptions();
options('slot',[['','全部棒次'],...slots.map(n=>[n,'第 '+n+' 棒']),['?','代打／棒次不明']]);
const cols={
 b:[['g','出賽'],['pa','打席'],['ab','打數'],['h','安打'],['tb','壘打數'],['avg','打擊率'],['obp','上壘率†'],['slg','長打率'],['ops','OPS†'],['rc','RC†'],['iso','純長打率 ISO'],['h1','一安'],['h2','二安'],['h3','三安'],['hr','全壘打'],['rbi','打點'],['r','得分'],['so','三振'],['free','四死'],['sh','犧打'],['sb','盜壘'],['cs','盜刺']],
 p:[['g','登板'],['outs','局數'],['era','防禦率'],['ra7','平均失分'],['whip','WHIP†'],['k7','K/7'],['free7','四死/7†'],['h7','H/7'],['oavg','被安打率†'],['kp','三振率 K%'],['freep','四死率'],['kfree','K／四死'],['bf','人次'],['k','奪三振'],['free','四死'],['h','被安打'],['hr','被全壘打'],['r','失分'],['er','責失'],['w','勝'],['l','敗'],['t','和'],['sv','救援']]
};
const quotient=(n,d)=>d>0?n/d:null;
const pitcherRoles=[['starter','先發'],['middle','中繼'],['finisher','後援']];
const roleLabels=new Map(pitcherRoles);
options('role',[['','全部角色'],...pitcherRoles]);
function pitchingRole(game,index){
 if(game.reconstructed)return null;
 // GameBox pitching rows are kept in scorecard order.
 return index===0?'starter':index===game.p.length-1?'finisher':'middle';
}
function add(gs,type,id=null,slot='',role=''){
 const keys=type==='b'?bat:pitch, a=Object.fromEntries(keys.map(k=>[k,0])),missing=new Set(),matches=new Set(),samples={};
 // Sum numerator and denominator components over the same eligible rows, then divide once.
 function cohort(k,fields,ok=()=>true){
  if(!fields.every(v=>Number.isInteger(v)&&v>=0)||!ok()){missing.add(k);return;}
  const bucket=samples[k]??=fields.map(()=>0); fields.forEach((v,i)=>bucket[i]+=v);
 }
 for(const x of gs)for(const [i,r] of x[type].entries()){
  if((id&&r[0]!==id)||(type==='b'&&slot&&String(r[1]??'?')!==slot)||(type==='p'&&role&&pitchingRole(x,i)!==role))continue;
  matches.add(x.id);
  const row=Object.fromEntries(keys.map((k,i)=>[k,r[i+(type==='b'?2:1)]]));
  keys.forEach(k=>{const n=row[k];if(n==null)missing.add(k);else a[k]+=n;});
  if(type==='b'){
   const {ab,h,h1,h2,h3,hr,free}=row, hits=[h1,h2,h3,hr];
   const tb=hits.every(Number.isInteger)&&Number.isInteger(h)&&hits.reduce((t,v)=>t+v,0)===h?h1+2*h2+3*h3+4*hr:null;
   cohort('tb',[tb]);cohort('avg',[h,ab],()=>h<=ab);
   cohort('slg',[tb,ab],()=>h<=ab);cohort('iso',[tb,h,ab],()=>h<=ab);
   cohort('obp',[h,ab,free],()=>h<=ab);
   cohort('ops',[h,ab,free,tb],()=>h<=ab);
  }else{
   const {outs,bf,k,free,h,r:runs,er}=row;
   cohort('era',[er,outs]);cohort('ra7',[runs,outs]);cohort('whip',[h,free,outs]);
   cohort('k7',[k,outs]);cohort('free7',[free,outs]);cohort('h7',[h,outs]);
   cohort('oavg',[h,bf,free],()=>h+free<=bf);cohort('kp',[k,bf],()=>k<=bf);
   cohort('freep',[free,bf],()=>free<=bf);cohort('kfree',[k,free]);
  }
 }
 a.g=matches.size;
 function metric(k,calc){a[k]=samples[k]?calc(...samples[k]):null;}
 if(type==='b'){
  metric('tb',t=>t);metric('avg',quotient);metric('slg',quotient);
  metric('iso',(t,h,n)=>quotient(t-h,n));
  metric('obp',(h,n,f)=>quotient(h+f,n+f));
  metric('ops',(h,n,f,t)=>n>0?quotient(h+f,n+f)+t/n:null);
  a.rc=null;
  const rc=samples.ops;
  if(rc){const [h,n,f,t]=rc;a.rc=quotient((h+f)*t,n+f);}
  if(missing.has('ops'))missing.add('rc');
 }else{
  for(const k of ['era','ra7','k7','free7','h7'])metric(k,(n,out)=>quotient(21*n,out));
  metric('whip',(h,f,out)=>quotient(3*(h+f),out));
  metric('oavg',(h,bf,f)=>quotient(h,bf-f));
  metric('kp',quotient);metric('freep',quotient);metric('kfree',quotient);
 }
 a.missing=missing;
 return a;
}
function fmt(v,k){
 if(v==null)return '—';
 if(k==='outs')return Math.floor(v/3)+'.'+(v%3);
 if(['kp','freep'].includes(k))return (100*v).toFixed(1)+'%';
 if(['era','ra7','whip','k7','free7','h7','kfree','rc'].includes(k))return v.toFixed(2);
 if(['avg','slg','pct','obp','ops','iso','oavg'].includes(k))return v.toFixed(3).replace(/^0/,'');
 return v;
}
function table(title,headers,rows,sortable=false,footer=null){return '<div class="scroll" tabindex="0"><table><caption>'+esc(title)+'</caption><thead><tr>'+headers.map(([k,l],i)=>'<th scope="col">'+(sortable&&i?'<button data-sort="'+k+'">'+esc(l)+(sort===k?(dir===-1?' ▾':' ▴'):'')+'</button>':esc(l))+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody>'+(footer?'<tfoot><tr><th scope="row">'+esc(footer[0])+'</th>'+footer.slice(1).map(v=>'<td>'+v+'</td>').join('')+'</tr></tfoot>':'')+'</table></div>';}
const panel=(x,extra='')=>'<section class="panel'+(extra?' '+extra:'')+'">'+x+'</section>';
const playerButton=id=>'<button class="linkbtn" data-player="'+esc(id)+'">'+esc(players[id].name)+'</button> <span class="hint">'+esc(players[id].no?'#'+players[id].no:'')+'</span>';
const stats=(a,type)=>cols[type].map(([k])=>fmt(a[k],k)+(a.missing.has(k)?' *':''));
const gsFor=y=>games.filter(g=>!g.postseason&&(y==='unassigned'?g.y==null:y==='recent'?recentYears.includes(g.y):y?g.y===y:g.y!=null));
const seasonLabel=y=>y==='unassigned'?'球季未註明':y==='recent'?recentLabel:y+' 球季';
function teamSum(gs){let w=0,l=0,t=0,rs=0,ra=0;for(const g of gs)if(confirmed.includes(g)){const [s,o]=g.s;rs+=s;ra+=o;s>o?w++:o>s?l++:t++;}const b=gs.filter(x=>x.b.length).length,p=gs.filter(x=>x.p.length).length;return {w,l,t,g:w+l+t,rs,ra,pct:w+l?w/(w+l):null,b,p};}
function teamStatSummary(gs,selectedSeason,type){
 const all=gs.filter(g=>confirmed.includes(g)&&!g.forfeit);
 const total=add(all,type);
 const expected=yearsFor(selectedSeason).reduce((n,y)=>n+(league[y]?.g??0),0)-gs.filter(g=>g.forfeit&&confirmed.includes(g)).length;
 return {total,incomplete:total.g!==expected||total.g!==all.length||total.missing.size>0};
}
function teamStatPanel(gs,season,type){
 const title=type==='b'?'打擊合計':'投球合計';
 const {total,incomplete}=teamStatSummary(gs,season,type);
 if(!total.g)return panel('<h2>'+title+'</h2><p class="hint">這組篩選沒有可統計的戰報。</p>');
 return panel((incomplete?'<p class="hint">'+title+'：戰報有缺漏，以下僅合計可核對的資料。</p>':'')+
  table(title,[['x','球隊'],...cols[type]],[['台大經濟 OB',...stats(total,type)]]));
}
function leagueFmt(v,k){
 if(v==null)return '—';
 if(k==='pct')return v.toFixed(1)+'%';
 if(k==='raAvg'||k==='rsAvg')return v.toFixed(3);
 return esc(v);
}
function sumLeague(selected=years){
 const rows=selected.map(y=>league[y]).filter(Boolean),total=Object.fromEntries(['scheduled','g','w','l','t'].map(k=>[k,rows.every(r=>Number.isInteger(r[k]))?rows.reduce((a,r)=>a+r[k],0):null]));
 total.pct=total.w+total.l?100*total.w/(total.w+total.l):null;
 return total;
}
const labelSlot=s=>s==='?'?'代打／棒次不明':'第 '+s+' 棒';
const videoChannel={league:['新和野球聯盟','channel-wk7bj'],jim:['Jim’s Baseball Channel','jimcytsai']};
function videoLink(v){
 const source=videoChannel[v.source]?.[0];
 if(!source||!/^[a-zA-Z0-9_-]{11}$/.test(v.id))return '';
 const part=v.title.match(/(?:\d{6}|\d{8})\s+(\d{1,2})\s*$/)?.[1];
 const label=part?'第 '+part+' 段':/精華/.test(v.title)?'比賽精華':v.title;
 return '<li><a href="https://www.youtube.com/watch?v='+v.id+'" target="_blank" rel="noopener" title="'+esc(v.title)+'">'+esc(label)+'</a><span>'+esc(source)+'</span></li>';
}
function videoList(vids){
 const rank=title=>/精華/.test(title)?1000:Number(title.match(/(?:\d{6}|\d{8})\s+(\d{1,2})\s*$/)?.[1]||0);
 return '<ul class="video-links">'+[...vids].sort((a,b)=>(a.source==='jim'?0:1)-(b.source==='jim'?0:1)||rank(a.title)-rank(b.title)||a.title.localeCompare(b.title,'zh-Hant')).map(videoLink).join('')+'</ul>';
}
function videoView(scope){
 const data=Array.isArray(window.GAME_VIDEOS)?window.GAME_VIDEOS:[];
 const groups=new Map(), unmatched=[];
 for(const v of data){
  if(!v.code){if(!scope)unmatched.push(v);continue;}
  if(scope&&!yearsFor(scope).includes(v.code.slice(0,4)))continue;
  if(!groups.has(v.code))groups.set(v.code,{...v,clips:[]});
  groups.get(v.code).clips.push(v);
 }
 const ordered=[...groups.values()].sort((a,b)=>b.date.localeCompare(a.date)||b.code.localeCompare(a.code));
 const channels=Object.values(videoChannel).map(([label,handle])=>'<a href="https://www.youtube.com/@'+handle+'" target="_blank" rel="noopener">'+esc(label)+'</a>').join('、');
 let out=panel('<h2>比賽影片</h2><p class="hint">依比賽日期由新到舊。同場不同段或不同鏡頭放在一起，點連結到 YouTube 觀看。</p><p class="hint">來源：'+channels+'。只列已辨識的公開連結，舊影片可能不齊。</p>');
 out+=ordered.map((g,i)=>panel('<details class="video-game"'+(i===0?' open':'')+'><summary><strong>'+esc(g.date+' 對 '+g.opponent)+'</strong><span>'+esc(g.code.slice(0,4))+' 球季・'+g.clips.length+' 部</span></summary>'+videoList(g.clips)+'</details>','video-panel')).join('');
 if(unmatched.length)out+=panel('<details class="video-game"><summary><strong>場次未確認</strong><span>'+unmatched.length+' 部</span></summary><p class="hint">片名可辨識隊伍，但未能與聯盟場編可靠配對。</p>'+videoList(unmatched)+'</details>','video-panel');
 if(!ordered.length&&!unmatched.length)out+=panel('<p>這個球季目前沒有找到可列出的影片。</p>');
 return out;
}
function render(){
 document.querySelectorAll('[data-tab]').forEach(el=>el.setAttribute('aria-current',String(el.dataset.tab===tab)));
 const y=$('year').value,type=kind,id=$('player').value,slot=type==='b'?$('slot').value:'',role=type==='p'?$('role').value:'',gs=gsFor(y);
 $('kindBat').setAttribute('aria-pressed',String(type==='b'));$('kindPitch').setAttribute('aria-pressed',String(type==='p'));
 $('filters').hidden=tab==='notes';$('kindLabel').hidden=!['players','detail'].includes(tab);$('playerLabel').hidden=tab!=='detail';$('allPlayersLabel').hidden=tab!=='detail';$('reservePlayersLabel').hidden=tab!=='detail';$('slotLabel').hidden=type!=='b'||!['players','detail'].includes(tab);$('searchLabel').hidden=tab!=='players';$('roleLabel').hidden=type!=='p'||!['players','detail'].includes(tab);
 let html='';
 if(tab==='team'){
  const headers=[['y','球季'],['rank','排名'],['scheduled','應賽'],['g','已賽'],['w','勝'],['l','敗'],['t','和'],['points','積分'],['pct','勝率'],['gb','勝差'],['raAvg','平均失分'],['rsAvg','平均得分']];
  const seasonRows=[...yearsFor(y)].sort().map(n=>[n==='unassigned'?seasonLabel(n):'<a target="_blank" rel="noopener" href="'+standingsSource(n)+'">'+esc(n)+'</a>',...headers.slice(1).map(([k])=>leagueFmt(league[n]?.[k],k))]);
  const teamCareer=sumLeague(),footer=['隊史總成績',...headers.slice(1).map(([k])=>leagueFmt(teamCareer[k],k))];
  html=panel('<p class="hint">球隊戰績採聯盟總表。點球季可開啟該季聯盟總表。隊史總成績包含全部球季。</p>'+table('各年度球季｜聯盟總表',headers,seasonRows,false,footer));
  if(y&&league[y])html+=panel('<a target="_blank" rel="noopener" href="'+seasonSource(y)+'">查看台大經濟 OB '+y+' 球季逐場對戰表</a>');
  if(y==='unassigned')html+=panel('<p>未註明球季的比賽不列入聯盟總表。可到「逐場紀錄」查看。</p>');
  html+=teamStatPanel(gs,y,'b')+teamStatPanel(gs,y,'p');
 } else if(tab==='players'){
  if(!cols[type].some(([k])=>k===sort))sort=type==='b'?'pa':'outs';
  const q=$('search').value.trim().toLowerCase();
  const active=playerList.filter(k=>playerTier(k)!=='past'&&(!q||(players[k].name+' '+players[k].no+' #'+players[k].no).toLowerCase().includes(q))).map(k=>[k,add(gs,type,k,slot,role)]).filter(([,a])=>a.g>0);
  active.sort((a,b)=>{const x=a[1][sort],z=b[1][sort];return x==null?(z==null?0:1):z==null?-1:dir*(x-z);});
  html=active.length?panel(table('球員排行｜聯盟一軍、二軍'+(role?'｜'+roleLabels.get(role):'')+'（點姓名看球員分析）',[['name','球員'],...cols[type]],active.map(([k,a])=>[playerButton(k),...stats(a,type)]),true),'leaderboard'):panel('<p>這組篩選沒有球員資料。</p>');
 } else if(tab==='detail'&&!id){
  html=panel('<p>請先選擇球員，再查看逐季與'+(type==='b'?'棒次':'投手角色')+'成績。</p>');
 } else if(tab==='detail'&&id){
  const p=players[id],total=add(gsFor(''),type,id),foot=total.g?['生涯總成績',...stats(total,type)]:null;
  const noTitle=p.numberSource==='league'?'聯盟最新名單':'近一次有背號的戰報';
  html=panel('<h2>'+esc(p.name)+' '+(p.no?'<span class="badge" title="'+noTitle+'">#'+esc(p.no)+'</span>':'')+'</h2>'+
   (foot?'<p class="hint">生涯總成績包含全部球季及'+(type==='b'?'棒次':'投手角色')+'，不受篩選影響。</p>':'<p>這位球員尚無可顯示的'+(type==='b'?'打擊':'投球')+'紀錄。</p>'));
  const yearly=yearsFor(y).slice().reverse().map(yy=>[yy,add(gsFor(yy),type,id,slot,role)]).filter(([,a])=>a.g);
  if(foot)html+=panel((yearly.length?'':'<p class="hint">這組篩選沒有逐季紀錄。</p>')+
   table('逐年球季'+(slot?'｜'+labelSlot(slot):role?'｜'+roleLabels.get(role):''),[['x','球季'],...cols[type]],yearly.map(([yy,a])=>[esc(yy),...stats(a,type)]),false,foot));
  if(type==='b'&&foot){
   const split=slots.concat('?').map(n=>[String(n),add(gs,type,id,String(n))]).filter(([,a])=>a.g);
   html+=panel((split.length?'':'<p class="hint">這組篩選沒有棒次資料。</p>')+
    table('按棒次｜'+(y?seasonLabel(y):'生涯')+'（比較時請看打席樣本）',[['x','棒次'],...cols.b],split.map(([n,a])=>[esc(labelSlot(n)),...stats(a,'b')]),false,foot));
  }
  if(type==='p'&&foot){
   const split=pitcherRoles.filter(([key])=>!role||key===role).map(([key,label])=>[label,add(gs,'p',id,'',key)]).filter(([,a])=>a.g);
   const unknown=gs.some(g=>g.reconstructed&&g.p.some(r=>r[0]===id));
   html+=panel('<p class="hint">依戰報登板順序：第一任是先發，最後一任是後援，其餘是中繼。單場只有一位投手時只算先發。'+(unknown?'順序不明的紀錄仍計入總成績。':'')+'</p>'+
    (split.length?'':'<p class="hint">這組篩選沒有符合的投球紀錄。</p>')+
    table('按投手角色｜'+(y?seasonLabel(y):'生涯'),[['x','角色'],...cols.p],split.map(([label,a])=>[label,...stats(a,'p')]),false,foot));
  }
  const log=gs.slice().reverse().map(g=>[g,add([g],type,id,slot,role)]).filter(([,a])=>a.g);
  if(log.some(([g])=>g.reconstructed))html+=reconstructionNote;
  if(log.length)html+=panel('<details class="game-log"><summary>逐場成績（'+log.length+' 場）</summary>'+table('點場次可開啟原戰報',[['x','比賽'],...cols[type]],log.map(([g,a])=>[gameLink(g),...stats(a,type)]))+'</details>');
 } else if(tab==='games'){
  const inferred=gs.filter(g=>g.reconstructed).map(g=>panel('<details class="game-log"><summary>'+esc(g.d+' 對 '+g.o+'｜回推的打擊與投球明細')+'</summary>'+reconstructionNote+
    ['b','p'].map(type=>table(type==='b'?'打擊｜年度差額':'投球｜年度差額',[['x','球員'],...cols[type]],g[type].map(r=>[playerButton(r[0]),...stats(add([g],type,r[0]),type)]))).join('')+'</details>')).join('');
  html=inferred+panel(table('逐場賽程與資料狀態',[['d','場次'],['o','對手'],['h','攻守'],['s','比分'],['r','賽果'],['i','資料狀態']],gs.slice().reverse().map(g=>[gameLink(g),esc(g.o),g.home?'後攻':'先攻',g.s.every(Number.isInteger)?g.s.join('：'):'—',confirmed.includes(g)?g.s[0]>g.s[1]?'勝':g.s[0]<g.s[1]?'敗':'和':'—',esc([g.status,...g.flags].join('・'))])));
 } else if(tab==='videos'){
  html=videoView(y);
 } else if(tab==='notes'){
  html=panel('<h2>資料範圍與算法</h2><ul><li>以新和野球聯盟逐年對戰表的「台大經濟OB」為準。自 2015 球季起收錄。</li><li>沿用聯盟對戰表規則，以原始場編前四碼認定球季；即使跨年才開打，仍計入原球季。網站只收錄例行賽，不列季後賽與尚未開打的場次。棄賽按聯盟判定比分列入戰績，不計球員成績，也不視為統計缺漏。其他沒有有效場編的紀錄也只供查閱。球隊年度戰績統一採聯盟總表；生涯勝率以各季勝敗加總後計算。</li><li>球員依姓名累積戰報成績，並以聯盟球員編碼確認身分；同名無法確認時保留為不同球員。背號以聯盟最新名單為準，未列在名單的舊成員才沿用最近可核對的戰報背號。「代」及「代＋數字」等非明確棒次者另列，不推測替補所屬棒次。出賽按場次去重。球員分析選單按背號排列，預設只列聯盟一軍；可分開勾選二軍與舊成員。</li><li>打擊：TB＝一安＋2×二安＋3×三安＋4×全壘打；打擊率＝安打÷打數；長打率＝TB÷打數；ISO＝（TB－安打）÷打數。參考 <a href="https://www.mlb.com/glossary/standard-stats/total-bases" target="_blank" rel="noopener">MLB 壘打數定義</a>。</li><li>打擊 †：原表將四壞與觸身合為「四死」，無法區分高飛犧牲打與犧牲觸擊。上壘率估值＝（安打＋四死）÷（打數＋四死），未把高飛犧牲打加進分母，有高飛犧牲打時會偏高；OPS＝估計上壘率＋同一批紀錄的長打率；RC＝（安打＋四死）×TB÷（打數＋四死），為 <a href="https://www.mlb.com/glossary/advanced-stats/runs-created" target="_blank" rel="noopener">基本 RC</a> 的四死版。</li><li>投球：局數以出局數加總，6.2 表示 6 局又 2 個出局數。ERA、RA/7、K/7、四死/7、H/7 都用對應事件數÷實際局數×7。K%＝三振÷對手打席；四死率＝四死÷對手打席。</li><li>投球 †：WHIP 近似值＝（被安打＋四死）÷局數，含觸身球；四死/7 亦含觸身球，不是只算四壞的 BB/7。被安打率估值＝被安打÷（對手打席－四死），無法另扣對方犧打等不計打數的事件，可能偏低。</li><li>進階指標以同一批可用紀錄合計後計算，不平均逐場比率。事件欄原表空白沿用 GameBox 的顯示規則計為 0；計算所需欄位無法核對時跳過該筆，* 表示只用可核對的資料；沒有可用分母時顯示「—」。</li><li>逐場紀錄保留對戰表原比分，個人成績通常採同場的 GameBox。2017/12/16 現採用聯盟更正後的原始戰報。球隊戰績、排名、應賽、積分、勝差與場均得失分依聯盟總表。打擊與投球合計依所選球季的例行賽戰報統計；有缺漏時僅合計可核對的資料並加以註明。</li></ul>');
 }
 if(!gs.length&&tab!=='notes'&&tab!=='videos')html=panel('<p>此球季沒有同隊名的對戰紀錄。</p>')+html;if(!html)html=panel('<p>沒有可顯示的資料。</p>');
 const metricHint=tab!=='notes'&&html.includes('†')?'<p class="hint">† 使用四死合計或可取得欄位估算，與標準公式可能不同。<button class="linkbtn" data-tab="notes">看公式</button></p>':'';
 $('view').innerHTML=metricHint+html+(tab!=='notes'&&html.includes(' *<')?'<p class="hint">* 部分原始欄位缺漏，該項僅計可核對的資料。</p>':'');
}
function gameLink(g){const s=esc(g.d+' · '+(g.code||'場編未列')+' · '+g.o+(!g.y?'（球季未註明）':g.d.slice(0,4)!==g.y?'（'+seasonLabel(g.y)+'）':''));return g.url?'<a href="'+esc(g.url)+'" target="_blank" rel="noopener">'+s+'</a>':s+(g.reconstructed?'（年度差額回推）':'');}
$('coverage').textContent='截至 '+asof;
document.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.kind==='b'||b.dataset.kind==='p'){kind=b.dataset.kind;render();return;}if(b.dataset.tab){tab=b.dataset.tab;render();}if(b.dataset.player){tab='detail';const tier=playerTier(b.dataset.player);if(tier!=='first'){const box=$(tier==='second'?'reservePlayers':'allPlayers');if(!box.checked){box.checked=true;refreshPlayerOptions();}}$('player').value=b.dataset.player;render();}if(b.dataset.sort){if(sort===b.dataset.sort)dir*=-1;else{sort=b.dataset.sort;dir=-1;}render();}});
$('filters').addEventListener('change',e=>{if(['allPlayers','reservePlayers'].includes(e.target.id))refreshPlayerOptions();render();});$('search').addEventListener('input',render);render();
