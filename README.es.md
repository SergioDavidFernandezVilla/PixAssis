# PixAssis RAG API

PixAssis convierte PDFs y páginas web en un corpus consultable. Usa **recuperación densa en dos etapas con FAISS y CrossEncoder** y puede transmitir respuestas de Groq como texto plano por HTTP.

[English](readme.md) · [Arquitectura y límites](docs/ARCHITECTURE.md) · [Resultados y metodología](docs/BENCHMARKS.md)

## Arranque local

Prepara Python 3.12 y una instancia local de MongoDB. Desde la raíz, crea el entorno virtual y activa el que corresponda a tu terminal.

Si usas Docker, deja MongoDB en ejecución en otra terminal.

```sh
docker run --rm --publish 127.0.0.1:27017:27017 mongo:7.0
```

```sh
python -m venv .venv
# PowerShell: .venv/Scripts/Activate.ps1
# Bash: source .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0
python -m pip install -r requirements.txt
```

Copia `.env.example` a `.env` y configura `MONGO_URI` y `DB_NAME`. El SDK requiere `GROQ_API_KEY` al construir el cliente. Puedes usar un valor local de prueba para health y búsqueda, que no consultan a Groq. Reserva las credenciales reales para generación o ingesta autorizadas.

```sh
python -m backend.main
```

En otra terminal, consulta el corpus incluido. En PowerShell usa `curl.exe`. El primer arranque puede descargar los modelos.

```sh
curl --fail --silent --show-error http://localhost:8000/api/health
curl --fail --silent --show-error --request POST --get --data-urlencode "question=¿Qué es la inteligencia artificial?" http://localhost:8000/api/search
```

Con acceso autorizado a Groq, prueba el stream de texto.

```sh
curl --no-buffer --fail --request POST --get --data-urlencode "question=¿Qué es la inteligencia artificial?" http://localhost:8000/api/ask/streaming
```

## CLI administrativo

```sh
python -m system_RAG.rag_admin_cli
```

Usa `agregar` para ingestar una URL pública o un PDF de `pdf/`. Para ingesta web, ejecuta primero `crawl4ai-setup`. El CLI envía el texto extraído a Groq y escribe el dataset en `datasets/`. Procesa una fuente por invocación porque el código actual registra solo la última fuente exitosa del lote. Reinicia FastAPI para que lea el nuevo corpus.

Comandos disponibles: `fuentes`, `agregar`, `cambiar`, `modelo`, `info-modelo`, `reranker`, `stats`, `ayuda`, `debug` y `salir`. El CLI interpreta el resto como consultas.

## Frontend

Usa Node.js `>=20.9.0`. Copia `frontend/rag-ui/.env.example` a `frontend/rag-ui/.env.local` y configura MongoDB, el secreto de NextAuth y los proveedores OAuth.

```sh
cd frontend/rag-ui
npm ci
npm run dev
```

La UI usa el puerto `3000` y el hook de streaming llama a la API local en el `8000`. NextAuth gestiona la sesión web. La API conserva un manejo de identidad de demostración y debe mantenerse en un entorno de desarrollo confiable.

## Estado y rendimiento

El índice FAISS se reconstruye desde JSON al arrancar. La ruta de recarga en caliente y el borrado masivo devuelven `501`. El botón para limpiar el historial elimina la copia del navegador.

| Medición local con 58 chunks y 40 muestras | p95 |
| --- | ---: |
| Recuperación en dos etapas | 1234.793 ms |
| `/api/health` con dos streams concurrentes simulados | 1.461 ms |
| `/api/metrics` con dos streams concurrentes simulados | 2.829 ms |
| Primer fragmento ASGI con proveedor simulado | 1212.190 ms |

[Benchmarks](docs/BENCHMARKS.md) documenta el entorno, la metodología y los percentiles completos. Los tiempos de Groq por red quedan pendientes.
