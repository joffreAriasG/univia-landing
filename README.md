# Univia Tech · sitio

Sitio comercial de Univia Tech, publicado con GitHub Pages en https://landing.univiatech.com (copia de prueba, `noindex`).
Los leads del formulario van al CRM de QA (canal `landing-univia`) con `lead.js` de `qa.univiatech.com`.

**Desde 2026-11-16 este repositorio es la fuente principal del sitio.** Antes se copiaba desde artefactos de claude.ai
con `sincronizar_landing.py`. Ese script ya no publica aquí: si los artefactos originales cambian, solo avisa, y
lo que se quiera incorporar se trae a mano en una rama.

## Repositorio público

Este repositorio es **público** (decisión 2026-11-16): GitHub Pages lo publica gratis y su contenido es el mismo
sitio que cualquiera ve en el navegador. Por eso aquí **no va**:

- credenciales, tokens, llaves ni archivos `.env`;
- lógica de negocio, integraciones o datos de clientes (eso vive en `app_univia_plataforma` y el ERP);
- leads, exportaciones del CRM ni documentos internos.

Los IDs de analítica (`seguimiento.js`) y la URL del ERP (`data-erp`) sí pueden estar: son públicos por naturaleza.
Para commits, usa el correo noreply de GitHub en vez del personal.

## Estructura

| Ruta | Qué es |
|---|---|
| `index.html` | Inicio |
| `plataforma/`, `planes/` | Páginas comerciales |
| `nosotros/` | Por qué existimos, misión, propósito, valores y cómo trabajamos (H-NOS) |
| `politica-de-datos/` | Política de protección de datos |
| `blog/` | Índice del blog y 7 artículos (`blog/<artículo>/`) |
| `assets/css/` | `landing.css` (inicio, plataforma, planes), `blog.css` + `articulo.css` / `blog-indice.css`, `politica.css` |
| `assets/js/` | `agenda.js` (calendario de la demo), `landing.js` (planes, menú, videos, formulario), `origen.js` (guarda al llegar la campaña, las UTM y la página de entrada en sessionStorage, en las 13 páginas), `articulo.js`, `blog.js` |
| `media/` | Videos, portadas y logo (`logo-mask.png`, usado por todos los CSS) |
| `scripts/verificar_sitio.py` | Revisión antes de publicar (también corre en cada PR) |
| `scripts/sincronizar_contacto.py` | Copia el número de WhatsApp y el correo de `CONTACTO` a las páginas (H-106, H-122) |
| `scripts/sincronizar_planes.py` | Escribe en inicio y planes las tarjetas y la tabla desde `PLANES`, para que se vean sin JavaScript; correrlo tras cambiar `PLANES` (H-156) |
| `scripts/fechas_paginas.py` | Fechas del sitemap: si cambias el contenido de una página, actualiza su fecha (`og:updated_time`, o `dateModified` en los artículos) y corre `python scripts/fechas_paginas.py --actualizar` (H-152) |
| `scripts/exportar_portadas.py` | Exporta a WebP las portadas de los artículos desde sus SVG (las rutas van por argumento) (H-167) |
| `scripts/bajar_imagen.py` | En la CI, baja la imagen de Playwright con tope y reintentos (H-112) |

Cada página es un `index.html` con su contenido y sus datos estructurados (JSON-LD); estilos y scripts comunes
viven en `assets/`, así que una funcionalidad nueva se programa una sola vez. Las rutas son relativas
(`../assets/...`), por eso el sitio también funciona abierto desde una carpeta local o en otro hosting.

Datos de contacto y planes: al inicio de `assets/js/landing.js` (`CONTACTO`, `PLANES`).

**Cambiar el número de WhatsApp (H-106):** nada se edita a mano en el HTML.
1. Cambia `CONTACTO` (`whatsapp` y `whatsappVisible`) en `assets/js/landing.js` (y `NUMERO_OFICIAL` en `tests/estaticas/sitio.py`).
2. Sube el `?v=` de `landing.js` en las 4 páginas que lo cargan: inicio, planes, plataforma y nosotros.
3. Corre `python scripts/sincronizar_contacto.py`: reescribe las 47 copias del número en 13 páginas (inicio, planes, nosotros,
   plataforma, blog y política de datos): 27 enlaces `wa.me`, 18 teléfonos a la vista y 2 `telephone` del JSON-LD.
   `--comprobar` solo revisa (sale con 1 si algo no coincide). Si lo olvidas, la CI queda en rojo.

Inicio, planes, plataforma y nosotros traen el enlace y el contacto escritos en el HTML para funcionar sin JavaScript (H-108).
El saludo de esos enlaces es el `saludo` de `landing.js`: si cambia, cámbialo también en el HTML (la prueba lo vigila).

**Cambiar el correo de contacto (H-122):** igual que el número, nada se edita a mano en el HTML.
1. Cambia `CONTACTO.correo` en `assets/js/landing.js`.
2. Sube el `?v=` de `landing.js` en inicio, planes, plataforma y nosotros.
3. Corre `python scripts/sincronizar_contacto.py`: reescribe las 29 copias del correo en las 13 páginas (texto y
   `mailto:` de los pies y de la política de datos, `email` del JSON-LD, texto del `FAQPage` y la tarjeta Correo de
   inicio, planes y plataforma con su `mailto:` y asunto). `--comprobar` solo revisa; si olvidas el paso 3 la CI
   queda en rojo (`tests/estaticas/test_correo.py`).

Horarios y feriados de la demo: al inicio de `assets/js/agenda.js` (`HORAS`, `DIAS`, `BLOQUEADOS`).

## Cookies y medición

