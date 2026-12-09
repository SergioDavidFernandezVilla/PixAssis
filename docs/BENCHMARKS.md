# Benchmarks de PixAssis

## Entorno y reproducción

La referencia de partida es `9e8cf70` con los cambios de esta revisión en el árbol de trabajo. Se usa el corpus web registrado en `datasets/web/sources/web_index.json`, con 2 fuentes, 58 chunks y vectores de 384 dimensiones. El pipeline pide 12 candidatos y devuelve hasta 3. El harness ejecuta en CPU, configura un hilo intraoperación para PyTorch y FAISS y fija el orden de las preguntas. Las cifras no dependen de una clave o cuota de Groq.

Entorno medido el 9 de diciembre de 2026: Windows x64, AMD Ryzen 7 8700G, 16 procesadores lógicos y 55,7 GiB de memoria visible. Python 3.12.16, FastAPI 0.166.0, Starlette 1.10.0, FAISS CPU 1.16.1, NumPy 2.5.5, Sentence Transformers 5.7.0, Transformers 4.57.6, PyTorch 2.8.0+cpu y HTTPX 0.29.0.

Instala `requirements.txt` y el wheel de PyTorch indicado en el [README](../readme.md). Instala `httpx` para el transporte ASGI de las pruebas locales y `pytest` con `pytest-cov` para la suite.

```sh
python -m pip install httpx==0.29.0 pytest==9.2.0 pytest-cov==7.1.0
```

Antes de medir sin red, descarga y cachea los pesos de las revisiones usadas en esta prueba. Conserva `HF_HOME` entre la descarga y las mediciones. En Windows, la descarga secuencial permite usar la caché sin el privilegio de crear enlaces simbólicos.

```python
from huggingface_hub import snapshot_download

models = {
    "sentence-transformers/all-MiniLM-L6-v2": "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    "cross-encoder/ms-marco-MiniLM-L-6-v2": "233902d25c440f23af6f7d6e94d2946bac0bee0a",
}
for name, revision in models.items():
    snapshot_download(
        name,
        revision=revision,
        allow_patterns=("*.json", "*.txt", "model.safetensors", "1_Pooling/config.json"),
        max_workers=1,
    )
```

Para ejecutar también `pytest` sin red, cachea la referencia predeterminada de `sentence-transformers/all-MiniLM-L6-v2` con la misma llamada sin `revision`. El test usa el constructor normal del embedder.

Ejecuta desde la raíz. `--output` permite guardar JSON en un directorio existente. El harness desactiva las barras de progreso de la inferencia. Cada percentil usa interpolación de NumPy y se calcula sobre muestras calentadas del modo correspondiente.

```sh
python -m scripts.benchmark retrieval --samples 40
python -m scripts.benchmark event-loop --samples 40 --concurrency 2
python -m scripts.benchmark stream-mock --samples 40
python -m pytest -q -c system_RAG/pytest.ini system_RAG/tests --cov=backend --cov=system_RAG --cov-report=term
```

### Retrieval local

Cronometra embedding de consulta, búsqueda FAISS, predicción del CrossEncoder y el total de `RAGService.search_only`. Comprueba que el orden reordenado coincide con el calentamiento. El camino denso aislado mide embedding e índice FAISS directos.

### Event loop

Monta el router y el middleware reales en una app ASGI de prueba, con el modelo de embeddings, FAISS y el reranker reales y un generador simulado. Una comprobación de coordinación detiene temporalmente la operación de embeddings en el hilo y exige que `/api/health` y `/api/metrics` terminen antes de liberarla. También verifica el ID del hilo. Las muestras de latencia se toman aparte, sin esa pausa, en reposo y mientras hay lotes concurrentes de búsquedas o streams. El exceso sobre un `asyncio.sleep(0.001)` sirve como aproximación a la demora de planificación del event loop.

### Streaming simulado

La medición llama al handler real de `POST /api/ask/streaming` y registra el primer fragmento de cuerpo ASGI y el retorno de la app al terminar el stream. Incluye routing, middleware, recuperación real y entrega de los fragmentos simulados. La medición se hace dentro del proceso, sin tráfico TCP. Tras calentar ambos modos con las mismas preguntas, cada par repite una pregunta con y sin CrossEncoder y alterna el orden de ejecución entre pares.

### Streaming Groq opcional [FALTA MEDIR]

