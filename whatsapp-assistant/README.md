# WhatsApp Assistant Framework

Framework completo de asistente de WhatsApp con LLM (Ollama/Gemini/ChatGPT), procesamiento de voz (STT/TTS) e integración con Google Calendar. 100% CLI sin interfaz gráfica.

## Características

- Conexión a WhatsApp vía Baileys (gratuito, basado en QR)
- LLM local con Ollama (o Gemini/ChatGPT opcionalmente)
- Speech-to-Text (STT) con faster-whisper
- Text-to-Speech (TTS) con piper
- Integración completa con Google Calendar (OAuth 2.0)
- Persistencia de conversaciones en SQLite
- Sistema de herramientas extensible
- API webhook con FastAPI
- Logging estructurado con loguru

## Stack Tecnológico

- **Lenguaje**: Python 3.11+
- **Framework web**: FastAPI + Uvicorn
- **LLM**: Ollama (llama3.1:8b por defecto)
- **Base de datos**: SQLite + SQLAlchemy (async)
- **STT**: faster-whisper + ffmpeg
- **TTS**: piper + ffmpeg
- **Conector WhatsApp**: Baileys
- **Calendar**: Google Calendar API (OAuth 2.0)

## Requisitos Previos

### 1. Python 3.11+
```bash
python3 --version  # Debe ser 3.11 o superior
```

### 2. FFmpeg
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install ffmpeg

# macOS
brew install ffmpeg

# Verificar instalación
ffmpeg -version
```

### 3. Ollama
```bash
# Instalar Ollama (Linux/macOS)
curl -fsSL https://ollama.ai/install.sh | sh

# Descargar modelo
ollama pull llama3.1:8b

# Verificar que está corriendo
ollama list

# Iniciar servidor si no está corriendo
ollama serve
```

### 4. Piper TTS
```bash
# Descargar Piper para tu plataforma
# Linux/macOS: https://github.com/rhasspy/piper/releases

# Ejemplo para Linux x64:
wget https://github.com/rhasspy/piper/releases/download/v1.2.0/piper_amd64.tar.gz
tar -xvzf piper_amd64.tar.gz
sudo mv piper /usr/local/bin/

# Descargar modelo de voz en español
mkdir -p models/piper
cd models/piper

# Modelo español (España) - davidfx medium
wget https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx
wget https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx.json

cd ../..

# Verificar
piper --version
```

### 5. Baileys (WhatsApp Connector)
Instala una instancia de Baileys. Opciones populares:
- [WhatsApp-Web.js](https://github.com/pedroslopez/whatsapp-web.js)
- [Baileys API](https://github.com/WhiskeySockets/Baileys)
- [wwebjs-api](https://github.com/chrishubert/whatsapp-api)

Ejemplo con Docker (usa una implementación de Baileys):
```bash
# Clonar repositorio de Baileys API
git clone https://github.com/ookamiiixd/baileys-api.git
cd baileys-api

# Iniciar con Docker
docker-compose up -d

# La API estará disponible en http://localhost:3000
```

### 6. Google Calendar (Opcional)
1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un nuevo proyecto
3. Habilita Google Calendar API
4. Crea credenciales OAuth 2.0 (Desktop app)
5. Descarga el JSON de credenciales como `credentials.json`

## Instalación

### 1. Clonar repositorio
```bash
git clone <repo-url>
cd whatsapp-assistant
```

### 2. Crear entorno virtual
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# o
venv\Scripts\activate  # Windows
```

### 3. Instalar dependencias
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configurar variables de entorno
```bash
cp .env.example .env
nano .env  # o tu editor preferido
```

Edita `.env` con tus configuraciones:
```env
# Servidor
PORT=8000
PUBLIC_BASE_URL=http://localhost:8000

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b

# Baileys
BAILEYS_BASE_URL=http://localhost:3000
BAILEYS_TOKEN=your-token-if-required
BAILEYS_WEBHOOK_PATH=/baileys/webhook

# Google Calendar
GOOGLE_OAUTH_CLIENT_JSON=credentials.json
GOOGLE_TOKEN_JSON=token.json
DEFAULT_CALENDAR_ID=primary

# Audio
STT_MODEL_SIZE=base
PIPER_MODEL_PATH=./models/piper/es_ES-davefx-medium.onnx
```

### 5. Configurar Google Calendar (Primera vez)
```bash
# Coloca tu credentials.json en el directorio raíz
cp /path/to/credentials.json .

# Al iniciar la aplicación por primera vez, se abrirá un navegador
# para autorizar el acceso a tu calendario
```

## Configuración de Baileys

### 1. Iniciar Baileys
```bash
# Si usas Docker
cd baileys-api
docker-compose up -d
```

### 2. Generar QR para WhatsApp
```bash
# Accede a la interfaz de Baileys (según tu implementación)
# Ejemplo: http://localhost:3000

# Escanea el código QR con WhatsApp:
# WhatsApp > Menú > Dispositivos vinculados > Vincular dispositivo
```

