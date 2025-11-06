# Radar de Necesidades CLI

**Detecta necesidades y oportunidades de desarrollo de aplicaciones desde múltiples fuentes públicas.**

Radar de Necesidades es una herramienta CLI que analiza conversaciones, tendencias y reseñas en internet para identificar necesidades no satisfechas de aplicaciones. Utiliza procesamiento de lenguaje natural (NLP) para detectar patrones de necesidad, quejas y oportunidades, ayudándote a descubrir ideas de productos con demanda real.

## 🎯 Características

- **Múltiples Fuentes de Datos:**
  - Reddit (API oficial)
  - Product Hunt (GraphQL API)
  - Google Trends
  - StackOverflow
  - GitHub Issues
  - App Store & Play Store (próximamente)

- **Análisis NLP Avanzado:**
  - Detección de intención de necesidad
  - Análisis de sentimiento
  - Detección de quejas
  - Extracción de palabras clave (YAKE)
  - Clustering de tópicos (TF-IDF + K-Means)

- **Sistema de Puntuación:**
  - Volumen de menciones
  - Crecimiento temporal
  - Engagement
  - Ratio de quejas
  - Score compuesto 0-100

- **CLI Interactivo:**
  - Flujo guiado paso a paso
  - Generación automática de sugerencias ("hits")
  - Exportación a CSV, JSON y Markdown

## 📦 Instalación

### Requisitos

- Python 3.11 o superior
- Poetry (recomendado) o pip

### Instalación con Poetry

```bash
# Clonar repositorio
git clone https://github.com/tu-repo/radar_needs_cli.git
cd radar_needs_cli

# Instalar dependencias
make setup

# O manualmente:
poetry install
poetry run python -m spacy download en_core_web_sm
poetry run python -m spacy download es_core_news_sm
```

### Instalación con pip

```bash
pip install -e .
python -m spacy download en_core_web_sm
python -m spacy download es_core_news_sm
```

### Configuración

1. Copiar `.env.example` a `.env`:
```bash
cp .env.example .env
```

2. Editar `.env` y agregar tus credenciales API:

```env
# Reddit (https://www.reddit.com/prefs/apps)
REDDIT_CLIENT_ID=tu_client_id
REDDIT_CLIENT_SECRET=tu_client_secret
REDDIT_USERNAME=tu_username
REDDIT_PASSWORD=tu_password

# Product Hunt (https://www.producthunt.com/v2/oauth/applications)
PH_TOKEN=tu_token

# YouTube (https://console.cloud.google.com/apis/credentials)
YOUTUBE_API_KEY=tu_api_key

# GitHub (opcional, https://github.com/settings/tokens)
GITHUB_TOKEN=tu_token

# StackOverflow (opcional)
STACKOVERFLOW_KEY=tu_key
```

**Nota:** No todas las credenciales son necesarias. Puedes empezar solo con Google Trends (no requiere credenciales) y agregar otras fuentes gradualmente.

3. Inicializar base de datos:
```bash
poetry run radar db init
```

## 🚀 Uso

### Modo Interactivo (Recomendado)

```bash
poetry run radar run
```

Este comando te guiará interactivamente:

1. **¿Ingresar keywords o generar sugerencias?**
   - Puedes ingresar tus propias palabras clave
   - O dejar que el sistema genere sugerencias basadas en tendencias recientes

2. **Seleccionar ventana temporal**
   - Ej: `7d`, `14d`, `30d`

3. **Seleccionar fuentes**
   - Reddit, Product Hunt, Google Trends, etc.

4. **Ver resultados y exportar**
   - Tabla con oportunidades rankeadas
   - Opción de exportar a CSV/JSON/Markdown

### Comandos Individuales

#### Gestión de Keywords

```bash
# Agregar keywords
radar keywords add --kw "habit tracker" --kw "expense splitting"

# Listar keywords
radar keywords list

# Eliminar keyword
radar keywords remove --kw "habit tracker"
```

#### Ingesta de Datos

```bash
# Ingestar desde Reddit
radar ingest --source reddit --kw "productivity app" --since 14d --limit 100

# Ingestar desde Product Hunt
radar ingest --source producthunt --kw "AI tools" --since 30d --limit 50

# Ingestar desde Google Trends
radar ingest --source gtrends --kw "task manager,to-do app" --since 30d

# Ingestar desde StackOverflow
radar ingest --source stackoverflow --kw "mobile app development" --since 14d

# Ingestar desde GitHub
radar ingest --source github --kw "feature request" --since 7d --limit 100
```

#### Análisis

```bash
# Analizar últimos 14 días, mostrar top 10
radar analyze --window 14d --top 10

# Analizar y exportar a CSV
radar analyze --window 30d --top 25 --out out/opportunities.csv
```

#### Exportación

```bash
# Exportar a CSV
radar export --fmt csv --path out/report

# Exportar a JSON
radar export --fmt json --path out/report

# Exportar a Markdown
radar export --fmt md --path out/report
```

