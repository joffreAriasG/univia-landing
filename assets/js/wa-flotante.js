/* Botón flotante de WhatsApp en el blog y los artículos (H-46): se esconde cuando la banda final con WhatsApp está a
   la vista, para no duplicarlo. La etiqueta de origen la agrega origen.js (ADR 0004). */
(function(){
  var flo=document.querySelector('.wa-float'),banda=document.querySelector('.cta-band');
  if(!flo||!banda||!('IntersectionObserver' in window))return;
  new IntersectionObserver(function(es){es.forEach(function(en){flo.classList.toggle('away',en.isIntersecting);});},{threshold:0.05}).observe(banda);
})();
