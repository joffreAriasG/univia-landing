/* Botón flotante de WhatsApp. La etiqueta de origen la agrega origen.js (ADR 0004).
   H-DET: en todo el sitio se esconde mientras queda sobre un control de menos de 120 px de alto (botón, enlace,
   pregunta, filtro, campo); sobre pósteres de video y portadas del blog sigue visible. landing.js usa
   univiaTapaControl en el inicio, planes y plataforma; aquí se aplica en el blog y los artículos, que además lo
   esconden cuando la banda final con WhatsApp está a la vista (H-46). */
(function(){
  var CONTROLES='a[href],button,summary,select,input,textarea,[role=button]',MARGEN=8,GRANDE=120;
  window.univiaTapaControl=function(flo){
    var cs=getComputedStyle(flo),raiz=document.documentElement,m=MARGEN;
    var der=raiz.clientWidth-parseFloat(cs.right),abajo=raiz.clientHeight-parseFloat(cs.bottom);
    var a={left:der-flo.offsetWidth,right:der,top:abajo-flo.offsetHeight,bottom:abajo};
    return [].some.call(document.querySelectorAll(CONTROLES),function(b){
      if(b===flo||flo.contains(b))return false;
      var r=b.getBoundingClientRect();
      if(!r.width||!r.height||r.height>=GRANDE)return false;
      if(!(r.left<a.right+m&&r.right>a.left-m&&r.top<a.bottom+m&&r.bottom>a.top-m))return false;
      return getComputedStyle(b).visibility!=='hidden';
    });
  };
  var flo=document.querySelector('.wa-float'),banda=document.querySelector('.cta-band');
  if(!flo||!banda)return;
  var enBanda=false,tapa=false,pend=false;
  function sync(){flo.classList.toggle('away',enBanda||tapa);}
  function revisa(){pend=false;tapa=window.univiaTapaControl(flo);sync();}
  function pide(){if(pend)return;pend=true;requestAnimationFrame(revisa);}
  window.addEventListener('scroll',pide,{passive:true});window.addEventListener('resize',pide);window.addEventListener('load',pide);
  document.addEventListener('click',pide);document.addEventListener('toggle',pide,true);document.addEventListener('transitionend',pide);document.addEventListener('keyup',pide);
  if('ResizeObserver' in window)new ResizeObserver(pide).observe(document.body);
  if('IntersectionObserver' in window){
    new IntersectionObserver(function(es){es.forEach(function(en){enBanda=en.isIntersecting;sync();});},{threshold:0.05}).observe(banda);
  }
  revisa();
})();
