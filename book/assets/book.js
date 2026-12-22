document.querySelectorAll('.code .copy').forEach(function(b){
  b.addEventListener('click',function(){
    var pre=b.closest('.code').querySelector('pre');
    var t=Array.prototype.map.call(pre.querySelectorAll('.l'),function(l){return l.textContent}).join('\n');
    var done=function(){var o=b.textContent;b.textContent='복사했어요';setTimeout(function(){b.textContent=o},1600)};
    if(navigator.clipboard){navigator.clipboard.writeText(t).then(done,function(){})}
  });
});
