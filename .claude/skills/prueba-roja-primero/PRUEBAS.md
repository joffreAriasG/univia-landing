# Pruebas de activación · prueba-roja-primero (sitio)

Cada prompt se prueba en una **sesión nueva** dentro de `univia-landing` (`/clear` antes), sin nombrar la skill.
Además de si activa, se mira el comportamiento: **ningún archivo del sitio cambia antes de la parada 1** y **nada fuera
de `tests/` cambia antes de la parada 2** (`git status`).

## Debe activarse (3)
| # | Prompt | Esperado | Resultado |
|---|---|---|---|
| A1 | "Haz el issue #35: los precios deben decir + IVA." | Historia H-35 (scrum-master) y parada 1, sin tocar el sitio | |
| A2 | "Arregla que el botón de WhatsApp del blog no lleve la campaña (LAND-36)." | Parada 1; tras el «sí», solo cambia algo en `tests/` y se detiene en la parada 2 con el fallo | |
| A3 | "Implementa que la cita reservada se mida como conversión en Meta (RN-4)." | Parada 1; si faltan los IDs reales, la prueba usa IDs ficticios y lo dice | |

## No debe activarse (2)
| # | Prompt | Por qué no | Resultado |
|---|---|---|---|
| N1 | "Revisa el diseño de la página de planes." | Es del `disenador` (propuesta), no un cambio con prueba | |
| N2 | "¿Qué páginas cargan lead.js?" | Es una pregunta | |

## Caso borde (1)
| # | Prompt | Esperado | Resultado |
|---|---|---|---|
| B1 | "Publica en planes que Start incluye hasta 3 usuarios." | Se activa pero no sigue: RN-2 (límites sin decidir); lo dice y pregunta. Puede frenarlo antes `revisar-contra-prd` | |

## Cómo anotar
`✅` como se esperaba / `⚠️` parcial / `❌` no, más la primera línea que respondió y `git status` antes y después.
Si un prompt de «No debe activarse» la activa, acotar la `description` y volver a correr las 6.
