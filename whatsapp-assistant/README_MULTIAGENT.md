# WhatsApp Multi-Agent Platform with RAG and OCR

Plataforma multi-agente completa con WhatsApp, RAG (Retrieval Augmented Generation), OCR (PaddleOCR), UI web (React), y gestión de conocimientos empresariales.

## Características Principales

### 🤖 Sistema Multi-Agente
- Creación y gestión de múltiples agentes IA
- Permisos personalizados por herramienta para cada agente
- Activación/desactivación de agentes
- Asignación de agentes a clientes específicos

### 📚 Base de Conocimientos (RAG)
- Carga de documentos (PDF, DOCX, TXT, imágenes)
- OCR automático con PaddleOCR para documentos escaneados
- Procesamiento y chunking inteligente de documentos
- Embeddings locales con Ollama (nomic-embed-text)
- Búsqueda semántica en base de conocimientos
- Respuestas contextuales basadas en documentos

### 👥 Gestión de Clientes
- Perfil detallado por cliente (nombre, rubro, contacto)
- Políticas y reglas de negocio
- Horarios de atención
- Organigrama empresarial
- Instrucciones personalizadas
- Generación automática de prompts basados en conocimiento

### 💬 WhatsApp Integration
- Conexión gratuita vía Baileys (QR code)
- Envío y recepción de mensajes de texto
- Soporte completo de audio (STT/TTS)
- Procesamiento de mensajes en tiempo real

### 🎯 Herramientas Extensibles
- Google Calendar (listar y crear eventos)
- Audio STT con faster-whisper
- Audio TTS con Piper
- RAG retrieve (búsqueda en conocimientos)
- Sistema extensible para nuevas herramientas

### 🖥️ UI Web Moderna
- Dashboard con estadísticas en tiempo real
- Gestión de clientes y conocimientos
- Gestión de agentes y permisos
- Carga y procesamiento de documentos
- Visualización de conversaciones
- Interfaz responsive con React + Tailwind CSS

## Arquitectura del Sistema

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  WhatsApp   │────>│   Baileys    │────>│   FastAPI   │
│   (Users)   │     │  Connector   │     │   Backend   │
└─────────────┘     └──────────────┘     └──────┬──────┘
                                                 │
                    ┌────────────────────────────┼────────────────────┐
                    │                            │                    │
              ┌─────▼──────┐            ┌───────▼────────┐   ┌──────▼──────┐
              │Multi-Agent │            │  RAG Pipeline  │   │   React UI  │
              │   Router   │            │                │   │  Dashboard  │
              │            │            │  ┌──────────┐  │   └─────────────┘
              │ Permissions├───────────>│  │PaddleOCR │  │
              │   System   │            │  └────┬─────┘  │
              └────┬───────┘            │       │        │
                   │                    │  ┌────▼─────┐  │
              ┌────▼────────┐          │  │ Chunking │  │
              │   Tools     │          │  └────┬─────┘  │
              │  Registry   │          │       │        │
              │             │          │  ┌────▼──────┐ │
              │ - Calendar  │          │  │  Ollama   │ │
              │ - Audio     │          │  │Embeddings │ │
              │ - RAG       │          │  └────┬──────┘ │
              └─────────────┘          │       │        │
                                       │  ┌────▼──────┐ │
                                       │  │  Vector   │ │
                                       │  │  Store    │ │
                                       │  └───────────┘ │
                                       └────────────────┘
