/* 독자 현황 그리기(숫자를 가져오는 일은 live.js). draw(D)가 화면 전체를 그린다.
   D = {days:[{d:Date,v}], prev:{visits,opens,ends,copy}|null, visits, opens, ends, vCopy, vLab, vFolder,
        refs:[[이름,수]], loc:[[이름,수]], dev:[[이름,수]], folders:[코드,데이터],
        secs:{'ch1/1':{open,end,copy,lab}}, period} */
var $=function(id){return document.getElementById(id)};
var esc=function(s){return String(s).replace(/[&<>"']/g,function(c){return'&#'+c.charCodeAt(0)+';'})};
var n=function(x){return Math.round(x).toLocaleString('ko-KR')};
var pct=function(a,b){return b?Math.round(a/b*100):0};
var md=function(d){return (d.getMonth()+1)+'월 '+d.getDate()+'일'};
var DOW='일월화수목금토', unit='day', cur=null;
var ROM=function(ch){return ch[0].split('. ')[0]};
var label=function(s){return s[1]};
function nice(m){ if(m<=4) return 4; var p=Math.pow(10,Math.floor(Math.log10(m))),k=m/p; return (k<=1?1:k<=2?2:k<=4?4:k<=6?6:k<=8?8:10)*p; }
function grid(top){ return [1,.5].map(function(f){return '<span class="g" style="bottom:'+f*100+'%"><i>'+n(top*f)+'</i></span>'}).join(''); }
function hb(rows,sum,mx){ var m=mx||Math.max.apply(null,rows.map(function(r){return r[1]}).concat([1]));
  return rows.map(function(r){return '<div class="hb"><span>'+esc(r[0])+(r[2]?' <small>'+esc(r[2])+'</small>':'')+'</span><b>'+n(r[1])+(sum?' <small>'+pct(r[1],sum)+'%</small>':'')+'</b><i style="--w:'+(r[1]/m*100)+'%"></i></div>'}).join('')||'<p class="sub">아직 없습니다.</p>'; }
function diff(a,b,pt){ if(b==null) return '앞 기간 숫자 없음'; var x=pt?a-b:(b?Math.round((a-b)/b*100):0);
  if(!pt&&!b) return '앞 기간 숫자 없음'; return '앞 기간보다 '+(x===0?'변화 없음':Math.abs(x)+(pt?'%p':'%')+(x>0?' 늘었어요':' 줄었어요')); }
function trend(){
  if(!cur) return; var L=cur.days.map(function(x){return {t:md(x.d)+' ('+DOW[x.d.getDay()]+')',s:md(x.d),v:x.v}});
  if(unit==='week'){ var W=[]; for(var i=cur.days.length;i>0;i-=7){ var a=cur.days.slice(Math.max(0,i-7),i);
      W.unshift({t:md(a[0].d)+'부터 '+md(a[a.length-1].d)+'까지'+(a.length<7?' ('+a.length+'일)':''),s:md(a[0].d),v:a.reduce(function(p,q){return p+q.v},0)}); } L=W; }
  var mx=Math.max.apply(null,L.map(function(x){return x.v})),top=nice(mx),done=false;
  $('plot').innerHTML=grid(top)+L.map(function(x){ var pk=x.v===mx&&mx>0&&!done; if(pk) done=true; var h=x.v/top*100;
    return '<div class="c" tabindex="0" data-t="'+esc(x.t+'\n방문 '+n(x.v))+'"><u style="height:'+h+'%"></u>'+(pk?'<em style="bottom:calc('+h+'% + 6px)">'+n(x.v)+'</em>':'')+'</div>'}).join('');
  var k=[0,Math.floor((L.length-1)/2),L.length-1].filter(function(v,i,a){return a.indexOf(v)===i});
  $('px').innerHTML=k.map(function(i){return '<span>'+L[i].s+'</span>'}).join('');
  [].forEach.call($('unit').children,function(b){b.setAttribute('aria-pressed',b.dataset.u===unit)});
}
function cutsOf(D){ var r=[]; BOOK.forEach(function(ch){ ch[1].forEach(function(s,i){ var nx=ch[1][i+1]; if(!nx) return;
    var a=D.secs[s[0]].open,b=D.secs[nx[0]].open; if(a>=10&&b<a) r.push({ch:ch,s:s,nx:nx,a:a,b:b,p:(a-b)/a}); }); });
  return r.sort(function(x,y){return y.p-x.p}).slice(0,5); }
function draw(D){ cur=D; var P=D.prev;
  if(D.days.length<14) unit='day'; $('unit').hidden=D.days.length<14; if(D.days.length>60) unit='week';
  $('say').textContent=!D.visits?D.period+' 아직 센 방문이 없습니다.':D.period+' '+n(D.visits)+'번 찾아왔고, 그중 '+n(D.vCopy)+'번은 코드를 복사해 갔어요.';
  $('kpi').innerHTML=[['방문',n(D.visits),diff(D.visits,P&&P.visits)],
    ['한 번에 읽은 절',(D.visits?D.opens/D.visits:0).toFixed(1)+'절',P&&P.visits?'앞 기간에는 '+(P.opens/P.visits).toFixed(1)+'절':'앞 기간 숫자 없음'],
    ['끝까지 읽은 비율',pct(D.ends,D.opens)+'%',diff(pct(D.ends,D.opens),P&&pct(P.ends,P.opens),1)],
    ['코드를 복사한 방문',pct(D.vCopy,D.visits)+'%',diff(pct(D.vCopy,D.visits),P&&pct(P.vCopy,P.visits),1)]]
    .map(function(k){return '<div><span>'+k[0]+'</span><b>'+k[1]+'</b><small>'+k[2]+'</small></div>'}).join('');
  trend();
  $('refs').innerHTML=hb(D.refs,D.visits); $('loc').innerHTML=hb(D.loc,D.visits); $('dev').innerHTML=hb(D.dev,D.visits);
  // 읽기: 책 전체를 한 줄로
  var cuts=cutsOf(D),cutKey={}; cuts.forEach(function(c){cutKey[c.s[0]]=1});
  var mx=0; BOOK.forEach(function(ch){ch[1].forEach(function(s){mx=Math.max(mx,D.secs[s[0]].open)})}); var top=nice(mx);
  $('book').innerHTML=grid(top)+BOOK.map(function(ch){ return '<div class="ch" style="flex:'+ch[1].length+' 1 0">'+ch[1].map(function(s){ var q=D.secs[s[0]];
      return '<div class="c'+(cutKey[s[0]]?' cut':'')+'" tabindex="0" data-t="'+esc(ROM(ch)+'-'+label(s)+'\n연 방문 '+n(q.open)+' · 끝까지 '+n(q.end)+' ('+pct(q.end,q.open)+'%)')+'">'
        +'<u class="s" style="bottom:'+q.end/top*100+'%;height:'+(q.open-q.end)/top*100+'%"></u><u style="height:'+q.end/top*100+'%"></u></div>'}).join('')+'</div>'}).join('');
  $('roman').innerHTML=BOOK.map(function(ch,i){return '<span style="flex:'+ch[1].length+' 1 0"><b>'+ROM(ch)+'</b><s>'+(i+1)+'</s></span>'}).join('');
  $('cuts').innerHTML=cuts.map(function(c){return '<li><span>'+esc(ROM(c.ch)+'-'+label(c.s))+'</span><b>'+Math.round(c.p*100)+'% 줄어듦</b><small>'+n(c.a)+'번 열렸고, 다음 절은 '+n(c.b)+'번</small></li>'}).join('')||'<li>아직 판단할 만큼 모이지 않았습니다.</li>';
  $('chs').innerHTML=hb(BOOK.map(function(ch){ var f=D.secs[ch[1][0][0]].open,l=D.secs[ch[1][ch[1].length-1][0]].open; return [ch[0],f?Math.min(100,pct(l,f)):0]; }),0,100).replace(/<\/b>/g,'%</b>');
  $('tbl').innerHTML='<table><thead><tr><th>절</th><th>연 방문</th><th>끝까지</th><th>코드 복사</th><th>자료실로</th></tr></thead><tbody>'+BOOK.map(function(ch){
    return '<tr class="chr"><td colspan="5">'+esc(ch[0])+'</td></tr>'+ch[1].map(function(s){var q=D.secs[s[0]];
      return '<tr><td>'+esc(label(s))+'</td><td>'+n(q.open)+'</td><td>'+pct(q.end,q.open)+'%</td><td>'+(s[2]?n(q.copy):'')+'</td><td>'+(s[3]?n(q.lab):'')+'</td></tr>'}).join('')}).join('')+'</tbody></table>';
  // 실습
  $('steps').innerHTML=[['웹판 방문',D.visits],['코드를 복사한 방문',D.vCopy],['실습자료실로 간 방문',D.vLab],['실습 폴더를 연 방문',D.vFolder]]
    .map(function(k,i){return '<div style="--w:'+Math.min(100,pct(k[1],D.visits))+'%"><b>'+n(k[1])+'</b><span>'+k[0]+'</span>'+(i===3?'<small>자료실로 바로 온 독자 포함</small>':i?'<small>방문의 '+pct(k[1],D.visits)+'%</small>':'')+'</div>'}).join('');
  var all=[]; BOOK.forEach(function(ch){ch[1].forEach(function(s){all.push([ROM(ch)+'-'+label(s),D.secs[s[0]]])})});
  $('topc').innerHTML=hb(all.map(function(a){return [a[0],a[1].copy]}).sort(function(a,b){return b[1]-a[1]}).slice(0,6).filter(function(a){return a[1]>0}));
  $('fold').innerHTML=hb([['실습코드 폴더',D.folders[0]],['실습데이터 폴더',D.folders[1]]]);
}
/* 말풍선: 마우스를 올리거나, 누르거나, 탭으로 옮기면 */
(function(){ var t=$('tip');
  function show(e){ var c=e.target.closest&&e.target.closest('[data-t]'); if(!c){t.hidden=true;return}
    t.textContent=c.dataset.t; t.hidden=false; var r=c.getBoundingClientRect(),w=t.offsetWidth,h=t.offsetHeight;
    var x=e.clientX||r.left+r.width/2, y=e.clientY||r.top+r.height/2;
    t.style.left=Math.max(8,Math.min(innerWidth-w-8,x-w/2))+'px'; t.style.top=Math.max(8,y-h-14)+'px'; }
  ['pointermove','pointerdown','focusin'].forEach(function(k){document.addEventListener(k,show)});
  document.addEventListener('scroll',function(){t.hidden=true},true);
  $('unit').onclick=function(e){ if(e.target.dataset.u){unit=e.target.dataset.u;trend()} };
})();
