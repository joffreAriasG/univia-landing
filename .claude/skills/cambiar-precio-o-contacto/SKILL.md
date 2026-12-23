---
name: cambiar-precio-o-contacto
description: Cambia en el sitio de Univia Tech un precio, descuento, activación, horas, bolsa de horas o un dato de contacto (WhatsApp o correo) siguiendo el método 30X con sus paradas, la fuente única de landing.js y el script de sincronización del contacto (número y correo). Úsala cuando pidan "cambia el precio de Smart", "sube la activación", "baja el descuento anual", "cambia la bolsa de 10 horas", "cambia el número de WhatsApp", "cambia el correo de contacto" o "actualiza los precios con la presentación nueva". No aplica a solo comparar la web con Comercial (eso es revisar-oferta) ni a módulos o textos sin cifras (prueba-roja-primero).
---

# Cambiar un precio o un contacto

Un precio o un contacto está escrito en varias partes del sitio y en las pruebas. Esta skill los cambia todos, con
las paradas de 30X. Este repo es público: los valores nuevos solo van en el sitio y en las pruebas, nunca en esta
skill ni en documentos del repo.

## 0. Antes de empezar
1. Usa la skill `revisar-contra-prd`. Si no es «Dentro del alcance», para ahí.
2. Confirma el valor nuevo **exacto** y de dónde sale (presentación, decisión de Joffre). Si dudas que la web y
   Comercial coincidan, corre antes `revisar-oferta`.
3. Rama nueva desde `origin/main` en su propio worktree.

## 1. Método 30X (igual que `prueba-roja-primero`)
1. **Historia:** el `scrum-master` escribe `specs/spec/historias/H-<issue>-*.md` en el repo privado. Si no hay
   issue, propón uno (título y cuerpo) en la parada 1; se crea con el sí de Joffre. Si el cambio se ve (una cifra
   más larga, otra nota), el `disenador` lo revisa a 375 y 1440 px **antes** de la parada 1.
2. **PARADA 1 con Joffre:** valor anterior → nuevo, dónde aparece (lista de la sección 2), criterios y cómo se
   prueban. Detente hasta el sí.
3. **Prueba roja:** el `dev` cambia primero las pruebas al valor nuevo (sección 3) y muestra el fallo.
4. **PARADA 2:** ruta, código y líneas del fallo. Detente hasta el sí.
5. **Verde:** el `dev` cambia el sitio (sección 2). La prueba aprobada no cambia.
6. **Revisión:** `disenador` después (si se ve), `revisor` (RN-1, RN-2, RN-8, RN-9, RN-11, RN-12) y `qa`
   (APROBADA / RECHAZADA, 375 y 1440 px).
7. **PR** con `Refs #N` o `Closes #N`, «Verificar sitio» (CI) en verde.

## 2. Dónde se cambia (lo técnico)

**Precios, activación, horas, descuento, bolsas**
- `assets/js/landing.js`: `PLANES` es la **fuente única** (RN-1, ADR 0003); `BOLSAS` (horas adicionales) e
  `implementacion` van al lado. Tarjetas, tabla y selector anual se pintan desde ahí.
- Tras cambiar `PLANES` o `implementacion`: `python scripts/sincronizar_planes.py` reescribe las tarjetas (inicio y
  planes) y la tabla comparativa escritas en el HTML (H-156; nada de eso se edita a mano). `--comprobar` solo revisa
  (sale con 1 y nombra las páginas con desfase); `--raiz <carpeta>` para otra copia del sitio. Sale con 2, sin
  escribir, si no puede leer `landing.js` o las páginas.
- Copias escritas a mano que se prueban contra `PLANES` / `BOLSAS`. Búscalas con `grep -rn` en `*.html`, **blog
  incluido**, de cada forma del valor anterior: monto del sitio (`$1.234,56`), JSON-LD (`"price":"1234.56"`),
  descuento (`<n> %`) y horas (`<n> horas`). Suelen estar en `index.html` (preguntas frecuentes `#preguntas`,
  `FAQPage` y `Offer` del JSON-LD, franja de oferta), `planes/index.html` (horas adicionales y totales, notas),
  `plataforma/index.html` y artículos de `blog/` que citan la cifra (también en su `FAQPage`). Todo monto lleva
  «+ IVA» en la misma frase (RN-8).

**Fechas (H-152), al final, con todo el HTML ya editado**
- Si cambió `PLANES`, `implementacion` o `BOLSAS`, o el `<main>` de una página: actualiza su fecha con el día de hoy
  (hora de Ecuador), `og:updated_time` en las páginas que no son artículos y `dateModified` en un artículo, y corre
  `python scripts/fechas_paginas.py --actualizar`. Sin eso falla `test_h152_sitemap_lastmod`, que nombra cada página
  que falte (un cambio de WhatsApp o correo toca casi todas). Si la página ya tenía la fecha de hoy, el script se
  niega: no cambies la fecha y pregunta a Joffre cómo registrar el segundo cambio del día.

