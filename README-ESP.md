# Ghost Lead Hunter

> Extracción proactiva y calificación de leads mediante IA de nivel industrial.

[![Python 3.12+](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
[![Docker Ready](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)

## El Problema

Las redes sociales (Reddit, X/Twitter) están saturadas de conversaciones sobre problemas, necesidades y búsquedas de herramientas. El **80% del ruido** no representa una oportunidad de venta real. El tiempo de un vendedor es limitado — revisar manualmente miles de publicaciones es insostenible.

**Ghost Lead Hunter** elimina la intervención humana del proceso de prospección:

1. **Monitorea** subreddits y Twitter en tiempo real
2. **Analiza** cada publicación con IA para detectar intención de compra
3. **Califica** automáticamente (0-10) y genera email de aproximación
4. **Exporta** solo los leads "Grado A" (>8 puntos) a Notion

---

## Arquitectura

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Reddit    │     │   Twitter   │     │    IA       │
│   (PRAW)    │     │ (Playwright) │     │ (Multi-LLM) │
└──────┬──────┘     └──────┬───────┘     └──────┬──────┘
       │                   │                     │
       └───────────────────┼─────────────────────┘
                           ▼
                ┌─────────────────────┐
                │   SQLite DB        │
                │   (Deduplicación)   │
                └──────────┬──────────┘
                           │
                           ▼
                ┌─────────────────────┐
                │   Lead Calificado   │
                │   Score > 8?        │
                └──────────┬──────────┘
                           │
                           ▼
                ┌─────────────────────┐
                │      Notion         │
                │   (Exportación)     │
                └─────────────────────┘
```

### Tech Stack

| Capa | Tecnología | Por qué |
|------|------------|---------|
| **Lenguaje** | Python 3.12+ | Type hints, async support, rico ecosistema |
| **Scraping** | PRAW (Reddit) + Playwright (X) | PRAW: Wrapper oficial de API; Playwright: Automatización de navegador resistente a cambios de la plataforma |
| **Validación de Datos** | Pydantic v2 | Seguridad de tipos en runtime, serialización |
| **LLM** | Gemini 1.5 Flash / OpenAI GPT-4o / Claude 3 / MiniMax M2.5 | **Diseño agnóstico** — cambia proveedores vía variable de entorno |
| **Base de Datos** | SQLite | Ligera, cero configuración, embebida |
| **Orquestación** | Loop personalizado + python-dotenv | Gestión de configuración lista para producción |

### Características Principales

- **Multi-LLM Agnóstico**: Cambia entre Gemini, OpenAI, Claude o MiniMax con una variable de entorno
- **Deduplicación Inteligente**: Nunca procesas el mismo lead dos veces
- **Rate Limiting**: Retrasos configurables para evitar baneos
- **Degradación Elegante**: Funciona sin Notion si no está configurado
- **Docker-Ready**: Construcción de imagen optimizada para producción

---

## Instalación

### 1. Clonar y Configurar

```bash
git clone https://github.com/yourusername/ghost-lead-hunter.git
cd ghost-lead-hunter
cp .env.example .env
```

### 2. Instalar Dependencias

```bash
# Python dependencies
pip install -r requirements.txt

# Playwright browsers (necesario para scraping de Twitter/X)
playwright install chromium
```

### 3. Configurar Entorno

Edita `.env` con tus API keys:

```env
# LLM Provider (gemini | openai | claude | minimax)
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_key

# Notion (opcional)
NOTION_API_KEY=your_notion_key
NOTION_DATABASE_ID=your_database_id

# Reddit (necesario para scraping de Reddit)
REDDIT_CLIENT_ID=your_client_id
REDDIT_CLIENT_SECRET=your_client_secret
REDDIT_USER_AGENT=GhostLeadHunter/1.0

# Subreddits a monitorear
REDDIT_SUBREDDITS=SaaS,SideProject,automation,startups
```

### 4. Ejecutar

```bash
# Desarrollo
python -m src.main

# O con Docker (ver Dockerfile)
docker build -t ghost-lead-hunter .
docker run -d --env-file .env ghost-lead-hunter
```

---

## Configuración

| Variable | Por defecto | Descripción |
|----------|-------------|-------------|
| `LLM_PROVIDER` | `gemini` | Proveedor LLM: `gemini`, `openai`, `claude`, o `minimax` |
| `SCAN_INTERVAL_SECONDS` | `300` | Tiempo entre ciclos de escaneo |
| `MIN_SCORE_THRESHOLD` | `8.0` | Score mínimo para exportar a Notion |
| `REDDIT_SUBREDDITS` | `SaaS,SideProject,automation` | Lista separada por comas |
| `TWITTER_KEYWORDS` | `need tool,looking for software` | Términos de búsqueda para Twitter |
| `HEADLESS` | `true` | Ejecutar Playwright en modo headless |

---

## Métricas y Criterios de Éxito

### Pipeline de Calificación de Leads

| Etapa | Criterio | Salida |
|-------|----------|--------|
| **Crudo** | Cualquier post de fuentes monitoreadas | ~100-500/día |
| **Analizado** | Procesado por LLM | Score 0-10 |
| **Calificado** | Score > 8.0 | Lead Grado A |
| **Exportado** | Enviado a Notion | Leads accionables |

### Ejemplo de Salida en Notion

Cada lead exportado incluye:

- **Score**: Calificación de intención de compra 0-10
- **Intent Level**: `high` | `medium` | `low`
- **Reasoning**: Por qué se calificó así
- **Draft Email**: Email frío generado (si score ≥ 7)
- **Source Link**: Enlace directo a la publicación original

---

## Despliegue con Docker

```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN playwright install chromium --with-deps

CMD ["python", "-m", "src.main"]
```

```bash
docker build -t ghost-lead-hunter .
docker run -d --name ghost-hunter --env-file .env ghost-lead-hunter
```

---

## Estructura del Proyecto

```
ghost-lead-hunter/
├── src/
│   ├── brain/                    # Análisis de IA
│   │   ├── base.py              # Proveedor LLM abstracto
│   │   └── providers/           # Gemini, OpenAI, Claude
│   ├── integrations/             # Servicios externos
│   │   └── notion_handler.py
│   ├── scrapers/                # Recolección de datos
│   │   ├── reddit.py
│   │   └── twitter.py
│   ├── models/                  # Esquemas de datos
│   │   └── lead.py
│   ├── db/                      # Persistencia
│   │   └── sqlite_manager.py
│   └── main.py                  # Orquestador
├── tests/                       # Tests unitarios
├── .env.example                 # Plantilla de configuración
├── requirements.txt
└── Dockerfile
```

---

## Pruebas

```bash
# Ejecutar tests unitarios
pytest tests/ -v

# Con cobertura
pytest tests/ --cov=src --cov-report=html
```

---

## Licencia

MIT License — Ver [LICENSE](LICENSE) para detalles.

---

## Aviso Legal

Este proyecto es para **fines educativos y de portafolio**. Asegúrate de cumplir con:

- Términos de Uso de la API de Reddit
- Términos de Servicio de Twitter/X
- Términos de Uso de la API de Notion

Respeta los límites de velocidad y no abuses del scraping.
