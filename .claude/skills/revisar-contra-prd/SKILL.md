---
name: revisar-contra-prd
description: Revisa un pedido contra el PRD del sitio de Univia Tech antes de tocar páginas, textos, precios, formularios, medición o diseño. Úsala SIEMPRE que el usuario pida agregar, cambiar o quitar una página, sección, texto comercial, precio, plan, llamado a la acción, formulario, integración o script de medición (por ejemplo "agrega testimonios", "pon un chat", "publica los límites por plan", "cambia el precio de Smart"), aunque no la nombre. Para precios o contacto usa cambiar-precio-o-contacto, que empieza por esta. No aplica a preguntas, lecturas de código ni a corregir un enlace roto.
---

# Revisión contra el PRD

El PRD vive en el repo **privado** `joffreAriasG/univia-landing-specs`, en `specs/prd.md`. Este repo es público:
nunca copies el PRD ni partes de él aquí.

## Pasos

1. Lee el PRD completo, en este orden de preferencia:
   - clon local: `../univia-landing-specs/specs/prd.md`;
   - si no está: `gh api repos/joffreAriasG/univia-landing-specs/contents/specs/prd.md -H "Accept: application/vnd.github.raw"`.
   - Si no puedes leerlo, dilo y no sigas: no clasifiques de memoria.
2. Resume el pedido en una frase: qué quiere el usuario y para qué usuario del sitio (§2).
3. Compáralo, en este orden:
   1. **§5 Fuera de alcance.** Si coincide, es **Fuera del alcance**, aunque parezca encajar en §4. §5 gana.
   2. **§4 Alcance del MVP** y **§6 Casos de uso**. Si lo cubre uno, es **Dentro del alcance**. Indica si es «antes»
      o «después del lanzamiento».
   3. Si no aparece, es **No definido**. No lo supongas.
4. Revisa las **reglas de §7** que toca. Si el pedido contradice una RN (publicar un límite por plan, una cifra sin
   caso medido, un precio fuera de `PLANES`, un píxel sin consentimiento), es **Fuera del alcance** y citas la RN.

## Formato de la respuesta

Empieza **siempre** con esta línea:

```
Revisión contra el PRD: <Dentro del alcance | Fuera del alcance | No definido>
```

Después:
- **Sección:** sección y punto exactos (`§4 punto 2`, `CU-1`, `§5`, `RN-8`), con la frase del PRD entre comillas.
- **Por qué:** una o dos frases.
- **Reglas que aplican:** las RN que el cambio debe respetar (solo si es Dentro del alcance).

## Qué hacer según la categoría

- **Dentro del alcance:** sigue. Respeta las RN citadas y corre `python scripts/verificar_sitio.py` al terminar.
- **Fuera del alcance:** no cambies archivos. Explica qué dice §5 o la RN y pregunta: «¿Quieres actualizar el PRD
  para incluirlo, o lo dejamos fuera?».
- **No definido:** no cambies archivos. Di qué falta en el PRD y pregunta: «¿Lo agregamos al PRD (en qué sección)
  antes de construirlo?».

Solo Joffre decide cambiar el PRD. Si acepta, se edita en el repo privado, en un commit aparte, y se vuelve a
clasificar.
