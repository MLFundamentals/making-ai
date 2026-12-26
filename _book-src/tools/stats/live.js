/* GoatCounter에서 숫자를 가져온다. 열쇠(API 키)는 이 기기의 브라우저에만 두고, 통계를 읽을 때 GoatCounter로만 보낸다. */
var API='https://'+CONF.code+'.goatcounter.com/api/v0/stats/', KEY='gc-read-key', SINCE=new Date(CONF.since), cache={}, turn=0, want=30;
function getKey(){ try{return localStorage.getItem(KEY)||''}catch(e){return ''} }
function setKey(v){ try{ v?localStorage.setItem(KEY,v):localStorage.removeItem(KEY); return true }catch(e){ return false } }
var key=getKey(), last=0;
function wait(ms){ return new Promise(function(ok){setTimeout(ok,ms)}); }
/* 1초에 네 번까지만 받아 준다. 브라우저의 사전 확인도 한 번으로 세므로 0.55초씩 띄운다. */
var line=Promise.resolve();
function api(path,q){
  var p=line.then(function(){ return one(path,q,0); });
  line=p.catch(function(){});
  return p;
}
async function one(path,q,n){
  await wait(Math.max(0,last+550-Date.now())); last=Date.now();
  var u=API+path+'?'+Object.keys(q).map(function(k){return k+'='+encodeURIComponent(q[k])}).join('&'), r;
  try{ r=await fetch(u,{headers:{Authorization:'Bearer '+key},cache:'no-store',referrerPolicy:'no-referrer'}); }
  catch(e){ if(n<1){ await wait(1200); return one(path,q,n+1); } throw {kind:'net'}; }
  if((r.status===429||r.status>=500)&&n<4){ await wait(1500*(n+1)); return one(path,q,n+1); }
  if(r.status===401||r.status===403) throw {kind:'key'};
  if(!r.ok) throw {kind:'http',status:r.status};
  return r.json();
}
/* 한 번에 100개까지라서, 받은 것을 빼 가며 끝까지 받는다. */
async function hits(a,b){
  var all={}, ids=[];
  for(var i=0;i<12;i++){
    var q={start:a.toISOString(),end:b.toISOString(),limit:100}; if(ids.length) q.exclude_paths=ids.join(',');
    var j=await api('hits',q), before=ids.length;
    (j.hits||[]).forEach(function(h){ if(ids.indexOf(h.path_id)<0){ ids.push(h.path_id); all[h.path]=h; } });
    if(!j.more) return all;
    if(ids.length===before) break;
  }
  throw {kind:'page'};
}
function cnt(H,p){ return H[p]?H[p].count||0:0; }
function sum(H){
  var S={},O=0,E=0; BOOK.forEach(function(ch){ch[1].forEach(function(s){ var o=cnt(H,CONF.base+s[0]+'.html'),e=Math.min(o,cnt(H,'end/'+s[0]));
    S[s[0]]={open:o,end:e,copy:cnt(H,'copy/'+s[0]),lab:cnt(H,'lab/'+s[0])}; O+=o;E+=e; })});
  return {secs:S,opens:O,ends:E,visits:cnt(H,'visit'),vCopy:cnt(H,'copy'),vLab:cnt(H,'lab'),vFolder:cnt(H,'folder'),folders:[cnt(H,'folder/code'),cnt(H,'folder/data')]};
}
function group(list,name,max){
  var o={}; (list||[]).forEach(function(x){ var k=name(x); o[k]=(o[k]||0)+x.count; });
  var r=Object.keys(o).map(function(k){return [k,o[k]]}).filter(function(x){return x[1]>0}).sort(function(a,b){return b[1]-a[1]});
  if(r.length>max){ var rest=r.slice(max-1).reduce(function(p,x){return p+x[1]},0); r=r.slice(0,max-1).concat([['그 밖',rest]]); }
  return r;
}
var REF=[[/^$/,'주소 직접 입력, 앱'],[/^lab-page$/,'실습자료실'],[/^ai-structure$/,'구조 원리 자료 안내'],[/^inside-book$/,'책을 열어 둔 채 다시 읽음'],
  [/^(https?:\/\/)?(m\.)?(blog|cafe)\.naver\./i,'네이버 블로그와 카페'],[/search\.naver\./i,'네이버 검색'],[/^(https?:\/\/)?([\w-]+\.)*naver\./i,'네이버'],[/^google$|(^|\.|\/)google\./i,'구글 검색'],
  [/search\.daum\.|^(https?:\/\/)?(www\.|m\.)?daum\./i,'다음 검색'],[/(^|\.|\/)bing\.com/i,'빙 검색'],[/brunch\.co\.kr/i,'브런치'],[/yes24\.com/i,'예스24'],[/chatgpt\.com|chat\.openai\.com/i,'챗GPT'],[/claude\.ai/i,'클로드']];