El modo `stream-groq` se reserva para una ejecución autorizada con una API configurada para Groq. Envía solicitudes HTTP a la API local y mide el primer texto observable por el cliente y la duración completa. El primer texto funciona como aproximación al TTFT e incluye retrieval, transporte y posible buffering. Configura la clave solo en el servidor. Este modo puede consumir cuota y no se ejecutó en esta revisión.

```sh
python -m scripts.benchmark stream-groq --base-url http://localhost:8000 --samples 5
```

## Resultados

Todas las latencias están en milisegundos. Cada renglón usa 40 muestras. El p99 estima el extremo de esta muestra pequeña y sirve para comparar estas ejecuciones locales.

| Retrieval | p50 | p95 | p99 |
| --- | ---: | ---: | ---: |
| Dos etapas, total | 878.891 | 1234.793 | 1259.433 |
| Embedding | 10.280 | 14.531 | 15.411 |
| Búsqueda FAISS | 0.029 | 0.072 | 0.081 |
| Predicción CrossEncoder | 867.781 | 1219.445 | 1249.097 |
| Camino denso aislado, embedding + FAISS | 9.981 | 12.881 | 13.813 |

El orden reordenado coincidió en todas las repeticiones. La construcción del servicio con modelos cacheados tomó 4880.535 ms en el proceso de retrieval. El CrossEncoder concentra la latencia medida en este corpus.

| Event loop y solicitudes ASGI | p50 | p95 | p99 |
| --- | ---: | ---: | ---: |
| `/api/health` en reposo | 1.000 | 1.453 | 1.834 |
| `/api/metrics` en reposo | 1.260 | 1.799 | 2.161 |
| Exceso del temporizador en reposo | 12.043 | 12.816 | 14.267 |
| `/api/health` con búsquedas concurrentes | 0.957 | 1.620 | 1.912 |
| `/api/metrics` con búsquedas concurrentes | 1.659 | 2.161 | 2.563 |
| Exceso del temporizador con búsquedas | 11.367 | 13.853 | 15.785 |
| Búsquedas concurrentes, duración completa | 1180.171 | 1505.188 | 1535.344 |
| `/api/health` con streams concurrentes | 0.841 | 1.461 | 1.569 |
| `/api/metrics` con streams concurrentes | 1.654 | 2.829 | 12.753 |
| Exceso del temporizador con streams | 11.480 | 14.892 | 16.432 |
| Streams concurrentes, duración completa | 1158.645 | 1497.095 | 1515.949 |

La recuperación de streaming se ejecutó en un hilo distinto al del event loop y ambas sondas respondieron mientras el hilo seguía retenido. La medición de carga usó lotes de dos solicitudes. El caso más alto en `/api/metrics` bajo streaming fue de 18.899 ms.

| Corrida inicial de streaming con CrossEncoder y proveedor simulado | p50 | p95 | p99 |
| --- | ---: | ---: | ---: |
| Primer fragmento ASGI | 898.352 | 1212.190 | 1229.335 |
| Finalización ASGI | 898.689 | 1212.706 | 1229.682 |

Los tres procesos devolvieron código de salida `0`. Los JSON agregados de esta ejecución se guardaron en `.cache/retrieval.json`, `.cache/event-loop.json` y `.cache/stream-mock.json`. Ese directorio está excluido del índice de Git.

### Comparación de la ruta real con y sin reranking

Después de corregir `use_reranker=false`, se midió `POST /api/ask/streaming` con **40 solicitudes por modo**, el mismo corpus de 58 chunks y las mismas consultas. Cada solicitud entregó los fragmentos esperados del proveedor simulado y la aplicación contabilizó 40 solicitudes medidas con reranking.

| Modo y medición | p50 (ms) | p95 (ms) | p99 (ms) |
| --- | ---: | ---: | ---: |
| Con reranking, primer fragmento ASGI | 896.287 | 1185.563 | 1209.885 |
| Con reranking, finalización ASGI | 896.685 | 1185.891 | 1210.321 |
| Sin reranking, primer fragmento ASGI | 11.449 | 16.382 | 18.124 |
| Sin reranking, finalización ASGI | 11.766 | 16.969 | 18.520 |

```sh
python -m scripts.benchmark stream-mock --samples 40 --output .cache/stream-reranker-comparison.json
```

La comparación mide latencia local con recuperación real y respuesta simulada. La evaluación de relevancia se documenta a continuación.

### Relevancia con y sin CrossEncoder

