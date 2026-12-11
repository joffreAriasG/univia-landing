---
name: revisar-oferta
description: Compara la oferta que publica el sitio de Univia Tech (planes, precios, activación, horas adicionales, módulos, usuarios, contacto, preguntas frecuentes) con el documento de oferta comercial del repo privado y, si Joffre la da, con la presentación de Comercial, y devuelve una tabla de diferencias y una propuesta sin cambiar nada. Úsala cuando pidan "revisa la oferta", "compara la web con la presentación", "compara con el md de comercial", "¿la web dice lo mismo que la presentación?", "llegó la presentación nueva de Comercial" o "prepara la oferta para Comercial". No cambia el sitio: para cambiar un precio o un contacto está la skill cambiar-precio-o-contacto.
---

# Revisar la oferta (sitio contra Comercial)

Solo lees y comparas. **No cambias el sitio, los tests ni el PRD.** Este repo es público: no copies aquí cifras,
módulos, la oferta ni partes del PRD; la tabla va en la respuesta y el entregable fuera del repo.

## Fuentes, en cada uso (léelas, no las recuerdes)
1. **PRD:** `../univia-landing-specs/specs/prd.md` §7 (RN-1, RN-2, RN-3, RN-8, RN-9, RN-11, RN-12) y §5. Si no hay
   clon: `gh api repos/joffreAriasG/univia-landing-specs/contents/specs/prd.md -H "Accept: application/vnd.github.raw"`.
   Si no puedes leerlo, dilo y no sigas.
2. **Oferta comercial:** `../univia-landing-specs/specs/fuentes/oferta-comercial.md` (o por `gh api`, misma ruta).
   Mira su «Fuente vigente», «Sitio comparado», §5 «Lo que no se publica», §6 «Decisiones de Joffre que difieren de la
   presentación» y §7 «Pendiente de corregir en la presentación».
3. **Presentación de Comercial** (solo si Joffre la da): PPTX con la skill `pptx`, PDF con la skill `pdf`. Si no
   puedes leerla sin instalar algo, **para** y pide permiso (qué, de dónde, cuánto pesa).
4. **Lo que publica el sitio**, en `origin/main` (o la rama que te digan; di cuál y su commit). Léelo con
   `git fetch origin` y `git show origin/main:<ruta>` (por ejemplo `git show origin/main:assets/js/landing.js`), no
   del worktree, que puede tener cambios sin publicar:
   - `assets/js/landing.js`: `PLANES` (fuente única, RN-1 / ADR 0003), `implementacion`, `BOLSAS`, `CONTACTO`.
   - `planes/index.html`: tarjetas, tabla comparativa, horas adicionales y sus condiciones, nota de la activación.
   - `index.html`: franja de oferta, tarjetas, preguntas frecuentes (`#preguntas`) y JSON-LD (`Offer`, `FAQPage`).
   - `plataforma/index.html`: módulos por plan y lo que dice de cada plan.
   - Lo que pinta `landing.js` no está en el HTML: lee las funciones que arman tarjetas y tabla, o mira la página en
     el navegador (puerto 8766). Si una cifra solo la ves en el navegador, dilo.

## Pasos
1. Di qué comparas: commit del sitio, fecha de «Última revisión» del md y nombre de la presentación (si hay).
2. Recorre por plan (Start, Smart, Next, One) y luego lo común: mensualidad, descuento anual, implementación,
   activación (valor, horas, capacitación), usuarios y empresas, módulos incluidos por plan (en One, también los
   módulos por industria), horas adicionales (valores, condiciones, usos), contacto, notas y asteriscos.
3. Para cada dato anota los tres lados: **sitio · md de Comercial · presentación**. Iguales en los tres: no van a la
   tabla (solo cuéntalos).
4. Clasifica cada diferencia:
   - **Web desactualizada:** el md o la presentación cambió y la web no.
   - **md desactualizado:** la web cambió (con historia aprobada) y el md no lo anotó.
   - **Decisión de Joffre:** ya está en §6 del md; no es error, sigue en «Pendiente de corregir en la presentación».
   - **No se publica (RN):** está en la presentación pero una RN lo impide. Aplica **RN-2** leyendo el PRD: solo se
     promete lo que se vende; los módulos por industria de One son una lista cerrada en el PRD y en el md (cítalos,
     no copies la lista): «y más», otras industrias y verticales no se publican, ni en One ni en otros planes.
     También RN-3 (cifras sin caso medido), RN-8 (+ IVA), RN-9 (sin vigencias), RN-11 (usuarios), RN-12
     (implementación).
   - **Duda:** no sabes cuál vale. No la resuelvas tú: pregunta. Ningún módulo se publica como futuro o por llegar:
     si el sitio, el md o la presentación muestran uno así, anótalo como Duda, no como un estado esperado.

## Salida (en la respuesta, corta y en español)

```
Revisión de la oferta: <N> diferencias · sitio <commit> · md <fecha> · presentación <nombre o «no dada»>
```

| # | Dato | Sitio | md Comercial | Presentación | Tipo | Propuesta |
|---|---|---|---|---|---|---|

Después:
- **Propuesta:** qué cambiaría en la web (cada cambio sería una historia con `cambiar-precio-o-contacto` o
  `prueba-roja-primero`), qué en el md (§2–§7 y una fila en §8 «Historial») y qué debe corregir Comercial.
- **Preguntas para Joffre:** solo las dudas.
- Cierra con: «¿Qué apruebas?». **Detente.** Nada cambia sin su sí.

## Entregable para Comercial (solo si Joffre lo pide o aprueba la propuesta)
- Vive **fuera de los dos repos**, en `../entregables/` (en la PC de Joffre: `C:\Data\UniviaTech\entregables\`).
- Nombre fechado **nuevo**: `Univia_oferta_para_comercial_AAAA-MM-DD.md`; si ya hay uno de hoy, agrega letra
  (`…_AAAA-MM-DDb.md`). **Nunca sobrescribas** uno anterior.
- Toma la estructura del entregable más reciente de esa carpeta (léelo) y arriba di «Qué cambió desde la versión del
  <fecha>». Escribe para Comercial: sin jerga técnica, sin nombres de archivos, sin RN numeradas.
- Si el md de specs también cambia, va en el repo privado en un commit aparte, con la fila de §8; el commit y el push
  los hace la sesión principal con el OK de Joffre.

## Reglas
- Si te llaman como subagente: no haces commit ni push; devuelves la tabla.
- Números tal como están en la fuente, con su formato; nunca redondees ni supongas.
- Si el md y la presentación no coinciden con la web y no hay decisión anotada, es **Duda**, no «error de Comercial».