**WhatsApp** (nada se edita a mano en el HTML)
1. `CONTACTO.whatsapp` y `CONTACTO.whatsappVisible` en `assets/js/landing.js` (el mismo número).
2. `NUMERO_OFICIAL` en `tests/estaticas/sitio.py` (esto es parte de la prueba roja).
3. `python scripts/sincronizar_contacto.py` reescribe todas las copias del número (enlaces `wa.me`, teléfonos a la
   vista y `telephone` del JSON-LD) en todas las páginas. `--comprobar` solo revisa (sale con 1 y lista página y
   número si hay desfase); `--raiz <carpeta>` para otra copia del sitio. Sale con 2 si `CONTACTO` no se puede leer.

**Correo** (nada se edita a mano en el HTML)
1. `CONTACTO.correo` en `assets/js/landing.js`.
2. `python scripts/sincronizar_contacto.py` reescribe las 26 copias del correo (texto y `mailto:` de pies y política
   de datos, `email` del JSON-LD, texto del `FAQPage` y la tarjeta Correo de inicio, planes y plataforma).
   `--comprobar` y `--raiz` funcionan igual que con el número; sale con 2 si `correo` falta o no tiene arroba.
- **Prueba roja:** `tests/estaticas/test_correo.py` y `test_sincronizar_contacto.py` ya vigilan todas las copias; con
  `CONTACTO.correo` cambiado y sin correr el script quedan en rojo nombrando cada página.

**Siempre que cambie `landing.js` o `landing.css`**
- Sube el `?v=` de `landing.js` (y de `landing.css`, si cambió) en las **3 páginas que los cargan**: `index.html`,
  `planes/index.html` y `plataforma/index.html`. Formato `?v=AAAA-MM-DD` + letra; las tres con el mismo valor.

## 3. Pruebas
- Las pruebas guardan valores esperados (por ejemplo `tests/estaticas/test_activacion.py`, `test_precios.py`,
  `test_implementacion_cero.py`, `tests/estaticas/sitio.py`). Búscalos con `grep -rn` del valor anterior en
  `tests/`: cambiarlos es la **prueba roja** (paso 3) y se aprueba en la parada 2.
- Python del sitio: `../univia-landing/.venv/Scripts/python` (en el clon principal, `.venv/Scripts/python`).
- Estáticas (≈ 3 min): `PYTHONUTF8=1 ../univia-landing/.venv/Scripts/python -m unittest discover -s tests/estaticas -t .`
- Revisión del sitio: `python scripts/verificar_sitio.py` (0 errores).
- Contacto: `python scripts/sincronizar_contacto.py --comprobar` sale con 0.
- Planes escritos en el HTML: `python scripts/sincronizar_planes.py --comprobar` sale con 0.
- Navegador, solo lo afectado desde `origin/main`:
  `../univia-landing/.venv/Scripts/python scripts/pruebas_navegador.py --cambios` (`--listar` muestra los grupos).
  La CI corre todo.
- Lo que lleva `PYTHONUTF8=1`, `pruebas_navegador.py`, `sincronizar_contacto.py --comprobar` y
  `sincronizar_planes.py --comprobar` lo corre la sesión
  principal o el `dev`: el hook los bloquea al `qa` y al `revisor`. El `qa` usa
  `../univia-landing/.venv/Scripts/python -m unittest discover -s tests/estaticas -t .` y
  `../univia-landing/.venv/Scripts/python -m unittest discover -s tests/navegador -t .`.

## 4. Fuera del sitio (después del verde, antes del PR)
Los escribe la **sesión principal** (no hay subagente con ese carril).
- **md de Comercial:** actualiza `../univia-landing-specs/specs/fuentes/oferta-comercial.md` (la sección del plan o
  §4 Contacto, «Última revisión» y una fila en §8 «Historial»). Commit aparte en el repo privado, solo con el OK de
  Joffre.
- **Entregable para Comercial** (solo si Joffre lo pide): nuevo y fechado en `../entregables/`
  (`C:\Data\UniviaTech\entregables\`), `Univia_oferta_para_comercial_AAAA-MM-DD.md` (letra si ya hay uno de hoy).
  Parte del más reciente; **nunca sobrescribas** uno anterior. Arriba: «Qué cambió desde la versión del <fecha>».

## Reglas
- Respuestas a Joffre cortas y en español. Joffre aprueba las paradas; no se saltan por prisa (solo si lo pide en el
  mismo pedido: «sin paradas»).
- Los subagentes no hacen commit ni push: lo hace la sesión principal al recibir su informe.
- **Fusionar publica.** Un cambio de **precio** se fusiona siempre con OK de Joffre. Uno de **contacto** se fusiona
  sin preguntar solo si: paradas 1 y 2 aprobadas, `disenador` (si se ve), `revisor` y `qa` OK, y checks en verde
  (CLAUDE.md). Si falta algo, pide el OK de Joffre.
- Nunca un precio fuera de `PLANES` / `BOLSAS`, ni sin «+ IVA», ni con «válido hasta» (RN-9).
