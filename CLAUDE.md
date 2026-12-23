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
Antes de construir algo nuevo usa la skill `revisar-contra-prd`. Para hacer un issue, una RN o un bug usa
`prueba-roja-primero` (parada 1: historia; parada 2: prueba roja; después el cambio).

## Reglas duras
- **Repo público:** nada de credenciales, lógica de negocio, datos de clientes, leads ni documentos internos.
  El PRD y los análisis van al repo privado, nunca aquí.
- Solo se promete lo que Univia vende. Sin límites por plan, consolidación de grupos ni cifras de resultados
  («+30 %…») hasta que se decidan.
- Precios **sin IVA** (se muestra «+ IVA») y descuentos anuales solo desde `PLANES`.
- Analítica y píxeles solo con cookies aceptadas (LOPDP). Todo lead lleva su origen (página, canal, UTM).
- **Fusionar a `main` publica.** La sesión principal fusiona sin preguntar solo si: paradas aprobadas por Joffre,
  `disenador` (si el cambio se ve), `revisor` y `qa` OK, y checks en verde. Siempre con OK de Joffre: #15, cambios de
  configuración (`.github/`, `.claude/`, `CLAUDE.md`, scripts de la CI) y cambios de precio. Si falta algo, se pide el
  OK. Hasta el lanzamiento: `noindex` y Cloudflare Access.
- Commits con el correo noreply de GitHub; archivos con LF (`core.autocrlf false`).

## Equipo de agentes (`.claude/agents/`)
| Agente | Hace | Escribe en | Modelo |
|---|---|---|---|
| `scrum-master` | historia de un issue, criterios trazados a escenarios | `../univia-landing-specs/specs/spec/historias/` | sonnet |
| `disenador` | revisa páginas a tamaño real y propone cambios priorizados | `../univia-landing-specs/specs/diseno/` | opus |
| `disenador-grafico` | crea piezas visuales de marca (íconos, ilustraciones, imágenes para redes) en SVG y las propone | `../univia-landing-specs/specs/grafico/` | opus |
| `analista-conversion` | mide el embudo visita → demo / WhatsApp por página, canal y UTM contra PRD §8 | `../univia-landing-specs/specs/analitica/` | opus |
| `auditor-rendimiento` | mide rendimiento (LCP, CLS, peso) y accesibilidad AA por página en el navegador | `../univia-landing-specs/specs/auditoria/` | opus |
| `auditor-seo` | audita el posicionamiento (indexación, títulos, datos estructurados, sitemap) contra las guías de Google | `../univia-landing-specs/specs/seo/` | opus |
| `investigador-mercado` | competencia, precios publicados y mensajes de otros ERP con fuentes citadas | `../univia-landing-specs/specs/mercado/` | opus |
| `redactor` | textos, preguntas frecuentes, SEO y artículos del blog | `../univia-landing-specs/specs/textos/`, `blog/` | sonnet |
| `dev` | primero la prueba roja; el cambio solo con la prueba aprobada | `tests/`, `assets/`, `scripts/`, `seguimiento.js`, `*.html` | sonnet |
| `qa` | dictamina APROBADA o RECHAZADA con pruebas y navegador | nada | opus |
| `revisor` | revisa el cambio contra RN, privacidad, rendimiento y repo público | nada | sonnet |

El hook `.claude/hooks/carriles.py` hace cumplir la columna «Escribe en» y bloquea `.env*`; al `qa` y al `revisor`
solo les deja Bash de lectura y pruebas. Un subagente sin carril (nuevo o de Claude Code) se bloquea igual que el
`qa`. La sesión principal no tiene carril. Diseño, piezas gráficas y textos se
**proponen** en el repo privado; el `dev` los aplica cuando Joffre los aprueba.

## Comandos (desde la raíz del repo)
- Revisar el sitio: `python scripts/verificar_sitio.py` (en Windows con `py -3`)
- Vista local: servidor estático en el puerto 8766 (`python -m http.server 8766`)
- Build de producción: `python scripts/build_produccion.py`
- Pruebas estáticas del sitio: `python -m unittest discover -s tests -t .`
  - en paralelo (mismas pruebas, repartidas por tiempo): `python scripts/pruebas_estaticas.py --procesos N`
    (`--listar` muestra los grupos; la CI sigue con `discover`)
- Pruebas en navegador (Playwright, venv del sitio): `.venv/Scripts/python -m unittest discover -s tests/navegador -t .`
  - en paralelo: `.venv/Scripts/python scripts/pruebas_navegador.py`; solo lo afectado por tus cambios desde
    `origin/main`: `... --cambios` (regla en la tabla `AFECTA`; la CI corre todo, con Playwright fijado en `verificar.yml`)
- Pruebas de los hooks: `python -m unittest discover -s .claude/hooks -p "test_*.py"`

## Convenciones
- Textos, comentarios y commits en **español** (es-LATAM), tuteo.
- Rutas relativas (`../assets/...`) para que el sitio funcione abierto desde una carpeta.
- Una funcionalidad común se programa una vez en `assets/`; cada página es su `index.html` con su JSON-LD.

## Flujo
rama → PR (`Refs #N` si hay issue) → «Verificar sitio» en verde → revisión a tamaño real (móvil y escritorio) →
fusionar según la regla de arriba (sin preguntar solo con todo OK). Todo cambio visible pasa por el `disenador` antes de la parada 1 y después del
cambio; el detalle está en la skill `prueba-roja-primero`.
