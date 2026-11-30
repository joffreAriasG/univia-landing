# Univia Tech · sitio (univiatech.com)

Sitio comercial estático (HTML, CSS y JS sin framework) de Univia Tech, ERP para pymes ecuatorianas. Lo publican
GitHub Pages (landing.univiatech.com, prueba) y Cloudflare Pages (univiatech.com, privado hasta el lanzamiento).
Este archivo es un **mapa**: el detalle está en lo que enlaza; léelo antes de planear o construir.

## Dónde está cada cosa
| Qué | Dónde |
|---|---|
| Producto (PRD 30X): alcance, **§5 fuera de alcance**, **§7 reglas (RN)** | repo **privado** `joffreAriasG/univia-landing-specs` → `specs/prd.md` (clon local: `../univia-landing-specs/specs/prd.md`) |
| Estructura de páginas y archivos | [README.md](README.md) |
| Precios, planes y descuentos (fuente única) | `PLANES` y `CONTACTO` al inicio de `assets/js/landing.js` |
| Horarios de la demo | `HORAS`, `DIAS`, `BLOQUEADOS` al inicio de `assets/js/agenda.js` |
| Analítica y cookies | `seguimiento.js` |
| Revisión antes de publicar | `scripts/verificar_sitio.py` (también corre en cada PR) |
| Build de producción (Cloudflare) | `scripts/build_produccion.py` → `dist/` |

Lo que está en PRD §5 no se construye: avisa y pregunta. Si algo no está en el PRD, pregunta; no lo supongas.
Antes de construir algo nuevo usa la skill `revisar-contra-prd`.

## Reglas duras
- **Repo público:** nada de credenciales, lógica de negocio, datos de clientes, leads ni documentos internos.
  El PRD y los análisis van al repo privado, nunca aquí.
- Solo se promete lo que Univia vende. Sin límites por plan, consolidación de grupos ni cifras de resultados
  («+30 %…») hasta que se decidan.
- Precios **sin IVA** (se muestra «+ IVA») y descuentos anuales solo desde `PLANES`.
- Analítica y píxeles solo con cookies aceptadas (LOPDP). Todo lead lleva su origen (página, canal, UTM).
- **Fusionar a `main` publica.** Nada se fusiona sin el OK de Joffre. Hasta el lanzamiento: `noindex` y Cloudflare
  Access.
- Commits con el correo noreply de GitHub; archivos con LF (`core.autocrlf false`).

## Comandos (desde la raíz del repo)
- Revisar el sitio: `python scripts/verificar_sitio.py` (en Windows con `py -3`)
- Vista local: servidor estático en el puerto 8766 (`python -m http.server 8766`)
- Build de producción: `python scripts/build_produccion.py`
- Pruebas del hook: `python -m unittest discover -s .claude/hooks -p "test_*.py"`

## Convenciones
- Textos, comentarios y commits en **español** (es-LATAM), tuteo.
- Rutas relativas (`../assets/...`) para que el sitio funcione abierto desde una carpeta.
- Una funcionalidad común se programa una vez en `assets/`; cada página es su `index.html` con su JSON-LD.

## Flujo
rama → PR (`Refs #N` si hay issue) → «Verificar sitio» en verde → revisión a tamaño real (móvil y escritorio) →
fusionar **solo con OK de Joffre**.