`seguimiento.js` (raíz, lo cargan las 13 páginas) muestra el aviso de cookies, agrega el enlace "Cookies" al pie y
carga Google Analytics 4, Tag Manager, Pixel de Meta y LinkedIn Insight **solo si la persona acepta**, como dice la
política de datos. Los IDs van al inicio del archivo (`SEGUIMIENTO`); mientras estén vacíos no se carga nada ni
aparece el aviso. Mide el envío del formulario (`generate_lead` / `Lead`) y los clics a WhatsApp (`contact`), sin
datos personales y nunca en modo prueba.

## Probar el formulario

El formulario tiene dos botones: **Enviar por WhatsApp** (abre el chat con el mensaje listo y además manda el lead
al CRM) y **Solo enviar solicitud** (CTO-03: solo al CRM; espera su respuesta y confirma, o si el CRM no responde en
12 s ofrece WhatsApp o copiar el mensaje). El correo de contacto sigue en la tarjeta de contacto.

El WhatsApp del formulario es el real. Para probar sin escribirle, abre el sitio con
`?prueba=1` (ej. https://landing.univiatech.com/?prueba=1): aparece un aviso rojo, el formulario no abre
WhatsApp y el lead llega al CRM con origen `PRUEBA · …` y el mensaje con `[PRUEBA]`.
Dura toda la sesión del navegador; `?prueba=0` lo quita. Los botones sueltos de WhatsApp siguen abriendo el chat real
(no envían nada solos).

## Calendario de la demo

`assets/js/agenda.js` pide los horarios libres al ERP del canal (la agenda propia de la plataforma en QA: horarios,
agentes, feriados y lo ya reservado). Al enviar, el horario queda reservado como cita del lead (documento «Cita de
Agenda», no `Appointment` de ERPNext); si se ocupó justo antes, el lead
se guarda igual sin reserva y el visitante lo ve. Si el ERP no responde en 3,5 s, el calendario usa los horarios y
feriados fijos de `agenda.js` (solo preferencia, como antes). En modo prueba la reserva es real: borrarla en QA.

Todos los scripts llevan versión en la URL (`?v=AAAA-MM-DD`): GitHub Pages guarda los JS 10 minutos y QA sirve `lead.js`
con caché de un año, así que sin versión un navegador puede juntar el HTML nuevo con un JS viejo. Cuando cambie un
script (o `lead.js` en la plataforma), subir la versión en todas las páginas que lo cargan.

**Código de solicitud (CTO-04):** cada envío genera `UT-XXXX` en el navegador; va en el mensaje de WhatsApp
("Solicitud UT-XXXX"), en el lead del CRM (campo *Código de solicitud*) y en los correos de confirmación.

## Dos sitios desde este repo (WEB-01)

| Sitio | Hosting | Leads a | Quién lo ve |
|---|---|---|---|
| https://landing.univiatech.com | GitHub Pages, el repo tal cual | QA (`qa.univiatech.com`) | público, `noindex` (pruebas) |
| https://univiatech.com y www | Cloudflare Pages, `dist/` | producción (`erp.univiatech.com`) | solo los correos autorizados en Cloudflare Access, hasta el lanzamiento |

`scripts/build_produccion.py` arma `dist/`: el ERP de QA pasa a ser el de producción y `landing.univiatech.com` pasa
a `univiatech.com` (canonical, og y datos estructurados) en las 13 páginas. Falla si queda alguna referencia de prueba.
En Cloudflare Pages: comando `python3 scripts/build_produccion.py`, carpeta de salida `dist`. Cada push a `main` publica
los dos.

### Lanzamiento de univiatech.com (#15)

Con la variable de entorno **`LANZAMIENTO=1`** en Cloudflare Pages (Settings → Variables and secrets, entorno
Production), el build quita el `noindex` y genera `robots.txt` y `sitemap.xml`. Sin ella, el sitio sigue sin indexarse.

Pasos, en orden:
1. Política de datos completa (#1: razón social, RUC y domicilio legal).
2. En erp: cuenta de correo de salida (ENV-02) para las confirmaciones; agenda de la plataforma (citas en «Cita de
   Agenda», no en `Appointment` de ERPNext) si se quiere reservar desde el calendario (si no, el calendario usa los
   horarios fijos de `agenda.js`). La reserva completa se probó en QA el 2026-12-24 (lead, cita, horario y correos).
   **Por revisar en erp, sin confirmar todavía:** que la agenda esté activa para el canal del sitio (servicio de demo,
   agente, horarios y feriados) y que el correo de confirmación salga a nombre de Univia Tech; en QA sale con el nombre
   de la empresa de pruebas y el pie «Sent via ERPNext».
3. Opcional: IDs de analítica en `seguimiento.js`.
4. Cloudflare Pages: `LANZAMIENTO=1` y volver a desplegar (Deployments → Retry deployment).
5. Cloudflare Zero Trust: quitar la aplicación de Access "Landing univiatech (privada)" (univiatech.com y www).
6. Comprobar desde una ventana privada: carga sin login, `robots.txt`, `sitemap.xml`, un lead de prueba con
   `?prueba=1` llega a erp.

landing.univiatech.com sigue como copia de pruebas (`noindex`, leads a QA).

## Cómo hacer un cambio

1. Crea una rama desde `main`: `git switch -c mi-cambio`.
2. Prueba en local: `python -m http.server 8000` y abre http://localhost:8000.
3. Revisa: `python scripts/verificar_sitio.py` (debe terminar con `0 errores`).
4. Abre un pull request hacia `main`. GitHub Actions corre el mismo verificador (`.github/workflows/verificar.yml`)
   y marca el PR en rojo si hay errores. Al unirlo, GitHub Pages publica en 1-2 minutos.

## Pendientes conocidos

- `politica-de-datos/`: tiene 2 textos `[Completar: …]` (razón social y RUC, domicilio legal) visibles en la página.