Usé los mismos 58 chunks y las mismas revisiones de los modelos. Antes de ejecutar ambos rankings, fijé [10 consultas y sus etiquetas de relevancia](../scripts/fixtures/relevance.json), 5 en español y 5 en inglés. Una sola revisión del contenido identificó 18 pares consulta–chunk relevantes. Se etiquetó un chunk cuando aportaba información directa para responder la consulta. Cada chunk se identificó con `source_id/doc_id` porque los IDs se repiten entre fuentes.

Ambos modos ejecutaron `RAGPipeline.search_only` localmente. FAISS devolvió sus 3 primeros vecinos. En el otro modo, el CrossEncoder reordenó los primeros 12 candidatos de FAISS y devolvió 3. Recall@3 divide los chunks relevantes recuperados entre todos los etiquetados para esa consulta. MRR@3 promedia el inverso de la posición del primer acierto entre los 3 resultados, con valor cero si no hay aciertos. Ambos agregados dan el mismo peso a cada consulta.

| Recuperación | Recall@3 | MRR@3 |
| --- | ---: | ---: |
| FAISS | 0.5417 | 0.5833 |
| FAISS + CrossEncoder | 0.7667 | 0.8500 |
| Diferencia con CrossEncoder | +0.2250 | +0.2667 |

| Consulta | Chunks relevantes | Recall@3 FAISS | Recall@3 con CrossEncoder | RR@3 FAISS | RR@3 con CrossEncoder |
| --- | ---: | ---: | ---: | ---: | ---: |
| `es01` Informática y procesamiento de información | 4 | 0.2500 | 0.5000 | 0.3333 | 1.0000 |
| `es02` Sistema operativo frente a aplicación | 1 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| `es03` Clasificación de periféricos | 1 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| `es04` Aprendizaje y toma de decisiones | 2 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| `es05` Análisis de texto para traducción | 1 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| `en01` Incorporar hechos sin cambiar pesos | 3 | 0.6667 | 0.6667 | 0.5000 | 1.0000 |
| `en02` Representaciones densas y dispersas | 2 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| `en03` Límites de chunks en código y HTML | 1 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| `en04` Respuestas incorrectas con contexto factual | 2 | 0.5000 | 0.5000 | 1.0000 | 0.5000 |
| `en05` Autores y arquitectura original de RAG | 1 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |

El reranking mejoró Recall@3 en 3 consultas y dejó las otras 7 iguales. En `en04`, desplazó el primer acierto del primer al segundo puesto. En `es05`, ambos modos devolvieron cero aciertos. La muestra es pequeña, se diseñó para este corpus y carece de validación independiente de etiquetas. Los resultados miden la recuperación de contexto en estas consultas. La calidad de las respuestas generadas queda pendiente.

```sh
python -m scripts.benchmark relevance --output .cache/relevance.json
```

El JSON conserva los rankings, las etiquetas y las métricas por consulta. La ejecución usó los modelos locales y no invocó generación ni Groq.

## Verificación del proyecto

| Comprobación | Salida observada |
| --- | --- |
| FastAPI con MongoDB desechable 7.0.50 | `GET /api/health` devolvió HTTP 200, 58 chunks y 384 dimensiones. `POST /api/search` devolvió HTTP 200 y 5 resultados. MongoDB tenía 5 índices en `conversations`, incluido `_id`. |
| Pytest con pytest-cov | Antes de corregir la rama sin reranking: `8 passed, 3 warnings`, con 27 % de cobertura de líneas para `backend` y `system_RAG`. Tras la corrección: `10 passed, 3 warnings`, incluidas las regresiones de `/api/ask` y `/api/ask/streaming`. |
| Ruff | 201 hallazgos globales frente a 205 en el commit base. El harness y las pruebas editadas pasaron sin hallazgos. |
| Next.js | `npm run lint` y `npm run build` exitosos con Next.js 16.1.1 y Node.js 24.12.0. El build usó configuración MongoDB de prueba. |
| Git | `git diff --check` y `git diff --cached --check` exitosos. |

## Evidencia pendiente

- **[FALTA MEDIR]** Calidad de respuesta y fundamentación de citas, además de relevancia en un corpus y conjunto de consultas más amplios.
- **[FALTA MEDIR]** Uso de memoria y degradación según tamaño de corpus, arranque en frío sin caché y saturación con otros niveles de concurrencia o múltiples workers.
- **[FALTA MEDIR]** TTFT de Groq por red, fallo del proveedor durante un stream y cancelación del cliente.