### 3. Configurar Webhook
Configura el webhook de Baileys para apuntar a tu servidor:
```bash
# URL del webhook
http://your-server:8000/baileys/webhook

# Si usas ngrok para desarrollo local:
ngrok http 8000
# Usa la URL de ngrok en PUBLIC_BASE_URL
```

Ejemplo de configuración en Baileys:
```bash
curl -X POST http://localhost:3000/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://your-server:8000/baileys/webhook",
    "events": ["message"]
  }'
```

## Uso

### Iniciar el servidor
```bash
# Asegúrate de que Ollama esté corriendo
ollama serve &

# Activa el entorno virtual
source venv/bin/activate

# Inicia la aplicación
python main.py

# O con Uvicorn directamente
uvicorn main:app --host 0.0.0.0 --port 8000
```

El servidor estará disponible en `http://localhost:8000`

### Verificar estado
```bash
curl http://localhost:8000/healthz
# Respuesta: {"status":"ok","service":"whatsapp-assistant"}
```

## Pruebas con cURL

### 1. Mensaje de texto
```bash
curl -X POST "http://localhost:8000/baileys/webhook" \
  -H "Content-Type: application/json" \
  -d '{
    "from": "50688887777",
    "type": "text",
    "text": "¿Qué tengo programado para los próximos 3 días?"
  }'
```

### 2. Listar eventos del calendario
```bash
curl -X POST "http://localhost:8000/baileys/webhook" \
  -H "Content-Type: application/json" \
  -d '{
    "from": "50688887777",
    "type": "text",
    "text": "Muéstrame mis eventos de esta semana"
  }'
```

### 3. Crear evento en calendario
```bash
curl -X POST "http://localhost:8000/baileys/webhook" \
  -H "Content-Type: application/json" \
  -d '{
    "from": "50688887777",
    "type": "text",
    "text": "Agéndame reunión con el equipo mañana a las 2pm por una hora"
  }'
```

### 4. Solicitar respuesta en audio
```bash
curl -X POST "http://localhost:8000/baileys/webhook" \
  -H "Content-Type: application/json" \
  -d '{
    "from": "50688887777",
    "type": "text",
    "text": "Respóndeme con voz: ¿cómo está el clima?"
  }'
```

### 5. Enviar audio (simulado)
```bash
# Nota: En producción, Baileys enviará la URL del audio
curl -X POST "http://localhost:8000/baileys/webhook" \
  -H "Content-Type: application/json" \
  -d '{
    "from": "50688887777",
    "type": "audio",
    "mediaUrl": "https://example.com/audio.ogg"
  }'
```

## Flujo de Audio

### STT (Speech-to-Text)
1. Usuario envía nota de voz por WhatsApp
2. Baileys recibe el audio y envía webhook con `mediaUrl`
3. Sistema descarga el audio (OGG/OPUS)
4. FFmpeg convierte a WAV 16kHz mono
5. faster-whisper transcribe a texto
6. Texto se procesa como mensaje normal

### TTS (Text-to-Speech)
1. Usuario solicita respuesta en audio
2. LLM identifica la solicitud y usa tool `output.audio`
3. Piper genera audio WAV desde texto
4. FFmpeg convierte WAV a OGG/OPUS (compatible con WhatsApp)
5. Audio se envía vía Baileys como nota de voz

## Herramientas (Tools)

El asistente tiene acceso a las siguientes herramientas:

### 1. calendar.list
Lista eventos del calendario para los próximos N días.
```json
{"tool":"calendar.list","args":{"days":7}}
```

### 2. calendar.create
Crea un nuevo evento en el calendario.
```json
{
  "tool":"calendar.create",
  "args":{
    "title":"Reunión importante",
    "start":"2024-01-15T14:00:00-06:00",
    "end":"2024-01-15T15:00:00-06:00",
    "location":"Oficina Central",
    "description":"Revisión de proyecto Q1"
  }
}
```

### 3. output.audio
Genera respuesta en formato de audio.
```json
{"tool":"output.audio","args":{"text":"Hola, este es un mensaje de voz"}}
```

## Agregar Nuevas Herramientas

### 1. Crear módulo de herramienta
```python
# tools/my_tool.py
async def my_tool_function(arg1: str, arg2: int) -> str:
    """Mi nueva herramienta."""
    result = f"Procesado: {arg1} x {arg2}"
    return result
```

### 2. Registrar en main.py
```python
from tools.my_tool import my_tool_function

# En lifespan startup:
tool_registry.register("mytool.action", my_tool_function)
```

### 3. Documentar en prompts/system.md
```markdown
### 4. mytool.action - Mi nueva herramienta
**Formato:**
{
  "tool":"mytool.action",
  "args":{"arg1":"valor","arg2":42}
}
```

## Estructura del Proyecto