function refName(x){ var s=(x.name||'').trim(); if(/^\((unknown|no data|direct)\)$/i.test(s)) s=''; for(var i=0;i<REF.length;i++) if(REF[i][0].test(s)) return REF[i][1]; return s.replace(/^https?:\/\//,''); }
function locName(x){ var c=String(x.id||'').slice(0,2).toUpperCase(); try{ if(/^[A-Z]{2}$/.test(c)) return new Intl.DisplayNames(['ko'],{type:'region'}).of(c) }catch(e){} return x.name&&!/unknown/i.test(x.name)?x.name:'알 수 없음'; }
function devName(x){ var s=(x.id||'')+' '+(x.name||''); return /tablet/i.test(s)?'태블릿':/phone/i.test(s)?'휴대전화':/desktop|computer|laptop|monitor/i.test(s)?'컴퓨터':'알 수 없음'; }
function iso(d){ return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2); }
async function load(days){
  var now=new Date(), today=new Date(now.getFullYear(),now.getMonth(),now.getDate()), end=new Date(Math.ceil(now/36e5)*36e5);
  var a=days?new Date(today.getFullYear(),today.getMonth(),today.getDate()-days+1):SINCE, cut=a<SINCE; if(cut) a=SINCE;
  if(end<=a) end=new Date(+a+36e5);
  var H=await hits(a,end), D=sum(H), v=H.visit, by={};
  (v&&v.stats||[]).forEach(function(s){ by[s.day]=(by[s.day]||0)+(s.daily||0); });
  D.days=[]; for(var d=new Date(a.getFullYear(),a.getMonth(),a.getDate());d<=today;d.setDate(d.getDate()+1)) D.days.push({d:new Date(d),v:by[iso(d)]||0});
  D.period=days&&!cut?'지난 '+days+'일 동안':md(SINCE)+'부터';
  D.refs=[];D.loc=[];D.dev=[];D.prev=null;
  if(v){ var q={start:a.toISOString(),end:end.toISOString(),limit:100,include_paths:v.path_id};
    D.refs=group((await api('toprefs',q)).stats,refName,7); D.loc=group((await api('locations',q)).stats,locName,5); D.dev=group((await api('sizes',q)).stats,devName,4); }
  if(days&&!cut){ var b=new Date(a.getFullYear(),a.getMonth(),a.getDate()-days); if(b>=SINCE) D.prev=sum(await hits(b,new Date(a-36e5))); }
  D.at=now; return D;
}
var MSG={key:'열쇠가 맞지 않거나 통계를 읽을 권한이 없습니다. GoatCounter에서 ‘Read statistics’를 켠 API 키인지 확인해 주세요.',
  net:'GoatCounter에 연결하지 못했습니다. 인터넷 연결을 확인하고, 광고 차단기를 쓰신다면 이 페이지에서는 꺼 주세요.'};
function lock(msg){ $('st').hidden=true; $('lock').hidden=false; $('kmsg').textContent=msg||''; $('open').disabled=false; $('open').textContent='열기'; }
async function show(days){
  want=days; var my=++turn;
  [].forEach.call($('per').children,function(b){b.setAttribute('aria-pressed',+b.dataset.p===days)});
  var c=cache[days]; if(c&&Date.now()-c.at<3e5){ unit='day'; draw(c); done(c); return true; }
  $('when').textContent='숫자를 불러오는 중입니다. 몇 초 걸립니다.'; $('all').setAttribute('aria-busy','true');
  try{ var D=await load(days); cache[days]=D; if(my!==turn) return true; unit='day'; draw(D); done(D); return true; }
  catch(e){ if(my!==turn) return false; $('all').removeAttribute('aria-busy');
    if(e&&e.kind==='key'){ setKey(''); key=''; lock(MSG.key); return false; }
    if(!(e&&e.kind)) console.error(e);
    var m=MSG[e&&e.kind]||'숫자를 불러오지 못했습니다. 잠시 뒤에 다시 열어 주세요.'; $('when').textContent=m; if(!$('lock').hidden) lock(m); return false; }
}
function done(D){ $('lock').hidden=true; $('st').hidden=false; $('all').hidden=false; $('all').removeAttribute('aria-busy');
  $('when').textContent=D.at.getHours()+'시 '+('0'+D.at.getMinutes()).slice(-2)+'분에 불러온 숫자입니다.'; }
$('per').onclick=function(e){ if(e.target.dataset.p) show(+e.target.dataset.p) };
$('since').textContent=SINCE.getFullYear()+'년 '+md(SINCE);
$('kform').onsubmit=async function(e){ e.preventDefault(); var v=$('k').value.trim(); if(!v) return;
  key=v; cache={}; $('kmsg').textContent=''; $('open').disabled=true; $('open').textContent='확인하는 중';
  if(await show(want)){ $('k').value=''; if(!setKey(v)) $('when').textContent+=' 이 브라우저는 열쇠를 기억하지 못해 다음에 다시 넣어야 합니다.'; } };
$('forget').onclick=function(){ setKey(''); key=''; cache={}; turn++; ['say','kpi','plot','px','refs','loc','dev','book','roman','cuts','chs','tbl','stp','topc','fold'].forEach(function(i){if($(i))$(i).textContent=''}); $('steps').textContent=''; lock('이 기기에서 열쇠를 지웠습니다.'); };
if(key){ $('lock').hidden=true; $('st').hidden=false; $('all').hidden=true; show(30); }
