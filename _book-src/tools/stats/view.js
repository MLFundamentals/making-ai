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
/* 횟수에는 늘 '번', 비율에는 늘 '%'를 붙이고 둘을 같은 칸에 두지 않는다. */
var times=function(x){return n(x)+'번'};
var share=function(a,b){var r=b?a/b*100:0; return r>0&&r<1?'<1%':Math.round(r)+'%'};
function row(name,cells,w){ return '<div class="hb"><span>'+esc(name)+'</span>'+cells.map(function(c){return '<b>'+esc(c)+'</b>'}).join('')+'<i style="--w:'+Math.min(100,w)+'%"></i></div>'; }
var NONE='<p class="sub">아직 없습니다.</p>';
/* 횟수와 비율 두 칸. 막대는 비율(꽉 차면 모든 방문) */
function both(rows,sum){ return rows.length?'<div class="hb hh"><span></span><b>방문</b><b>비율</b></div>'+rows.map(function(r){return row(r[0],[times(r[1]),share(r[1],sum)],sum?r[1]/sum*100:0)}).join(''):NONE; }
/* 횟수만. 막대는 가장 많은 것에 견준 길이 */
function counts(rows){ var m=Math.max.apply(null,rows.map(function(r){return r[1]}).concat([1])); return rows.map(function(r){return row(r[0],[times(r[1])],r[1]/m*100)}).join('')||NONE; }
/* 비율만. 막대는 그 비율 */
function rates(rows){ return rows.map(function(r){return row(r[0],[r[1]+'%'],r[1])}).join(''); }
function than(a,b,unit){ if(b==null) return '앞 기간 숫자 없음'; return '앞 기간 '+unit(b)+(unit(a)===unit(b)?(/%$/.test(unit(b))?'와':'과')+' 같아요':a>b?'보다 늘었어요':'보다 줄었어요'); }
function trend(){
  if(!cur) return; var L=cur.days.map(function(x){return {t:md(x.d)+' ('+DOW[x.d.getDay()]+')',s:md(x.d),v:x.v}});
  if(unit==='week'){ var W=[]; for(var i=cur.days.length;i>0;i-=7){ var a=cur.days.slice(Math.max(0,i-7),i);
      W.unshift({t:md(a[0].d)+'부터 '+md(a[a.length-1].d)+'까지'+(a.length<7?' ('+a.length+'일)':''),s:md(a[0].d),v:a.reduce(function(p,q){return p+q.v},0)}); } L=W; }
  var mx=Math.max.apply(null,L.map(function(x){return x.v})),top=nice(mx),done=false;
  $('plot').innerHTML=grid(top)+L.map(function(x){ var pk=x.v===mx&&mx>0&&!done; if(pk) done=true; var h=x.v/top*100;
    return '<div class="c" tabindex="0" data-t="'+esc(x.t+'\n방문 '+times(x.v))+'"><u style="height:'+h+'%"></u>'+(pk?'<em style="bottom:calc('+h+'% + 6px)">'+times(x.v)+'</em>':'')+'</div>'}).join('');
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
  var p100=function(x){return x+'%'}, sec=function(x){return x.toFixed(1)+'절'}, avg=function(X){return X.visits?X.opens/X.visits:0}, Q=P&&P.visits?P:null;
  $('kpi').innerHTML=[['방문 횟수',times(D.visits),than(D.visits,Q&&Q.visits,times)],
    ['한 번에 읽은 절',sec(avg(D)),than(avg(D),Q&&avg(Q),sec)],
    ['끝까지 읽은 비율',p100(pct(D.ends,D.opens)),than(pct(D.ends,D.opens),Q&&pct(Q.ends,Q.opens),p100)],
    ['코드를 복사한 비율',p100(pct(D.vCopy,D.visits)),than(pct(D.vCopy,D.visits),Q&&pct(Q.vCopy,Q.visits),p100)]]
    .map(function(k){return '<div><span>'+k[0]+'</span><b>'+k[1]+'</b><small>'+k[2]+'</small></div>'}).join('');
  trend();
  $('refs').innerHTML=both(D.refs,D.visits); $('loc').innerHTML=both(D.loc,D.visits); $('dev').innerHTML=both(D.dev,D.visits);
  // 읽기: 책 전체를 한 줄로
  var cuts=cutsOf(D),cutKey={}; cuts.forEach(function(c){cutKey[c.s[0]]=1});
  var mx=0; BOOK.forEach(function(ch){ch[1].forEach(function(s){mx=Math.max(mx,D.secs[s[0]].open)})}); var top=nice(mx);
  $('book').innerHTML=grid(top)+BOOK.map(function(ch){ return '<div class="ch" style="flex:'+ch[1].length+' 1 0">'+ch[1].map(function(s){ var q=D.secs[s[0]];
      return '<div class="c'+(cutKey[s[0]]?' cut':'')+'" tabindex="0" data-t="'+esc(ROM(ch)+'-'+label(s)+'\n연 방문 '+times(q.open)+'\n끝까지 읽음 '+times(q.end)+', 연 방문의 '+pct(q.end,q.open)+'%')+'">'
        +'<u class="s" style="bottom:'+q.end/top*100+'%;height:'+(q.open-q.end)/top*100+'%"></u><u style="height:'+q.end/top*100+'%"></u></div>'}).join('')+'</div>'}).join('');
  $('roman').innerHTML=BOOK.map(function(ch,i){return '<span style="flex:'+ch[1].length+' 1 0"><b>'+ROM(ch)+'</b><s>'+(i+1)+'</s></span>'}).join('');
  $('cuts').innerHTML=cuts.map(function(c){return '<li><span>'+esc(ROM(c.ch)+'-'+label(c.s))+'</span><b>'+Math.round(c.p*100)+'% 줄어듦</b><small>이 절 '+times(c.a)+', 다음 절 '+times(c.b)+' 열림</small></li>'}).join('')||'<li>아직 판단할 만큼 모이지 않았습니다.</li>';
  $('chs').innerHTML=rates(BOOK.map(function(ch){ var f=D.secs[ch[1][0][0]].open,l=D.secs[ch[1][ch[1].length-1][0]].open; return [ch[0],f?Math.min(100,pct(l,f)):0]; }));
  $('tbl').innerHTML='<table><thead><tr><th>절</th><th>연 방문</th><th>코드 복사</th><th>자료실로</th><th class="rt">끝까지 읽은 비율</th></tr></thead><tbody>'+BOOK.map(function(ch){
    return '<tr class="chr"><td colspan="5">'+esc(ch[0])+'</td></tr>'+ch[1].map(function(s){var q=D.secs[s[0]];
      return '<tr><td>'+esc(label(s))+'</td><td>'+times(q.open)+'</td><td>'+(s[2]?times(q.copy):'')+'</td><td>'+(s[3]?times(q.lab):'')+'</td><td class="rt">'+(q.open?pct(q.end,q.open)+'%':'')+'</td></tr>'}).join('')}).join('')+'</tbody></table>';
  // 실습
  $('steps').innerHTML=[['웹판 방문',D.visits],['코드를 복사한 방문',D.vCopy],['실습자료실로 간 방문',D.vLab],['실습 폴더를 연 방문',D.vFolder]]
    .map(function(k,i){return '<div style="--w:'+Math.min(100,pct(k[1],D.visits))+'%"><b>'+times(k[1])+'</b><span>'+k[0]+'</span>'+(i===3?'<small>자료실로 바로 온 독자 포함</small>':i?'<small>전체 방문의 '+pct(k[1],D.visits)+'%</small>':'')+'</div>'}).join('');
  var all=[]; BOOK.forEach(function(ch){ch[1].forEach(function(s){all.push([ROM(ch)+'-'+label(s),D.secs[s[0]]])})});
  $('topc').innerHTML=counts(all.map(function(a){return [a[0],a[1].copy]}).sort(function(a,b){return b[1]-a[1]}).slice(0,6).filter(function(a){return a[1]>0}));
  $('fold').innerHTML=counts([['실습코드 폴더',D.folders[0]],['실습데이터 폴더',D.folders[1]]]);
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
