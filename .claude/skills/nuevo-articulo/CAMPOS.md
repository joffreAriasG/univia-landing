# Campos que cambian al copiar un artículo (nuevo-articulo)

Busca cada uno en la copia; todo lo que no está aquí queda igual. `<slug>` = carpeta nueva; `<fecha>` = AAAA-MM-DD.

## `<head>`
| Campo | Qué poner |
|---|---|
| `<title>` | `<título corto> · Blog Univia` |
| `meta name="description"` | meta descripción aprobada |
| `link rel="canonical"`, `og:url` | `https://landing.univiatech.com/blog/<slug>/` (`verificar_sitio.py` exige que coincida con la carpeta) |
| `og:title`, `og:description` | título (H1) y meta descripción |
| `article:published_time` | `<fecha>` |
| `article:section` | nombre visible de la categoría (como en el índice del blog) |
| `og:image` | sin cambios (portada común) |

## JSON-LD (`@graph`)
| Nodo | Campos |
|---|---|
| `BlogPosting` | `headline`, `description`, `datePublished`, `dateModified` (`<fecha>`), `wordCount` (palabras del cuerpo `#prose`), `mainEntityOfPage` (`https://univiatech.com/blog/<slug>/`), `articleSection`. `image`, `author`, `publisher` e `isPartOf` sin cambios |
| `BreadcrumbList` | posición 3: `name` = título corto, `item` = `https://univiatech.com/blog/<slug>/` |
| `FAQPage` | las mismas 3 preguntas y respuestas de la sección visible `.faq`, palabra por palabra. Si el artículo no lleva preguntas, quita el nodo y la sección |

El JSON-LD usa `univiatech.com` y el `canonical` usa `landing.univiatech.com`: así están todos; el build cambia el
dominio de prueba al publicar.

## `<body>`
| Bloque | Qué cambia |
|---|---|
| `nav.crumbs` | último `<li aria-current="page">` = título corto |
| `header.art-head` | `.tag` (categoría), `h1`, `p.dek`, `<time datetime="<fecha>">` con la fecha en letras. `#rt` lo recalcula `articulo.js` |
| `#prose` | cuerpo aprobado; cada `h2` con `id` corto y único (arma el índice `#toc`). Tablas dentro de `<div class="tbl">`, notas en `<div class="note">`. Enlaces internos relativos (`../../blog/<otro>/`); externos (fuentes oficiales) con `target="_blank" rel="noopener"`, como los existentes. Un enlace de WhatsApp nuevo lleva además el aviso `<span class="sr-only"> (se abre en una pestaña nueva)</span>` (H-82b) |
| `aside.inline-cta` | título y frase aprobados; el botón sigue a `../../#agenda` |
| `section.faq` | 3 `<details>` iguales al `FAQPage` |
| `section.related` | 3 artículos aprobados (portada, categoría y `h3`), sin el propio |
| `section.cta-band`, `.wa-float`, pie | **sin cambios**: el número sale de `CONTACTO` y el saludo del blog es el mismo en todos los artículos |
