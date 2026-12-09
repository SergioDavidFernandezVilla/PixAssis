# Arquitectura de PixAssis

## Ingesta y persistencia

El CLI administrativo acepta URLs y PDFs. `WEBIngestion` extrae Markdown con Crawl4AI y `PDFIngestion` extrae el texto de las páginas con PyPDF2. `LLmIngestion` divide el texto de entrada por palabras con un objetivo de 7.000 caracteres y pide a Groq un objeto JSON con documentos. Sentence Transformers convierte el contenido de esos documentos en vectores. El CLI escribe contenido, embeddings y metadatos en archivos JSON por fuente y actualiza el catálogo del tipo y el índice maestro. En la implementación actual de ambos modos, solo la última fuente exitosa se registra si una invocación procesa varios archivos o URLs.

`RAGService` lee los catálogos web y PDF al arrancar, abre los JSON referenciados y reconstruye un `IndexFlatL2` en memoria. El índice maestro sirve como catálogo agregado y el servicio carga los catálogos por tipo. `HybridFaissStore.save()` puede escribir un `.index` de FAISS y un `.meta` de Python con `pickle` para IDs, metadatos y dimensión. FastAPI construye desde JSON durante el arranque. Los archivos `.meta` son aptos únicamente para orígenes confiables. El método `load()` deserializa con `pickle`.

MongoDB es un almacén independiente para registros de aplicación. Motor accede a `conversations`, con documentos que contienen pregunta, respuesta, usuario, marca temporal, sesión y metadatos. Inicializa índices para `user_id`, `timestamp`, `(user_id ASC, timestamp DESC)` y `session_id`. El campo `expires_at` carece de un índice TTL. Las rutas `ask` no escriben en esa colección. NextAuth usa el adaptador MongoDB con sesiones `database`. React guarda el historial visible en `localStorage`.

## Consulta y streaming

1. `Embedder` codifica la consulta con `all-MiniLM-L6-v2`. El corpus incluido usa vectores de 384 dimensiones.
2. `IndexFlatL2` ejecuta una búsqueda exhaustiva por distancia L2. La configuración de servicio pide 12 candidatos.
3. `cross-encoder/ms-marco-MiniLM-L-6-v2` puntúa cada par consulta–fragmento y reordena los candidatos. El valor predeterminado del servicio devuelve 3.
4. El pipeline compone el contexto. `/api/search` devuelve los fragmentos. `/api/ask` devuelve una respuesta completa y `/api/ask/streaming` emite fragmentos de texto plano por HTTP. React procesa los bytes con `ReadableStream` y `TextDecoder`.

Con `use_reranker=false`, el pipeline usa los resultados de FAISS en su orden original, con distancia L2 y puntuación `1 / (1 + distancia)`. El store devuelve la misma estructura en ambos modos. Las rutas `/api/ask` y `/api/ask/streaming` aceptan el parámetro y el contador del servicio registra solo las consultas que usan el CrossEncoder.

## Concurrencia y ciclo de vida

`RAGService` se inicializa una vez por proceso durante el lifespan de FastAPI. Las tres rutas de consulta usan `run_in_threadpool` para la parte síncrona. En streaming, el thread pool ejecuta `RAGService.ask()` hasta obtener el generador. Después, `StreamingResponse` consume el iterador síncrono para producir el cuerpo. Ambas fases compiten por recursos CPU y el pool. La cancelación de una petición no garantiza que la inferencia nativa en curso se interrumpa.

`POST /api/reload` responde `501` después de las comprobaciones anteriores de identidad de demo y disponibilidad. Un reinicio carga un nuevo snapshot. La publicación de datasets y catálogos usa escrituras JSON directas. Una lectura concurrente puede observar un catálogo parcial y procesos con arranques distintos pueden servir corpus distintos. El índice y los modelos se replican por worker. Usar varias instancias multiplica consumo de memoria y fragmenta el estado de métricas y rate limiting.

`GET /api/health` comprueba el servicio RAG global. El ping de MongoDB registra errores y el arranque no exige su éxito. Health no certifica una conexión activa a MongoDB.

## Observabilidad

`MetricsMiddleware` mide hasta el comienzo de la respuesta, y `MetricsCollector` calcula p95 y p99 sobre hasta 1.000 solicitudes de una ventana de 60 minutos por defecto. Cuenta estados HTTP `>=400` como errores. El historial y los contadores viven por proceso. La métrica del middleware en streaming queda antes de consumir el cuerpo completo. Los promedios internos de RAG incluyen `top_k` solicitado como sustituto de la cantidad recuperada y dejan sin completar la medición por etapas. Los fallos y desconexiones tras enviar cabeceras carecen de contabilización específica.

## Límites conocidos y modelo de amenazas

| Superficie | Límite actual |
| --- | --- |
| Identidad | NextAuth mantiene sesiones web de Google y GitHub. FastAPI usa un stub Bearer de demostración sin validación de tokens ni vínculo con la sesión web. Las lecturas y el borrado individual de conversaciones carecen de verificación de pertenencia. El borrado masivo devuelve `501` y el frontend solo limpia el historial local. |
| Exposición | `/api/stats` y `/api/dashboard` son públicos. `/api/metrics` tiene visibilidad básica anónima y usa la identidad de demo para información detallada. Los límites por IP o identidad son locales al proceso y se aplican a consulta y búsqueda. CORS permite el origen local del frontend. La aplicación está orientada a un entorno de desarrollo confiable. |
| URLs y PDFs | La ingesta por CLI carece de reglas explícitas aplicadas a destinos internos, redirecciones y timeouts de Crawl4AI. La ingesta PDF comprueba existencia y extensión, y carece de cuotas explícitas de tamaño y páginas. El texto se envía a un LLM durante el procesamiento. Los límites de la instrucción y el parseo JSON dejan riesgo de prompt injection desde una fuente. Utiliza fuentes públicas o autorizadas en un entorno aislado. |
| Proveedor y respuesta | La app no aplica el ajuste `TIMEOUT` al cliente Groq. El stream carece de cierre explícito del proveedor ante desconexión, reintento tras el comienzo y un protocolo de error dentro del cuerpo. El prompt permite al modelo usar conocimiento general. La recuperación no garantiza respaldo documental para cada respuesta. |
| Datos y escala | Los JSON y los modelos en memoria crecen con el corpus. El índice plano examina todos los vectores por consulta y el CrossEncoder añade inferencia por candidato. El proyecto carece de métricas de saturación, evaluación de relevancia y pruebas multi-worker. |