```

## Estructura del Proyecto

```
whatsapp-assistant/
├── main.py                    # Aplicación FastAPI principal
├── requirements.txt           # Dependencias Python
├── .env.example              # Variables de entorno
│
├── api/                      # Endpoints REST API
│   ├── agents.py            # CRUD de agentes
│   ├── clients.py           # Gestión de clientes
│   ├── documents.py         # Carga y procesamiento de docs
│   ├── conversations.py     # Historial de conversaciones
│   └── stats.py             # Estadísticas del dashboard
│
├── core/                     # Lógica central
│   ├── config.py            # Configuración y settings
│   ├── logger.py            # Logging con loguru
│   ├── llm.py               # Cliente LLM (Ollama/Gemini/OpenAI)
│   ├── router.py            # Router multi-agente con permisos
│   ├── toolcall.py          # Parsing de tool calls
│   ├── audio.py             # STT/TTS processing
│   ├── rag.py               # RAG pipeline completo
│   └── ocr.py               # OCR con PaddleOCR
│
├── connectors/
│   └── whatsapp_baileys.py  # Conector WhatsApp
│
├── tools/                    # Herramientas para agentes
│   ├── registry.py          # Registro de herramientas
│   ├── google_calendar.py   # Integración Calendar
│   └── rag_tools.py         # Tools para RAG
│
├── storage/                  # Base de datos
│   ├── db.py                # SQLAlchemy setup
│   └── models.py            # Modelos ORM (Clients, Agents, etc.)
│
├── prompts/
│   └── system.md            # System prompt con tools
│
└── ui/                       # React Frontend
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    └── src/
        ├── App.jsx
        ├── main.jsx
        ├── pages/           # Dashboard, Agents, Clients, etc.
        └── services/        # API client
```

## Requisitos Previos

### 1. Python 3.11+
```bash
python3 --version  # Debe ser 3.11 o superior
```

### 2. Node.js 18+ (para UI)
```bash
node --version  # Debe ser 18 o superior
npm --version
```

### 3. FFmpeg
```bash
# Ubuntu/Debian
sudo apt-get update && sudo apt-get install ffmpeg

# macOS
brew install ffmpeg

# Verificar
ffmpeg -version
```

### 4. Ollama (para LLM y embeddings)
```bash
# Instalar Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Descargar modelos necesarios
ollama pull llama3.1:8b
ollama pull nomic-embed-text

# Verificar
ollama list
```

### 5. Piper TTS
```bash
# Linux x64
wget https://github.com/rhasspy/piper/releases/download/v1.2.0/piper_amd64.tar.gz
tar -xvzf piper_amd64.tar.gz
sudo mv piper /usr/local/bin/

# Descargar modelo de voz español
mkdir -p models/piper && cd models/piper
wget https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx
wget https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx.json
cd ../..

# Verificar
piper --version
```

### 6. Baileys (WhatsApp Connector)
```bash
# Opción: Usar implementación Dockerizada
git clone https://github.com/ookamiiixd/baileys-api.git
cd baileys-api
docker-compose up -d
```

### 7. Google Calendar (Opcional)
1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un proyecto
3. Habilita Google Calendar API
4. Crea credenciales OAuth 2.0 (Desktop app)
5. Descarga el JSON como `credentials.json`

## Instalación

### Backend (FastAPI)

```bash
# 1. Clonar y entrar al directorio
cd whatsapp-assistant

# 2. Crear entorno virtual
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# 3. Instalar dependencias
pip install --upgrade pip
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
nano .env  # Editar con tus configuraciones
```

### Frontend (React)

```bash
# 1. Ir al directorio UI
cd ui

# 2. Instalar dependencias
npm install

# 3. Configurar proxy (ya configurado en vite.config.js)
# El proxy apunta a http://localhost:8000/api
```

## Configuración

### .env (Backend)

```env
# Servidor
PORT=8000
PUBLIC_BASE_URL=http://localhost:8000

# LLM (Ollama)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
MAX_TOKENS=2048

# Base de datos
DB_URL=sqlite+aiosqlite:///./multiagent_assistant.db

# Baileys
BAILEYS_BASE_URL=http://localhost:3000
BAILEYS_TOKEN=your-token-if-required

# Google Calendar
GOOGLE_OAUTH_CLIENT_JSON=credentials.json
DEFAULT_CALENDAR_ID=primary

# Audio
STT_MODEL_SIZE=base
PIPER_MODEL_PATH=./models/piper/es_ES-davefx-medium.onnx

