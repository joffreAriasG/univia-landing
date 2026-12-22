/* Botón flotante de WhatsApp. La etiqueta de origen la agrega origen.js (ADR 0004).
   H-DET: en todo el sitio se esconde mientras queda sobre un control de menos de 120 px de alto (botón, enlace,
   pregunta, filtro, campo); sobre pósteres de video y portadas del blog sigue visible. landing.js usa
   univiaTapaControl en el inicio, planes y plataforma; aquí se aplica en el blog y los artículos, que además lo
   esconden cuando la banda final con WhatsApp está a la vista (H-46).
   H-PUL: el enlace del título que se estira sobre toda la tarjeta del blog se mide por la tarjeta, salvo que el foco
   visible esté dentro de ella (así el flotante no tapa el anillo de foco). */
(function(){
  var CONTROLES='a[href],button,summary,select,input,textarea,[role=button]',MARGEN=8,GRANDE=120;
  window.univiaTapaControl=function(flo){
    var cs=getComputedStyle(flo),raiz=document.documentElement,m=MARGEN;
    var der=raiz.clientWidth-parseFloat(cs.right),abajo=raiz.clientHeight-parseFloat(cs.bottom);
    var a={left:der-flo.offsetWidth,right:der,top:abajo-flo.offsetHeight,bottom:abajo};
    return [].some.call(document.querySelectorAll(CONTROLES),function(b){
      if(b===flo||flo.contains(b))return false;
      var d=b.matches('.card.post h3 a')&&getComputedStyle(b,'::after');
      var tarjeta=d&&d.position==='absolute'&&d.content!=='none'&&b.closest('.card.post');
      var r=(tarjeta||b).getBoundingClientRect(),foco=tarjeta&&tarjeta.querySelector(':focus-visible');
      if(!r.width||!r.height||(r.height>=GRANDE&&!foco))return false;
      if(!(r.left<a.right+m&&r.right>a.left-m&&r.top<a.bottom+m&&r.bottom>a.top-m))return false;
      return getComputedStyle(b).visibility!=='hidden';
    });
  };
  var flo=document.querySelector('.wa-float'),banda=document.querySelector('.cta-band');
  if(!flo)return;
  /* H-NOS: una sola fuente de verdad para la clase `away`. Cada quien (esta regla, landing.js) reporta sus razones
     (banda, contacto, video, tapa) y la clase se pone si alguna está activa: así la página con banda y #contacto
     (Nosotros) no parpadea porque dos scripts la prendan y la apaguen cada uno por su lado. */
  var razones={};
  window.univiaFlotanteRazon=function(clave,valor){
    valor=!!valor;
    if(razones[clave]===valor)return;
    razones[clave]=valor;
    flo.classList.toggle('away',Object.keys(razones).some(function(k){return razones[k];}));
  };
  if(!banda)return;
  var pend=false;
  function revisa(){var tapa;pend=false;tapa=window.univiaTapaControl(flo);window.univiaFlotanteRazon('tapa',tapa);}
  function pide(){if(pend)return;pend=true;requestAnimationFrame(revisa);}
  window.addEventListener('scroll',pide,{passive:true});window.addEventListener('resize',pide);window.addEventListener('load',pide);
  document.addEventListener('click',pide);document.addEventListener('toggle',pide,true);document.addEventListener('transitionend',pide);document.addEventListener('keyup',pide);
  if('ResizeObserver' in window)new ResizeObserver(pide).observe(document.body);
  if('IntersectionObserver' in window){
    new IntersectionObserver(function(es){es.forEach(function(en){window.univiaFlotanteRazon('banda',en.isIntersecting);});},{threshold:0.05}).observe(banda);
  }
  revisa();
})();
