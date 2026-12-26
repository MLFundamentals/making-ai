/* 독자가 무엇을 했는지 GoatCounter에 사건으로 센다. 웹판의 모든 쪽과 실습자료실이 함께 쓴다.
   누가 했는지, 무엇을 복사했는지는 남기지 않는다. 쿠키도 쓰지 않는다.
   같은 기기에서 8시간 안에 같은 이름의 사건은 한 번만 세어진다(GoatCounter의 세션).
     visit            웹판 방문(들어온 곳, 나라, 기기는 이 사건으로 본다)
     end/ch1/1        절을 15초 넘게 열어 두고 맨 아래까지 내림
     copy, copy/ch3/2 코드 복사(방문 단위, 절 단위)
     lab, lab/ch3/2   실습자료실로 가는 링크 누름
     folder, folder/code, folder/data, folder/all  실습자료실에서 드라이브 폴더 누름 */
(function(){
  var gc=document.querySelector('script[data-goatcounter]'); if(!gc) return;
  var here=location.pathname, inBook=here.indexOf('/book/')>=0,
      m=here.match(/\/book\/(ch\d+)\/([\w-]+)\.html$/), sec=m&&m[2]!=='index'?m[1]+'/'+m[2]:'',
      sent={}, q=[], t0=Date.now();
  function ready(){ return window.goatcounter&&typeof window.goatcounter.count==='function'; }
  function flush(){ while(ready()&&q.length) window.goatcounter.count(q.shift()); }
  function ev(name,title,ref){
    if(sent[name]) return; sent[name]=1;
    q.push({path:name,title:title,referrer:ref||'',event:true}); flush();
  }
  gc.addEventListener('load',flush);
  function whenVisible(f){
    if(document.visibilityState==='visible'){ f(); return; }
    document.addEventListener('visibilitychange',function g(){ if(document.visibilityState==='visible'){ document.removeEventListener('visibilitychange',g); f(); } });
  }
  /* 들어온 곳. 같은 사이트 안에서 온 것은 이름을 붙여 보낸다. */
  function from(){
    var r=document.referrer; if(!r) return '';
    try{ var u=new URL(r); }catch(e){ return ''; }
    if(u.host!==location.host) return r;
    if(/^\/making-ai\/book\//.test(u.pathname)) return 'inside-book';
    if(/^\/making-ai\/?/.test(u.pathname)) return 'lab-page';
    if(/^\/ai-structure\//.test(u.pathname)) return 'ai-structure';
    return '';
  }
  if(inBook) whenVisible(function(){ ev('visit','웹판 방문',from()); });

  /* 끝까지 읽음: 맨 아래 앞뒤 절 단추가 보이고 15초가 지났을 때 */
  var foot=sec&&document.querySelector('nav.pn');
  if(foot&&'IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){
      if(!es.some(function(x){return x.isIntersecting})) return;
      io.disconnect();
      setTimeout(function(){ whenVisible(function(){ ev('end/'+sec,'끝까지 읽음 '+sec); }); },Math.max(0,15000-(Date.now()-t0)));
    });
    io.observe(foot);
  }
  function copied(){ ev('copy','코드 복사'); if(sec) ev('copy/'+sec,'코드 복사 '+sec); }
  document.addEventListener('copy',function(){
    var s=getSelection(), n=s&&s.anchorNode; n=n&&(n.nodeType===1?n:n.parentElement);
    if(n&&n.closest('.code')) copied();
  });
  function click(e){
    if(e.type==='auxclick'&&e.button!==1) return;
    var t=e.target.closest&&e.target.closest('.code .copy, a[href]'); if(!t) return;
    if(t.classList.contains('copy')){ copied(); return; }
    if(inBook){
      if(t.host===location.host&&/^\/making-ai\/(index\.html)?$/.test(t.pathname)){ ev('lab','실습자료실로 감'); if(sec) ev('lab/'+sec,'실습자료실로 감 '+sec); }
    }else if(t.dataset.folder){ ev('folder','실습 폴더 엶'); ev('folder/'+t.dataset.folder,'실습 폴더 엶 '+t.dataset.folder); }
  }
  document.addEventListener('click',click); document.addEventListener('auxclick',click);
})();