```
whatsapp-assistant/
├── .env.example              # Plantilla de variables de entorno
├── README.md                 # Este archivo
├── requirements.txt          # Dependencias Python
├── main.py                   # Aplicación FastAPI principal
├── core/
│   ├── __init__.py
│   ├── config.py            # Configuración y variables de entorno
│   ├── logger.py            # Setup de loguru
│   ├── llm.py               # Cliente LLM (Ollama/Gemini/OpenAI)
│   ├── toolcall.py          # Parsing de tool calls
│   ├── router.py            # Lógica de procesamiento de mensajes
│   └── audio.py             # STT/TTS (faster-whisper, piper)
├── connectors/
│   ├── __init__.py
│   └── whatsapp_baileys.py  # Conector Baileys
├── tools/
│   ├── __init__.py
│   ├── registry.py          # Registro de herramientas
│   └── google_calendar.py   # Integración Google Calendar
├── storage/
│   ├── __init__.py
│   ├── db.py                # Configuración SQLAlchemy
│   └── models.py            # Modelos ORM
└── prompts/
    └── system.md            # Prompt del sistema para el LLM
```

## Base de Datos

SQLite con las siguientes tablas:

### conversations
| Campo      | Tipo    | Descripción                    |
|------------|---------|--------------------------------|
| id         | Integer | PK, autoincremental            |
| user_id    | String  | Teléfono del usuario           |
| is_active  | Boolean | Conversación activa            |
| created_at | DateTime| Fecha de creación              |
| updated_at | DateTime| Última actualización           |

### messages
| Campo            | Tipo    | Descripción                 |
|------------------|---------|-----------------------------|
| id               | Integer | PK, autoincremental         |
| conversation_id  | Integer | FK a conversations          |
| role             | String  | user/assistant/system       |
| content          | Text    | Contenido del mensaje       |
| created_at       | DateTime| Fecha de creación           |

## Configuración Avanzada

### Usar Gemini en lugar de Ollama
```env
USE_GEMINI=true
GEMINI_API_KEY=your-api-key-here
```

### Usar ChatGPT/OpenAI
```env
USE_OPENAI=true
OPENAI_API_KEY=your-api-key-here
```

### Ajustar modelo Whisper
```env
# Opciones: tiny, base, small, medium, large
STT_MODEL_SIZE=small  # Más preciso pero más lento
```

### Cambiar voz de Piper
```bash
# Descargar otras voces desde:
# https://huggingface.co/rhasspy/piper-voices

# Actualizar .env
PIPER_MODEL_PATH=./models/piper/es_MX-ald-medium.onnx
```

## Troubleshooting

### Error: "ffmpeg not found"
```bash
# Instala ffmpeg según tu sistema operativo
# Verifica: ffmpeg -version
```

### Error: "Whisper model download failed"
```bash
# faster-whisper descarga modelos automáticamente
# Asegúrate de tener conexión a internet en el primer uso
```

### Error: "Google Calendar not configured"
```bash
# Verifica que credentials.json existe
# Elimina token.json y vuelve a autorizar
rm token.json
python main.py
```

### Baileys no recibe mensajes
```bash
# Verifica que el webhook esté configurado
# Revisa logs de Baileys
# Asegúrate de que PUBLIC_BASE_URL es accesible desde Baileys
```

### Audio OGG no compatible con WhatsApp
```bash
# Verifica versión de ffmpeg con soporte libopus
ffmpeg -codecs | grep opus
# Debe mostrar: DEA.L. opus
```

## Logs

Los logs se muestran en stdout con formato estructurado:
```
2024-01-15 10:30:45 | INFO     | main:lifespan:45 - Starting WhatsApp Assistant...
2024-01-15 10:30:46 | INFO     | storage.db:init_db:30 - Database initialized successfully
2024-01-15 10:30:47 | INFO     | main:lifespan:58 - Server ready on port 8000
```

Nivel de log configurable en `.env`:
```env
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR
```

## Seguridad

- Las conversaciones se almacenan localmente en SQLite
- Credenciales de Google se guardan en `token.json` (excluir de git)
- Usa `WEBHOOK_SECRET` para validar requests (implementar según necesidad)
- En producción, usa HTTPS (nginx/caddy como reverse proxy)

## Producción

### Con systemd (Linux)
```bash
# Crear servicio
sudo nano /etc/systemd/system/whatsapp-assistant.service
```

```ini
[Unit]
Description=WhatsApp Assistant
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
# Iniciar servicio
sudo systemctl enable whatsapp-assistant
sudo systemctl start whatsapp-assistant
sudo systemctl status whatsapp-assistant
```

### Con Docker
```dockerfile
FROM python:3.11-slim

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    ffmpeg \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Instalar Piper
RUN wget https://github.com/rhasspy/piper/releases/download/v1.2.0/piper_amd64.tar.gz \
    && tar -xvzf piper_amd64.tar.gz \
    && mv piper /usr/local/bin/ \
    && rm piper_amd64.tar.gz

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
```

## Licencia

MIT

## Contribuciones

Las contribuciones son bienvenidas. Por favor:
1. Fork el repositorio
2. Crea una rama para tu feature
3. Commit tus cambios
4. Push a la rama
5. Abre un Pull Request

## Soporte

Para issues y preguntas, abre un issue en el repositorio.
