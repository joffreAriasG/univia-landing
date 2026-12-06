---
name: nuevo-articulo
description: Escribe y publica un artículo nuevo en el blog del sitio de Univia Tech (blog/<slug>/index.html) con el redactor, el diseñador y las paradas del método 30X, a partir de un artículo existente, y deja índice del blog, enlaces, metadatos, JSON-LD y pruebas al día. Úsala cuando pidan "escribe un artículo del blog", "publica un artículo sobre X", "agrega una entrada al blog", "un post sobre facturación electrónica" o "nuevo artículo". No aplica a corregir un texto de un artículo que ya existe (eso es prueba-roja-primero o el redactor) ni a rediseñar el blog.
---

# Artículo nuevo del blog

Cada artículo es una página más del sitio: cambia el número de páginas que vigilan las pruebas y entra al índice del
blog. Este repo es público: el artículo solo dice lo que Univia vende (RN-2) y ninguna cifra de resultados sin caso
medido (RN-3). Nada de precios en el artículo si no hace falta; si aparece uno, sale de `PLANES` y lleva «+ IVA».

## 0. Antes de empezar
1. Busca en `blog/` un artículo del mismo tema o con un slug parecido (`ls blog/` y `grep -ril "<tema>" blog/`).
   Si existe, pregunta a Joffre: ¿artículo nuevo o corrección del existente? Una corrección va por
   `prueba-roja-primero`, no por esta skill.
2. `revisar-contra-prd` con el tema. Lee el PRD §7 (`../univia-landing-specs/specs/prd.md`; si no hay clon,
   `gh api repos/joffreAriasG/univia-landing-specs/contents/specs/prd.md -H "Accept: application/vnd.github.raw"`).
3. Rama nueva desde `origin/main` en su propio worktree.

## 1. Método 30X
1. **Texto:** el `redactor` escribe **solo la propuesta** en
   `../univia-landing-specs/specs/textos/articulo-<slug>-AAAA-MM-DD.md`. **No toca `blog/` hasta después de la
   parada 2**, aunque su carril lo permita. La propuesta trae: slug, categoría (`facturacion`, `sri`, `inventario`,
   `finanzas` o `digital`), título (H1), título corto (miga y `<title>`), `dek`, meta descripción (≤ 160
   caracteres), cuerpo con sus H2 (cada uno con `id`), 3 preguntas frecuentes, llamado del recuadro final, 3
   artículos para «Sigue leyendo» y las fuentes oficiales (SRI, ley) de cada dato normativo. **Sin cifras
   inventadas**: si un dato no tiene fuente, se quita o se marca para Joffre. Plazos y normas cambian: el artículo
   pide confirmarlos en la fuente oficial, como los existentes.
2. **Diseño:** el `disenador` revisa la propuesta (largo de título y `dek`, portada de texto `.cover`, tabla o nota
   si las hay, lugar en el índice y en `#del-blog`) y deja su nota en `specs/diseno/`.
3. **PARADA 1 con Joffre:** tema, slug, categoría, títulos, índice de H2, preguntas, enlaces internos, archivos que
   cambian (sección 2) y pruebas (sección 3). Pregunta también si el artículo pasa a destacado o entra a `#del-blog`.
   Detente hasta el sí.
4. **Prueba roja:** el `dev` sube los conteos (sección 3) y muestra el fallo («12 != 13»).
5. **PARADA 2:** ruta, código y líneas del fallo. Detente hasta el sí.
6. **Verde:** cada uno en su carril (`.claude/hooks/carriles.py`), con el texto aprobado tal cual:
   - `redactor`: `blog/<slug>/index.html` y la tarjeta en `blog/index.html`;
   - `dev`: `index.html` (`#del-blog`), el docstring de `scripts/sincronizar_contacto.py` y `tests/`;
   - sesión principal: `README.md`.
7. **Revisión:** `disenador` a 375 y 1440 px, `revisor` (RN-2, RN-3, RN-8, RN-5) y `qa` (APROBADA / RECHAZADA).
8. **PR** con `Refs #N`; «Verificar sitio» (CI) en verde.

## 2. Receta (archivos)
1. **Página:** copia `blog/<artículo de la misma categoría>/index.html` a `blog/<slug>/index.html` (slug en
   minúsculas, sin tildes, con guiones). Cambia los campos de [CAMPOS.md](CAMPOS.md); deja igual la cabecera, el
   pie, los `<script>` con su `?v=`, el `noindex`, `lead.js` y la estructura.
2. **Índice del blog** (`blog/index.html`): un `<li class="card post" data-cat="<categoría>">` nuevo en `#grid`,
   copiado de una tarjeta vecina: portada `.cover` con `<small>` = categoría y `<b>` = palabra corta (ATS, ERP…),
   `tag`, `<time>`, `h3` con enlace y un resumen de una línea. Si Joffre lo pidió, pasa a `article.featured` y el
   destacado anterior baja a `#grid`.