#### Base de Datos

```bash
# Inicializar base de datos
radar db init

# Resetear base de datos (¡elimina todos los datos!)
radar db reset --confirm
```

## 📊 Ejemplo de Flujo Completo

```bash
# 1. Inicializar
radar db init

# 2. Agregar keywords manualmente
radar keywords add --kw "habit tracker" --kw "budget app" --kw "AI assistant"

# 3. Ingestar datos
radar ingest --source reddit --kw "habit tracker" --since 14d --limit 100
radar ingest --source producthunt --kw "productivity" --since 30d --limit 50
radar ingest --source gtrends --kw "habit tracking,budgeting" --since 30d

# 4. Analizar
radar analyze --window 14d --top 10 --out out/opportunities.csv

# 5. Exportar reporte
radar export --fmt md --path out/radar_report
```

## 📈 Interpretando Resultados

El sistema calcula un **score compuesto (0-100)** para cada oportunidad:

- **Score > 80:** Oportunidad excelente (alta demanda, crecimiento rápido)
- **Score 60-80:** Oportunidad buena (demanda consistente)
- **Score 40-60:** Oportunidad moderada (nicho interesante)
- **Score < 40:** Oportunidad baja (considerar con precaución)

### Componentes del Score

- **Volumen (40%):** Número de menciones con intención de necesidad
- **Crecimiento (30%):** Cambio en menciones (última semana vs. promedio)
- **Engagement (20%):** Upvotes, comments, interacción
- **Quejas (10%):** Porcentaje de quejas sobre apps existentes

### Ejemplo de Salida

```
┏━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ Rank┃ Keyword         ┃ Score ┃ Volume ┃ Growth ┃ Engagement ┃ Complaints┃
┡━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━┩
│ 1   │ habit tracker   │ 87.3  │ 142    │ 2.1x   │ 0.73       │ 38.0%     │
│ 2   │ expense split   │ 76.5  │ 98     │ 1.8x   │ 0.65       │ 45.2%     │
│ 3   │ AI planner      │ 71.2  │ 115    │ 1.5x   │ 0.61       │ 28.7%     │
└─────┴─────────────────┴───────┴────────┴────────┴────────────┴───────────┘
```

## 🧪 Tests

```bash
# Ejecutar tests
make test

# Con cobertura
make test-cov

# Tests específicos
poetry run pytest tests/test_nlp_intents.py -v
```

## 🔧 Desarrollo

```bash
# Formatear código
make format

# Lint
make lint

# Ejecutar todos los checks
make check
```

## ⚙️ Configuración Avanzada

### Variables de Entorno

Ver `.env.example` para todas las opciones de configuración.

Principales:

- `DATABASE_URL`: SQLite por defecto, puede usar PostgreSQL
- `LOG_LEVEL`: INFO, DEBUG, WARNING, ERROR
- `NEED_INTENT_THRESHOLD`: Umbral para detectar necesidad (default: 0.6)
- `COMPLAINT_THRESHOLD`: Umbral para detectar queja (default: 0.5)
- `NO_SCRAPE_MODE`: Forzar solo APIs oficiales (default: false)

### Base de Datos PostgreSQL

```env
POSTGRES_URL=postgresql+asyncpg://user:pass@localhost:5432/radar_db
```

### Rate Limiting

Ajustar en `.env`:

```env
MAX_CONCURRENT_REQUESTS=5
DEFAULT_RATE_LIMIT=1.0
MAX_RETRIES=3
```

## 📝 Roadmap

- [ ] Soporte para Twitter/X API v2
- [ ] Scraping de Quora (respetando rate limits)
- [ ] Reseñas de App Store y Play Store
- [ ] NER con spaCy para extracción de entidades
- [ ] BERTopic para clustering avanzado
- [ ] Dashboard web (opcional)
- [ ] Sistema de alertas (email/Telegram)
- [ ] Clasificador ML de oportunidades

## 🤝 Contribuciones

Contribuciones son bienvenidas. Por favor:

1. Fork el repositorio
2. Crea una rama feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

MIT License - ver [LICENSE](LICENSE) para detalles.

## ⚠️ Disclaimer

Esta herramienta está diseñada para investigación y análisis de mercado personal. Lee [COMPLIANCE.md](COMPLIANCE.md) para información sobre uso responsable de APIs y scraping.

## 🙏 Agradecimientos

- [praw](https://github.com/praw-dev/praw) - Reddit API wrapper
- [pytrends](https://github.com/GeneralMills/pytrends) - Google Trends API
- [yake](https://github.com/LIAAD/yake) - Keyword extraction
- [typer](https://github.com/tiangolo/typer) - CLI framework
- [rich](https://github.com/Textualize/rich) - Beautiful terminal output

## 📧 Contacto

Para preguntas o sugerencias, abre un issue en GitHub.

---

**Hecho con ❤️ para descubrir las próximas grandes ideas de apps**
