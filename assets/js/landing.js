/* Planes, menú, videos, contacto y formulario (inicio, plataforma, planes). Fuente principal: este repositorio (antes: artefactos de claude.ai). */
(function(){
  var box=document.getElementById('err');
  function show(msg){box.textContent='Algo falló en la página: '+msg;box.hidden=false;}
  window.addEventListener('error',function(e){show(e.message||'error desconocido');});
  try{
    /* ===== Datos de contacto (cámbialos aquí) ===== */
    var CONTACTO={whatsapp:'593999813244', whatsappVisible:'+593 99 981 3244', correo:'conversemos@univiatech.com'};

    /* ===== Planes: cifras de la Presentación Univia Tech 2026 ===== */
    var PLANES=[
      {id:'start', nombre:'Univia Start', para:'Micro y pequeñas empresas que quieren orden desde ya.', mensual:79.99, activacion:280, horasActivacion:8, horasCapacitacion:4, dto:5, usuarios:5,
       modulos:['Contabilidad','Facturación electrónica','Anexo Transaccional ATS','Formularios 103 y 104','Plan de cuentas NIIF/SRI','Conciliación bancaria','Comisiones de vendedores y liquidación de tarjetas','Compras','Ventas','Inventario (stock)']},
      {id:'smart', nombre:'Univia Smart', para:'Pymes que ya crecieron y necesitan decidir con datos.', mensual:149.99, activacion:840, horasActivacion:24, horasCapacitacion:8, dto:10, usuarios:10, destacado:true,
       hereda:'Todo Univia Start', modulos:['Gestión de activos fijos','Gestión de clientes (CRM)','WhatsApp integrado al CRM','Tableros de BI']},
      {id:'next', nombre:'Univia Next', para:'Empresas en expansión (retail, comercio electrónico) con operación más compleja.', mensual:274.99, activacion:2170, horasActivacion:62, horasCapacitacion:14, dto:12, usuarios:25,
       hereda:'Todo Univia Smart', modulos:['Punto de venta en línea y sin conexión','Integración con plataformas de pago','Portal de clientes y proveedores','Manufactura y calidad del producto','Subcontratación','Tickets de soporte'],
       pronto:['RR. HH.: reclutamiento, asistencia, turnos y evaluaciones','Nómina']},
      {id:'one', nombre:'Univia One', para:'Empresas grandes con más usuarios, más acompañamiento y, próximamente, el módulo de su industria.', mensual:499.99, activacion:3500, horasActivacion:100, horasCapacitacion:20, dto:15, usuarios:50,
       hereda:'Todo Univia Next', modulos:['Proyectos','Integraciones por API REST','Webhooks y datos en tiempo real'],
       industrias:['Educación: colegios e institutos','Cursos en línea y academias','Salud: clínicas y consultorios','Restaurantes']}
    ];

    /* ===== Costo de implementación (H-78, RN-12): valor único, junto a PLANES (ADR 0003). Tarjetas, tabla y FAQ lo leen de aquí. ===== */
    var implementacion=0;

    /* ===== Horas adicionales (precio por hora, sin IVA): fuente única con PLANES (ADR 0003) =====
       Las tarjetas de planes/index.html y las preguntas frecuentes se prueban contra estos valores. */
    var BOLSAS=[
      {id:'individual', nombre:'Hora individual', horas:1, hora:35},
      {id:'bolsa-10', nombre:'Paquete de 10 horas', horas:10, hora:31.5},
      {id:'bolsa-20', nombre:'Paquete de 20 horas', horas:20, hora:29.75}
    ];

    /* Formato de dinero de Ecuador: $1.619,89 */
    function usd(n){
      var s=(Math.round(n*100)/100).toFixed(2).split('.');
      return '$'+s[0].replace(/\B(?=(\d{3})+(?!\d))/g,'.')+','+s[1];
    }
    function anual(p){return Math.round(p.mensual*12*(100-p.dto))/100;}
    window.__univia={usd:usd,anual:anual,PLANES:PLANES,BOLSAS:BOLSAS,implementacion:implementacion};
    /* RN-11: la cifra de usuarios de la franja del inicio sale de PLANES */
    document.querySelectorAll('[data-usuarios]').forEach(function(s){PLANES.forEach(function(p){if(p.id===s.dataset.usuarios)s.textContent=p.usuarios;});});

    var anualOn=false;
    function el(tag,cls,txt){var e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e;}

    function asterisco(){var a=el('a','ast','*');a.href='#nota-activacion';a.setAttribute('aria-label','Ver la nota sobre la activación');return a;}
    function renderPlanes(){
      var wrap=document.getElementById('plans');if(!wrap)return;wrap.textContent='';
      PLANES.forEach(function(p){
        var c=el('article','plan'+(p.destacado?' featured':''));
        c.appendChild(el('h3',null,p.nombre));
        c.appendChild(el('p','for',p.para));
        var pr=el('div','price');
        if(anualOn){
          pr.appendChild(el('b',null,usd(anual(p))));
          pr.appendChild(el('small',null,'al año + IVA, con '+p.dto+' % de descuento (equivale a '+usd(anual(p)/12)+' al mes)'));
          pr.appendChild(el('small','ahorro','Ahorras '+usd((Math.round(p.mensual*12*100)-Math.round(anual(p)*100))/100)+' al año + IVA'));
        }else{
          pr.appendChild(el('b',null,usd(p.mensual)));
          pr.appendChild(el('small',null,'al mes + IVA'));
        }
        c.appendChild(pr);
        /* H-78 (opción A): implementación y activación en el mismo bloque, y una sola nota (#nota-activacion) para las dos cifras */
        var ar=el('div','arranque');ar.setAttribute('role','group');
        ar.setAttribute('aria-label','Costo de implementación: '+usd(implementacion)+'. Activación: '+usd(p.activacion)+' + IVA, pago único.');
        ar.appendChild(el('p','et','Costo de implementación'));
        var cz=el('p','cero'),rayo=el('span','rayo','⚡︎');rayo.setAttribute('aria-hidden','true');
        cz.appendChild(rayo);cz.appendChild(document.createTextNode(usd(implementacion)));ar.appendChild(cz);
        var co=el('p','costo','Activación: '),cv=el('span','nw',usd(p.activacion)+' + IVA');
        cv.appendChild(asterisco());co.appendChild(cv);co.appendChild(document.createTextNode(', '));co.appendChild(el('span','nw','pago único'));ar.appendChild(co);
        c.appendChild(ar);
        var dl=el('ul','datos');
        [p.usuarios+' usuarios · 1 empresa (RUC)',p.horasActivacion+' h de activación']
          .forEach(function(d){dl.appendChild(el('li',null,d));});
        c.appendChild(dl);
        if(p.industrias){
          c.appendChild(el('p','pronto-titulo industrias-titulo','Próximamente, sin costo extra en One'));
          var ui=el('ul','pronto industrias');
          p.industrias.forEach(function(m){ui.appendChild(el('li',null,m));});
          c.appendChild(ui);
          c.appendChild(el('p','pronto-cierre','¿Tu sector es otro? Lo revisamos en la demo.'));
        }
        var ul=el('ul');
        if(p.hereda)ul.appendChild(el('li','inherit',p.hereda));
        p.modulos.forEach(function(m){ul.appendChild(el('li',null,m));});
        c.appendChild(ul);
        if(p.pronto){
          c.appendChild(el('p','pronto-titulo','Próximamente, sin costo extra en Next'));
          var up=el('ul','pronto');
          p.pronto.forEach(function(m){up.appendChild(el('li',null,m));});
          c.appendChild(up);
        }
        var b=el('a','btn '+(p.destacado?'btn-primary':'btn-ghost'),'Quiero '+p.nombre.replace('Univia ',''));
        b.href='#agenda';
        b.addEventListener('click',function(){var s=document.getElementById('f-plan');s.value=p.nombre;});
        c.appendChild(b);
        wrap.appendChild(c);
      });
    }
    function renderTabla(){
      var rows=[
        ['Usuarios incluidos',function(p){return String(p.usuarios);}],
        ['Empresas (RUC) incluidas',function(){return '1';}],
        ['Mensualidad (+ IVA)',function(p){return usd(p.mensual);}],
        ['Costo de implementación',function(){return usd(implementacion);}],
        ['Activación (pago único, + IVA)',function(p){return usd(p.activacion);},true],
        ['Horas de activación',function(p){return p.horasActivacion+' horas';}],
        ['De esas horas, capacitación',function(p){return p.horasCapacitacion+' de '+p.horasActivacion+' horas';},false,'sub'],
        ['Descuento por pago anual',function(p){return p.dto+' %';}],
        ['Total anual con descuento (+ IVA)',function(p){return usd(anual(p));}],
        ['Módulos por industria',function(p){var td=el('td');if(!p.industrias){var r=el('span',null,'—');r.setAttribute('aria-hidden','true');td.className='no';td.appendChild(r);td.appendChild(el('span','sr-only','No incluye'));return td;}td.appendChild(el('span','ind-et','Próximamente, sin costo extra'));var u=el('ul','ind-lista');p.industrias.forEach(function(m){u.appendChild(el('li',null,m));});td.appendChild(u);return td;},false,'',true]
      ];
      var tb=document.getElementById('plan-table');if(!tb)return;tb.textContent='';
      rows.forEach(function(r){
        var tr=el('tr');if(r[3])tr.className=r[3];var th=el('th',null,r[0]);th.scope='row';tr.appendChild(th);
        if(r[2]){var ast=el('a','ast','*');ast.href='#nota-activacion';ast.setAttribute('aria-label','Ver la nota sobre la activación');th.appendChild(ast);}
        PLANES.forEach(function(p){var v=r[1](p);tr.appendChild(typeof v==='string'?el('td',null,v):v);});
        tb.appendChild(tr);
      });
    }
    function setBilling(on){
      anualOn=on;
      document.getElementById('bill-m').setAttribute('aria-pressed',String(!on));
      document.getElementById('bill-y').setAttribute('aria-pressed',String(on));
      renderPlanes();
    }
    if(document.getElementById('bill-m')){document.getElementById('bill-m').addEventListener('click',function(){setBilling(false);});
    document.getElementById('bill-y').addEventListener('click',function(){setBilling(true);});
    document.getElementById('bill-y').textContent='Pago anual (hasta '+Math.max.apply(null,PLANES.map(function(p){return p.dto;}))+' % menos)';}
    renderPlanes();renderTabla();



    /* ===== Menú del celular ===== */
    var burger=document.getElementById('burger'),mm=document.getElementById('mobile-menu');
    function setMenu(open){burger.setAttribute('aria-expanded',String(open));burger.setAttribute('aria-label',open?'Cerrar menú':'Abrir menú');mm.hidden=!open;}
    if(burger&&mm){
    burger.addEventListener('click',function(){setMenu(mm.hidden);});
    mm.querySelectorAll('a').forEach(function(a){a.addEventListener('click',function(){setMenu(false);});});
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!mm.hidden){setMenu(false);burger.focus();}});
    window.addEventListener('resize',function(){if(window.innerWidth>940&&!mm.hidden)setMenu(false);});
    }
    /* Pestaña resaltada según la sección que se está viendo */
    var tabs=[].slice.call(document.querySelectorAll('.nav > ul a')),tabBase=document.querySelector('.nav > ul a[aria-current="page"]');
    var tabSec=tabs.map(function(a){var h=a.getAttribute('href')||'';return h.charAt(0)==='#'?{a:a,s:document.querySelector(h)}:null;}).filter(function(x){return x&&x.s;});
    if(tabSec.length){
      var marcaTab=function(){
        var act=tabBase;
        tabSec.forEach(function(x){var r=x.s.getBoundingClientRect();var y=window.innerHeight*.45;if(r.top<=y&&r.bottom>y)act=x.a;});
        tabs.forEach(function(a){if(a===act){if(a!==tabBase)a.setAttribute('aria-current','true');}else if(a!==tabBase||act!==tabBase){a.removeAttribute('aria-current');}});
        if(act===tabBase&&tabBase)tabBase.setAttribute('aria-current','page');
      };
      window.addEventListener('scroll',marcaTab,{passive:true});marcaTab();
    }

    /* El botón flotante de WhatsApp se esconde en Contacto para no tapar el formulario */
    var flo=document.querySelector('.wa-float'),contacto=document.getElementById('contacto');
    var enContacto=false,videoSonando=false;
    var tapaBoton=false;
    function syncFlo(){flo.classList.toggle('away',enContacto||videoSonando||tapaBoton);}
    /* H-DET: tampoco tapa ningún control de menos de 120 px de alto (los pósteres y portadas no lo esconden) */
    function revisaTapa(){tapaBoton=typeof window.univiaTapaControl==='function'&&window.univiaTapaControl(flo);syncFlo();}
    var tapaPend=false;function pideTapa(){if(tapaPend)return;tapaPend=true;requestAnimationFrame(function(){tapaPend=false;revisaTapa();});}
    window.addEventListener('scroll',pideTapa,{passive:true});window.addEventListener('resize',pideTapa);window.addEventListener('load',pideTapa);
    /* También cuando algo cambia el alto sin desplazar: menú (con clic o teclado), preguntas que se abren, botones de pago */
    document.addEventListener('click',pideTapa);document.addEventListener('toggle',pideTapa,true);document.addEventListener('transitionend',pideTapa);document.addEventListener('keyup',pideTapa);
    if('ResizeObserver' in window)new ResizeObserver(pideTapa).observe(document.body);revisaTapa();
    if('IntersectionObserver' in window){
      new IntersectionObserver(function(es){es.forEach(function(en){enContacto=en.isIntersecting;syncFlo();});},{threshold:0.05}).observe(contacto);
    }

    /* ===== Videos: botón de reproducir y uno a la vez ===== */
    var vids=[].slice.call(document.querySelectorAll('.vid video'));
    document.querySelectorAll('.vid').forEach(function(fig){
      var v=fig.querySelector('video'),b=fig.querySelector('.play');
      b.addEventListener('click',function(){v.controls=true;fig.classList.add('playing');var p=v.play();if(p&&p.catch)p.catch(function(){});});
      v.addEventListener('play',function(){v.controls=true;fig.classList.add('playing');vids.forEach(function(o){if(o!==v&&!o.paused)o.pause();});});
      v.addEventListener('ended',function(){v.controls=false;v.currentTime=0;fig.classList.remove('playing');});
      v.addEventListener('playing',function(){videoSonando=true;syncFlo();});
      ['pause','ended'].forEach(function(ev){v.addEventListener(ev,function(){videoSonando=vids.some(function(o){return !o.paused&&!o.ended;});syncFlo();});});
    });

    /* ===== Contacto ===== */
    var waBase='https://wa.me/'+CONTACTO.whatsapp;
    window.univiaWaBase=waBase; /* H-66: agenda.js arma el enlace del aviso sin repetir el número */
    var saludo='Hola, quiero conocer más sobre Univia Tech y agendar una demo.';
    document.querySelectorAll('.js-wa').forEach(function(a){a.href=waBase+'?text='+encodeURIComponent(saludo);});
    document.getElementById('wa-val').textContent=CONTACTO.whatsappVisible;
    document.getElementById('mail-val').textContent=CONTACTO.correo;
    document.getElementById('mail-link').href='mailto:'+CONTACTO.correo+'?subject='+encodeURIComponent('Quiero una demo de Univia Tech');
    document.getElementById('foot-contact').textContent=CONTACTO.whatsappVisible+' · '+CONTACTO.correo;

    var toast=document.getElementById('toast'),tt;
    function aviso(t){toast.textContent=t;toast.hidden=false;clearTimeout(tt);tt=setTimeout(function(){toast.hidden=true;},2600);}
    function copiar(txt,ok){
      function fallback(){aviso('Selecciona el texto y cópialo con Ctrl+C o Cmd+C');}
      try{navigator.clipboard.writeText(txt).then(function(){aviso(ok);},fallback);}catch(e){fallback();}
    }
    document.querySelectorAll('[data-copy]').forEach(function(b){
      b.addEventListener('click',function(){
        if(b.dataset.copy==='wa')copiar(CONTACTO.whatsappVisible,'Número copiado');
        else copiar(CONTACTO.correo,'Correo copiado');
      });
    });

    /* Formulario: arma el mensaje y abre WhatsApp, o solo lo envía al CRM (CTO-03) */
    document.querySelectorAll('[data-bolsa]').forEach(function(b){b.addEventListener('click',function(){
      var s=document.getElementById('f-plan'),x='Horas adicionales',m=document.getElementById('f-msg');
      if(![].some.call(s.options,function(o){return o.value===x;}))s.add(new Option(x));
      s.value=x;if(!m.value.trim())m.value='Me interesa: '+b.dataset.bolsa+'.';
    });});
    var form=document.getElementById('lead'),via='wa',cargada=Date.now();
    var ORIGEN='';
    try{
      var qs=new URLSearchParams(location.search),utm=['utm_source','utm_medium','utm_campaign','utm_term','c','gclid'].map(function(k){return qs.get(k)?k.replace('utm_','')+'='+qs.get(k).slice(0,120):'';}).filter(Boolean).join(' · ');
      if(utm)sessionStorage.setItem('univia-origen',utm);
      if(!sessionStorage.getItem('univia-entrada'))sessionStorage.setItem('univia-entrada',location.pathname);
      var entrada=sessionStorage.getItem('univia-entrada')||'';
      ORIGEN=(location.pathname.split('/').filter(Boolean).pop()||'inicio')+(sessionStorage.getItem('univia-origen')?' · '+sessionStorage.getItem('univia-origen'):'')+(entrada&&entrada!==location.pathname?' · entrada='+entrada:'');
    }catch(e){}
    /* Modo prueba: ?prueba=1 (dura la sesión; ?prueba=0 lo quita). No abre WhatsApp y el lead llega al CRM marcado como PRUEBA. */
    var PRUEBA=false;
    try{
      var qp=new URLSearchParams(location.search).get('prueba');
      if(qp==='1')sessionStorage.setItem('univia-prueba','1');
      if(qp==='0')sessionStorage.removeItem('univia-prueba');
      PRUEBA=sessionStorage.getItem('univia-prueba')==='1';
    }catch(e){}
    if(PRUEBA){
      ORIGEN='PRUEBA · '+ORIGEN;
      var avisoPrueba=document.createElement('div');
      avisoPrueba.setAttribute('role','status');
      avisoPrueba.textContent='Modo prueba: el formulario no abre WhatsApp y el lead llega al CRM marcado como PRUEBA. Para salir: ?prueba=0';
      avisoPrueba.style.cssText='position:fixed;left:12px;bottom:12px;z-index:99;max-width:min(380px,calc(100vw - 24px));background:#a1281f;color:#fff;padding:10px 14px;border-radius:12px;font:500 .85rem/1.4 system-ui,sans-serif';
      document.body.appendChild(avisoPrueba);
    }
    form.querySelectorAll('button[type=submit]').forEach(function(b){b.addEventListener('click',function(){via=b.dataset.via;});});
    var KEY='univia-borrador';
    try{var guardado=JSON.parse(localStorage.getItem(KEY)||'{}');Object.keys(guardado).forEach(function(k){if(form.elements[k])form.elements[k].value=guardado[k];});}catch(e){}
    form.addEventListener('input',function(){
      try{var d={};['nombre','empresa','telefono','correo','ciudad','plan','mensaje'].forEach(function(k){d[k]=form.elements[k].value;});localStorage.setItem(KEY,JSON.stringify(d));}catch(e){}
    });

    function validar(){
      var ok=true,fallos=0;
      /* H-94: aria-invalid y aria-describedby (solo mientras haya mensaje, nunca hacia un .err vacío) */
      function marca(id,msg){
        var c=document.getElementById(id),f=c.closest('.field'),e=f.querySelector('.err');
        f.classList.toggle('bad',!!msg);e.textContent=msg||'';
        if(msg){c.setAttribute('aria-invalid','true');c.setAttribute('aria-describedby',e.id);ok=false;fallos++;}
        else{c.removeAttribute('aria-invalid');c.removeAttribute('aria-describedby');}
      }
      var v=function(id){return document.getElementById(id).value.trim();};
      marca('f-nombre',v('f-nombre')?'':'Escribe tu nombre');
      marca('f-empresa',v('f-empresa')?'':'Escribe el nombre de tu empresa');
      var tel=v('f-tel').replace(/[\s\-()]/g,'');
      marca('f-tel',/^\+?\d{9,13}$/.test(tel)?'':'Escribe un número de 9 a 13 dígitos');
      marca('f-correo',/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v('f-correo'))?'':'Revisa el correo: falta la @ o el dominio');
      marca('f-consent',document.getElementById('f-consent').checked?'':'Necesitamos tu autorización para poder atenderte');
      /* H-94: la región viva se vacía y se reescribe en el siguiente ciclo, para que el lector vuelva a anunciarla aunque el texto sea el mismo */
      var aviso=document.getElementById('f-aviso');
      if(aviso){aviso.textContent='';if(fallos){var txt=fallos===1?'Hay 1 campo por corregir.':'Hay '+fallos+' campos por corregir.';setTimeout(function(){aviso.textContent=txt;},50);}}
      return ok;
    }
    // Resultado del envío al CRM (lead.js responde con univia:lead-resultado).
    // CTO-06: si el ERP rechaza la cita (el horario se ocupó entre que lo eligió y envió), el lead se reenvía sin
    // reserva para no perderlo, se avisa y el calendario vuelve a pedir horarios.
    // CTO-03: con "Solo enviar solicitud" la confirmación (o el respaldo si falla) se muestra al llegar la respuesta.
    var ultimoLead=null,espera=null;
    var txtRes=function(){return document.getElementById('result-text');};
    var botones=function(on){form.querySelectorAll('button[type=submit]').forEach(function(b){b.disabled=!on;});};
    document.addEventListener('univia:lead-resultado',function(e){
      var r=e.detail||{},d=ultimoLead;
      if(d&&d.cita&&!r.ok&&/horario/i.test(r.error||'')){
        var sinCita={};for(var k in d)sinCita[k]=d[k];sinCita.cita='';ultimoLead=sinCita;
        if(espera)espera.ocupado=true;
        if(window.UniviaLeads)window.UniviaLeads.enviar(sinCita).then(function(r2){document.dispatchEvent(new CustomEvent('univia:lead-resultado',{detail:r2}));});
        txtRes().textContent='Ese horario se acaba de ocupar. Guardamos tu solicitud y te contactamos para coordinar otra hora.';
        if(window.__agenda&&window.__agenda.recargar)window.__agenda.recargar();
        return;
      }
      // H-37: la cita quedó reservada en el ERP → conversión «demo agendada» (seguimiento.js decide si puede medirla)
      if(r.ok&&d&&d.cita){try{document.dispatchEvent(new CustomEvent('univia:cita',{detail:{plan:d.plan}}));}catch(x){}}
      if(espera){terminarFormulario(r);return;}
      if(d&&d.cita&&r.ok&&PRUEBA)txtRes().textContent+=' Horario reservado en el ERP.';
    });
    function terminarFormulario(r){
      var e=espera;espera=null;clearTimeout(e.reloj);botones(true);
      var res=document.getElementById('result');res.hidden=false;
      var reserva=e.cita&&e.cita.reserva&&!e.ocupado;
      if(r.ok){
        res.classList.remove('falla');
        document.getElementById('result-msg').hidden=true;document.getElementById('result-acciones').hidden=true;
        try{localStorage.removeItem(KEY);}catch(x){}
        if(e.ocupado)return; // ya se dijo que el horario se ocupó y que lo coordinamos
        txtRes().textContent='Listo, '+e.nombre+': recibimos tu solicitud '+e.codigo+'. '+(reserva
          ? 'Tu demo quedó reservada para el '+e.cita.texto+'. Te enviamos la confirmación a '+e.correo+'.'
          : 'Te escribimos por WhatsApp o correo para coordinar tu demo. Te enviamos una confirmación a '+e.correo+'.')
          +(PRUEBA?' (Modo prueba: el lead llegó al CRM marcado como PRUEBA.)':'');
        return;
      }
      // Respaldo: el CRM no respondió o rechazó el envío. El mensaje queda listo para WhatsApp o para copiar.
      res.classList.add('falla');
      // Mensaje del CRM pensado para el visitante (p. ej. celular inválido): se muestra para que lo corrija. Los errores
      // técnicos (red, CORS, sin respuesta) no se muestran.
      var delCrm=r.error&&!/^(sin respuesta|TypeError|Error \d|lead\.js|SyntaxError|AbortError)/.test(r.error);
      txtRes().textContent=delCrm
        ? 'No pudimos enviar tu solicitud: '+r.error+' Corrígelo y vuelve a enviarla, o escríbenos por WhatsApp con este mensaje.'
        : 'No pudimos enviar tu solicitud. Escríbenos por WhatsApp con este mensaje o cópialo y envíalo a '+CONTACTO.correo+'.';
      document.getElementById('result-msg').hidden=false;document.getElementById('result-acciones').hidden=false;
      var wa=document.getElementById('result-wa');wa.hidden=false;wa.href=waBase+'?text='+encodeURIComponent(e.msg);
    }
    // CTO-04: código corto para encontrar el lead desde el chat. Se genera aquí (no se espera al CRM: abrir WhatsApp
    // después de una espera hace que el navegador bloquee la ventana). Sin 0/O ni 1/I/L para dictarlo sin confusión.
    function nuevoCodigo(){
      var abc='23456789ABCDEFGHJKMNPQRSTUVWXYZ',n=new Uint32Array(4),s='';
      try{crypto.getRandomValues(n);}catch(x){for(var i=0;i<4;i++)n[i]=Math.floor(Math.random()*1e9);}
      for(var j=0;j<4;j++)s+=abc[n[j]%abc.length];
      return 'UT-'+s;
    }
    form.addEventListener('submit',function(e){
      e.preventDefault();
      if(espera)return; // ya hay un envío esperando respuesta
      if(!validar()){var bad=form.querySelector('.bad input, .bad select');if(bad)bad.focus();return;}
      if(form.elements.sitio_web.value||Date.now()-cargada<3000){txtRes().textContent='Recibimos tu solicitud.';document.getElementById('result').hidden=false;document.getElementById('result').classList.remove('falla');document.getElementById('result-msg').hidden=true;document.getElementById('result-acciones').hidden=true;document.getElementById('copy-msg').onclick=null;return;}
      var g=function(k){return form.elements[k].value.trim();};
      var cita=window.__agenda?window.__agenda.valor():null;
      var codigo=nuevoCodigo();
      var lineas=['Hola, quiero agendar una demo de Univia Tech.','Solicitud '+codigo,'',(cita&&cita.reserva?'Demo reservada en el calendario: ':'Fecha que prefiero: ')+(cita?cita.texto:'Quiero coordinarla con ustedes'),'Nombre: '+g('nombre'),'Empresa: '+g('empresa'),'Celular: '+g('telefono'),'Correo: '+g('correo')];
      if(g('ciudad'))lineas.push('Ciudad: '+g('ciudad'));
      lineas.push('Plan de interés: '+g('plan'));
      if(g('mensaje'))lineas.push('','Lo que quiero resolver: '+g('mensaje'));
      var msg=lineas.join('\n');
      var res=document.getElementById('result');
      res.classList.remove('falla');
      document.getElementById('result-msg').textContent=msg;
      document.getElementById('copy-msg').onclick=function(){copiar(msg,'Mensaje copiado');};
      document.getElementById('result-wa').hidden=true;
      // CTO-06: con horario del ERP va `cita` (se reserva); fecha_demo queda como texto para el lead.
      ultimoLead={codigo:codigo,fecha_demo:cita?cita.valor:'',cita:cita&&cita.reserva?cita.valor:'',consentimiento:new Date().toISOString(),origen:ORIGEN,via:via,plan:g('plan'),nombre:g('nombre'),empresa:g('empresa'),telefono:g('telefono'),correo:g('correo'),ciudad:g('ciudad'),mensaje:(PRUEBA?'[PRUEBA] ':'')+g('mensaje')};
      if(via==='formulario'){
        // CTO-03: solo al CRM. Sin lead.js (bloqueado o caído) o sin respuesta en 12 s, se ofrece el respaldo.
        espera={nombre:g('nombre').split(' ')[0],correo:g('correo'),cita:cita,msg:msg,ocupado:false,codigo:codigo};
        espera.reloj=setTimeout(function(){if(espera)terminarFormulario({ok:false,error:'sin respuesta'});},12000);
        botones(false);
        txtRes().textContent='Enviando tu solicitud…';
        document.getElementById('result-msg').hidden=true;document.getElementById('result-acciones').hidden=true;
        res.hidden=false;
        if(!window.UniviaLeads){terminarFormulario({ok:false,error:'sin respuesta'});return;}
        try{document.dispatchEvent(new CustomEvent('univia:lead',{detail:ultimoLead}));}catch(x){terminarFormulario({ok:false,error:'sin respuesta'});}
        return;
      }
      var url=waBase+'?text='+encodeURIComponent(msg);
      txtRes().textContent=PRUEBA
        ? 'Modo prueba: no se abrió WhatsApp. El lead se envió al CRM marcado como PRUEBA.'
        : 'Abrimos WhatsApp con tu mensaje listo. Solo falta que lo envíes desde ahí. Si no se abrió, copia el mensaje y escríbenos al '+CONTACTO.whatsappVisible+'.';
      document.getElementById('result-msg').hidden=false;document.getElementById('result-acciones').hidden=false;
      res.hidden=false;
      try{document.dispatchEvent(new CustomEvent('univia:lead',{detail:ultimoLead}));}catch(x){}
      /* #91: abre WhatsApp con un solo enlace; window.open con 'noopener' siempre devuelve null y abría una segunda pestaña */
      if(!PRUEBA){var a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener';document.body.appendChild(a);a.click();a.remove();}
    });

    /* Preguntas del inicio (revisión de diseño 2026-12-01, univia-landing#62): en el celular se ven las primeras
       `data-resumen` preguntas y «Ver todas las preguntas» muestra el resto. En escritorio se ven todas (lo decide el CSS). */
    var faqList=document.querySelector('.faq-list[data-resumen]'),faqTodas=document.querySelector('.faq-todas');
    if(faqList&&faqTodas){
      var nVisibles=+faqList.dataset.resumen||5,todas=faqList.querySelectorAll('details'),total=todas.length;
      [].slice.call(todas).forEach(function(d,i){if(i>=nVisibles)d.classList.add('faq-extra');});
      [].slice.call(faqList.querySelectorAll('.faq-group')).forEach(function(g){if(!g.querySelector('details:not(.faq-extra)'))g.classList.add('faq-extra');});
      faqList.classList.add('resumida');
      faqTodas.textContent='Ver todas las preguntas ('+total+')';faqTodas.hidden=false;
      faqTodas.addEventListener('click',function(){
        faqList.classList.remove('resumida');faqTodas.hidden=true;
        var sig=faqList.querySelector('.faq-extra details summary');if(sig)sig.focus();
      });
    }
  }catch(e){show(e.message);}
})();
