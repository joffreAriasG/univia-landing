---
name: prueba-roja-primero
description: Hace un issue, corrige un bug o implementa una regla (RN-x) del sitio de Univia Tech con dos paradas para que Joffre apruebe, primero la historia (plan) y después la prueba en rojo, antes de cambiar el sitio. La prueba aprobada no se cambia para que pase. Úsala cuando pidan "haz el issue #N", "LAND-N", "arregla", "corrige", "implementa la RN-x", "prueba roja", "prueba primero" o "TDD" sobre precios, WhatsApp, formulario, agenda, medición, cookies, build o cualquier comportamiento del sitio. No aplica a revisar el diseño o proponer textos (eso es del disenador y el redactor), a documentos, skills, configuración ni preguntas.
---

# Prueba roja primero (sitio)

Antes de cambiar el sitio, Joffre aprueba **qué** se va a probar y **la prueba que falla**. Así la prueba nace de la
RN y del escenario, no del cambio ya hecho. Es la «Vuelta» de la estación 6 de 30X, adaptada a un sitio estático con
su equipo (`.claude/agents/`) y los documentos en el repo privado `../univia-landing-specs` (ADR 0001).

## Fuentes, en cada uso
- El issue (`gh issue view N`): título y cuerpo.
- `../univia-landing-specs/specs/prd.md` §5 y §7, el glosario, los `.feature` de `specs/spec/escenarios/` y
  `specs/adr/`.
- La historia `specs/spec/historias/H-<issue>-*.md`, si ya existe.
- Si el cambio es visual o de texto: la propuesta aprobada en `specs/diseno/` o `specs/textos/`.

## Pasos

1. **Plan (historia).** Pide al subagente `scrum-master` la historia del issue (o que actualice la existente). Si
   devuelve «falta un ADR» o «está en PRD §5», **no sigas**: dilo y pregunta.
   Si la historia cambia diseño o textos y no hay propuesta aprobada, primero pide al `disenador` o al `redactor` la
   propuesta y llévala a Joffre: sin propuesta aprobada no hay plan.
   **Todo cambio visible pasa por el `disenador`** (Joffre, 2026-11-30): si cambia lo que se ve en una página (una
   línea nueva en una tarjeta, una fila, una nota, un bloque, un texto que cambia de largo), el `disenador` revisa el
   cambio a 375 y 1440 px antes de la parada 1 y su propuesta va a `specs/diseno/`. Sin su revisión no hay plan.

2. **PARADA 1.** Muestra: issue · criterios (Dado / Cuando / Entonces) · escenario de cada uno · cómo se prueba
   (estática, comportamiento, build, a mano) · ADR. Pregunta: «¿Apruebas la historia? (sí / cambios)». Detente. Sin un
   sí, nadie escribe en el sitio.

3. **Prueba roja.** Pide al subagente `dev` «solo la prueba» del primer criterio, en `tests/`. Debe fallar **por la
   razón esperada** (una aserción sobre lo que falta), no por un error de importación, un selector mal escrito o el
   servidor apagado.
   - Si el criterio es «a mano» (visual, o depende del ERP real), dilo y propón cómo lo revisa el `qa` en el
     navegador, en vez de inventar una prueba.
   - Si la prueba necesita Playwright y no está instalado, **para** y pide permiso a Joffre (qué, de dónde, cuánto
     pesa) antes de instalar.

4. **PARADA 2.** Muestra la ruta de la prueba, el código y las líneas del fallo. Pregunta: «¿Falla por la razón
   correcta? ¿Apruebas la prueba?». Detente.

5. **Verde.** Pide al `dev` el cambio mínimo. **La prueba aprobada no cambia**; si el dev cree que está mal, se
   detiene y cambiarla necesita un nuevo sí. Corre toda la suite y `python scripts/verificar_sitio.py`.

6. **Revisión.** Si el cambio es visible, el `disenador` lo mira ya hecho a 375 y 1440 px contra su propuesta. El
   `revisor` revisa el diff contra las RN; el `qa` dictamina APROBADA o RECHAZADA con pruebas y navegador (375 px y
   1440 px). Si alguno lo rechaza, vuelve al agente que indique.

7. **PR.** Rama y PR con `Closes #N`. En el cuerpo: los criterios, la ruta de la prueba aprobada, «la prueba no cambió
   desde su aprobación», la revisión del `disenador` (si el cambio es visible) y el veredicto del `qa`. Fusionar publica (RN-7): sigue la regla de
   fusión del CLAUDE.md (sin preguntar solo con todo OK; #15, configuración y precios, siempre con OK de Joffre).

## Reglas
- El `disenador`, el `revisor` y el `qa` no se saltan por prisa, igual que las paradas: sin ellos no se pide el OK
  para fusionar.
- Las dos paradas no se saltan por prisa. Solo si Joffre lo pide en ese mismo pedido («sin paradas»); dilo en una
  línea y sigue.
- Un criterio a la vez: el siguiente repite los pasos 3 a 5 (cada prueba nueva tiene su parada 2).
- Las pruebas nunca crean leads reales ni llaman al ERP de QA o producción: se simula (ADR 0007). Datos ficticios.
- Esta skill no cambia el PRD, el glosario ni los `.feature`: si falta un escenario, dilo y propónlo.

## Formato de cada parada
- **Parada 1:** Issue · Criterios con su escenario y cómo se prueban · ADR · Pregunta.
- **Parada 2:** Ruta de la prueba · Código · Salida del fallo (solo las líneas que importan) · Pregunta.