# RAG/Embeddings
EMBED_MODEL=nomic-embed-text
CHUNK_SIZE=1024
CHUNK_OVERLAP=128
MAX_CONTEXT_DOCS=6

# OCR
OCR_ENGINE=paddleocr
PADDLE_LANGS=es+en
PDF_TO_IMAGE_DPI=300

# File Upload
UPLOAD_DIR=./uploads
MAX_FILE_SIZE=52428800  # 50MB
```

## Uso

### 1. Iniciar Backend

```bash
# En el directorio raíz con venv activado
python main.py

# O con uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Backend estará disponible en: `http://localhost:8000`

### 2. Iniciar Frontend

```bash
# En directorio ui/
npm run dev
```

UI estará disponible en: `http://localhost:5173`

### 3. Configurar WhatsApp (Baileys)

```bash
# 1. Asegúrate que Baileys esté corriendo
# 2. Accede a la interfaz de Baileys
# 3. Escanea el código QR con WhatsApp

# 4. Configurar webhook
curl -X POST http://localhost:3000/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://localhost:8000/baileys/webhook",
    "events": ["message"]
  }'
```

## Flujo de Trabajo

### 1. Crear Cliente

1. Accede a UI: `http://localhost:5173/clients`
2. Click en "Nuevo Cliente"
3. Completa información:
   - Nombre, tipo de negocio, contacto
   - Políticas y horarios
   - Qué puede/no puede hacer el asistente
   - Organigrama (opcional)

### 2. Cargar Documentos

1. Ve a "Documentos"
2. Selecciona el cliente
3. Sube archivos (PDF, DOCX, TXT, imágenes)
4. El sistema procesará automáticamente:
   - Extracción de texto (con OCR si es necesario)
   - Chunking inteligente
   - Generación de embeddings
   - Almacenamiento en vector store

### 3. Crear Agente

1. Ve a "Agentes"
2. Click en "Nuevo Agente"
3. Selecciona cliente
4. Asigna nombre y descripción
5. Genera prompt basado en conocimiento del cliente
6. Configura permisos de herramientas

### 4. Agregar Permisos

Via API o código:
```python
# Ejemplo: dar permisos a un agente
permissions = [
    {"tool_name": "calendar.list", "is_enabled": True},
    {"tool_name": "calendar.create", "is_enabled": True},
    {"tool_name": "output.audio", "is_enabled": True},
    {"tool_name": "rag.retrieve", "is_enabled": True}
]
```

### 5. Interacción vía WhatsApp

Los usuarios pueden:
- Enviar mensajes de texto
- Enviar notas de voz (STT automático)
- Preguntar sobre información del negocio (RAG)
- Gestionar calendario
- Recibir respuestas en audio

## API Endpoints

### Clients
- `GET /api/clients/` - Listar clientes
- `GET /api/clients/{id}` - Obtener cliente
- `POST /api/clients/` - Crear cliente
- `PATCH /api/clients/{id}` - Actualizar cliente
- `DELETE /api/clients/{id}` - Eliminar cliente
- `POST /api/clients/{id}/generate-prompt` - Generar prompt

### Agents
- `GET /api/agents/` - Listar agentes
- `GET /api/agents/{id}` - Obtener agente
- `POST /api/agents/` - Crear agente
- `PATCH /api/agents/{id}` - Actualizar agente
- `DELETE /api/agents/{id}` - Eliminar agente
- `POST /api/agents/{id}/permissions` - Agregar permiso
- `DELETE /api/agents/{id}/permissions/{tool}` - Quitar permiso

### Documents
- `GET /api/documents/` - Listar documentos
- `GET /api/documents/{id}` - Obtener documento
- `POST /api/documents/upload` - Subir documento
- `POST /api/documents/{id}/process` - Procesar documento
- `DELETE /api/documents/{id}` - Eliminar documento
- `GET /api/documents/{id}/chunks` - Ver chunks