3. **Inicio** (`index.html`, `section#del-blog`, lista `.posts` de 3): solo si Joffre lo aprobó en la parada 1; se
   reemplaza uno, no se agrega un cuarto.
4. **Enlaces internos:** el artículo enlaza 1–2 artículos o páginas (`../../planes/`, `../../plataforma/`) con
   rutas relativas. Si Joffre quiere, uno o dos artículos existentes lo suman en «Sigue leyendo» (siguen siendo 3).
5. **Sitemap:** no se toca; `scripts/build_produccion.py` lo genera con cada `index.html` al lanzar.
6. **Imágenes:** no hay imagen por artículo; la portada es texto (`.cover`) y `og:image` / `image` usan la portada
   común. Una imagen nueva es un cambio de diseño aparte (disenador + Joffre).
7. **Documentación con conteos:** `README.md` (fila de `blog/`: «N artículos», y el paso 3 de «Cambiar el número
   de WhatsApp»: copias del número) y el docstring de `scripts/sincronizar_contacto.py` (paso 3). Las cifras de
   copias salen de la prueba de conteo de `test_sincronizar_contacto.py` (sección 3).

## 3. Pruebas
- **Conteos (prueba roja):** `tests/estaticas/test_base.py` (páginas), `test_carpetas_internas.py`
  (`PAGINAS_HOY`), `test_publicacion.py` (páginas del build, `<loc>` del sitemap y rutas),
  `test_pruebas_navegador.py` (páginas), `test_whatsapp.py` y `test_correcciones_top10.py` (páginas del blog),
  `test_sincronizar_contacto.py` (copias del número por tipo `[wa.me, a la vista, JSON-LD]` y el comentario de
  encima con el total: cada artículo suma 2 `wa.me` y 1 pie); en `tests/navegador/`: `test_pestana_nueva.py`
  (páginas), `test_whatsapp.py` y `test_whatsapp_blog.py` (páginas del blog). Confirma la lista antes de cambiar
  (puede haber crecido; los números son los de hoy):
  `grep -rnE "len\(.*\), (12|8)\b|PAGINAS_HOY =|count\(\"<loc>\"\)|\[23, 16, 2\]" tests/`
- **Lo que vigilan sobre el artículo:** `wa.me/` con el número de `CONTACTO` en `section.cta-band` y en `.wa-float`
  (`test_whatsapp`); montos con «+ IVA» y salidos de `PLANES` (`test_precios`); promesas, verticales y cifras
  (`test_promesas`, `test_correcciones_top10`); aviso de pestaña nueva en los enlaces de WhatsApp
  (`tests/navegador/test_pestana_nueva.py`); `lead.js` en la página (`test_publicacion`).
- **Comandos.** Python del sitio: `../univia-landing/.venv/Scripts/python` (en el clon principal,
  `.venv/Scripts/python`).
  - Estáticas (≈ 3 min): `PYTHONUTF8=1 ../univia-landing/.venv/Scripts/python -m unittest discover -s tests/estaticas -t .`
  - `python scripts/verificar_sitio.py` (enlaces, `canonical` igual a la ruta, 0 errores).
  - Navegador, solo lo afectado: `../univia-landing/.venv/Scripts/python scripts/pruebas_navegador.py --cambios`
    (un `blog/*` nuevo elige los módulos de artículos de la tabla `AFECTA`).
  - Lo que lleva `PYTHONUTF8=1`, `pruebas_navegador.py` y `sincronizar_contacto.py --comprobar` lo corre la sesión
    principal o el `dev`: el hook los bloquea al `qa` y al `revisor`. El `qa` usa
    `../univia-landing/.venv/Scripts/python -m unittest discover -s tests/estaticas -t .` y
    `../univia-landing/.venv/Scripts/python -m unittest discover -s tests/navegador -t .`.
- A mano (`qa`): el índice automático (`#toc`, sale de los `h2[id]`), «min de lectura», filtro por categoría del
  índice del blog y los botones de compartir, a 375 y 1440 px, sin errores en la consola.

## Reglas
- Respuestas a Joffre cortas y en español. Joffre aprueba las paradas; no se saltan por prisa.
- Los subagentes no hacen commit ni push: lo hace la sesión principal al recibir su informe.
- **Fusionar publica.** Se fusiona sin preguntar solo si: paradas aprobadas, `disenador`, `revisor` y `qa` OK y
  checks en verde (CLAUDE.md). Si falta algo, pide el OK de Joffre.
- Nada de datos de clientes, casos sin permiso ni testimonios inventados. El autor es «Equipo Univia Tech».
