/* Etiqueta de origen en WhatsApp (ADR 0004, H-36). Se carga en todas las páginas con enlaces a WhatsApp.
   - Al llegar, guarda la campaña (utm_campaign) para toda la visita.
   - Al tocar un enlace a nuestro número (wa.me/<número>), agrega al mensaje «[ref: <página> · <campaña>]».
     Sin campaña: «directo». No toca «compartir por WhatsApp» (wa.me/?text=, sin número) ni el mensaje del
     formulario, que ya lleva su código de solicitud y el origen completo en el lead. */
(function () {
  'use strict';
  var CLAVE = 'univia-campana', MAX = 60;

  try {
    var c = new URLSearchParams(location.search).get('utm_campaign');
    if (c) sessionStorage.setItem(CLAVE, c.trim().slice(0, 40));
  } catch (e) {}

  function campana() {
    try { return sessionStorage.getItem(CLAVE) || 'directo'; } catch (e) { return 'directo'; }
  }
  function pagina() {
    var p = location.pathname.replace(/index\.html$/, '').replace(/^\/+|\/+$/g, '');
    return p || 'inicio';
  }
  function etiqueta() {
    var dentro = pagina() + ' · ' + campana();
    if (dentro.length > MAX) dentro = dentro.slice(0, MAX - 1) + '…';
    return '[ref: ' + dentro + ']';
  }

  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href*="wa.me/"]') : null;
    if (!a) return;
    try {
      var url = new URL(a.href);
      if (!/^\/\d{8,15}$/.test(url.pathname)) return; // solo nuestro número, no «compartir»
      var texto = url.searchParams.get('text') || '';
      if (/Solicitud UT-/.test(texto)) return; // mensaje del formulario
      texto = texto.replace(/\s*\[ref: [^\]]*\]\s*$/, '');
      url.searchParams.set('text', (texto ? texto + ' ' : '') + etiqueta());
      a.href = url.toString();
    } catch (x) {}
  }, true);
})();