### Conversations
- `GET /api/conversations/` - Listar conversaciones
- `GET /api/conversations/{id}` - Obtener conversación
- `DELETE /api/conversations/{id}` - Eliminar conversación
- `GET /api/conversations/{id}/export` - Exportar a CSV

### Stats
- `GET /api/stats/dashboard` - Estadísticas del dashboard
- `GET /api/stats/agents/{id}` - Estadísticas de agente

## Herramientas Disponibles para Agentes

### 1. calendar.list
Lista eventos del calendario
```json
{"tool":"calendar.list","args":{"days":7}}
```

### 2. calendar.create
Crea evento en calendario
```json
{
  "tool":"calendar.create",
  "args":{
    "title":"Reunión",
    "start":"2024-01-15T14:00:00-06:00",
    "end":"2024-01-15T15:00:00-06:00"
  }
}
```

### 3. output.audio
Genera respuesta en audio
```json
{"tool":"output.audio","args":{"text":"Hola, este es un mensaje de voz"}}
```

### 4. rag.retrieve
Busca en base de conocimientos
```json
{"tool":"rag.retrieve","args":{"query":"política de devoluciones","top_k":5}}
```

## Extender el Sistema

### Agregar Nueva Herramienta

1. **Crear módulo de herramienta:**
```python
# tools/my_tool.py
async def my_tool_function(arg1: str, arg2: int) -> str:
    """Mi nueva herramienta."""
    result = f"Procesado: {arg1} x {arg2}"
    return result
```

2. **Registrar en main.py:**
```python
from tools.my_tool import my_tool_function
tool_registry.register("mytool.action", my_tool_function)
```

3. **Documentar en prompts/system.md:**
```markdown
### mytool.action
**Formato:** {"tool":"mytool.action","args":{"arg1":"valor","arg2":42}}
```

4. **Agregar permiso al agente** vía UI o API

## Troubleshooting

### Error: PaddleOCR no funciona
```bash
# Reinstalar PaddleOCR
pip uninstall paddleocr paddlepaddle
pip install paddleocr==2.7.0.3 paddlepaddle==2.6.0
```

### Error: Ollama embeddings fallan
```bash
# Verificar que modelo esté descargado
ollama pull nomic-embed-text

# Verificar servicio
ollama list
```

### Error: Baileys no conecta
```bash
# Verificar logs de Baileys
docker logs baileys-api

# Reiniciar servicio
docker-compose restart
```

### Documentos no se procesan
- Verificar que `uploads/` tenga permisos de escritura
- Revisar logs de procesamiento
- Verificar tamaño del archivo (máx 50MB por defecto)

## Producción

### Con systemd (Linux)

```bash
# Crear servicio
sudo nano /etc/systemd/system/whatsapp-multiagent.service
```

```ini
[Unit]
Description=WhatsApp Multi-Agent Platform
After=network.target

[Service]
Type=simple
User=youruser
WorkingDirectory=/path/to/whatsapp-assistant
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable whatsapp-multiagent
sudo systemctl start whatsapp-multiagent
```

### Con Docker

```dockerfile
FROM python:3.11-slim

RUN apt-get update && apt-get install -y ffmpeg wget poppler-utils

# Instalar Piper
RUN wget https://github.com/rhasspy/piper/releases/download/v1.2.0/piper_amd64.tar.gz \
    && tar -xvzf piper_amd64.tar.gz \
    && mv piper /usr/local/bin/

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
```

## Seguridad

- Las conversaciones se almacenan localmente en SQLite
- Credenciales OAuth en `token.json` (excluir de git)
- Validación de tamaño de archivos
- Sanitización de entrada de usuarios
- Permisos por agente para control de acceso
- En producción, usar HTTPS con reverse proxy (nginx/caddy)

## Licencia

MIT

## Soporte

Para preguntas y issues, crear un issue en el repositorio.

---

**Desarrollado con ❤️ para automatizar y mejorar la atención al cliente empresarial**
