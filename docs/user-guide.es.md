# Guía de usuario

Esta guía ayuda a iniciar el dashboard, conocer sus secciones, probar el asistente determinista y encontrar los flujos de API y línea de comandos. Describe la implementación actual del repositorio. Los ejemplos ML usan datos sintéticos; no son mediciones ni pronósticos validados de demanda WiFi pública real en Tunja.

## Elija cómo ejecutar el proyecto

Docker Compose es la opción recomendada para comenzar porque inicializa el dataset y los modelos generados antes de iniciar las API y el dashboard. Instale Docker Desktop (Windows/macOS) o Docker Engine y Compose v2 (Linux), inicie el motor y ejecute desde la raíz del repositorio en PowerShell, Terminal o una shell:

```text
git clone https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor.git
cd wifi-tunja-smart-predictor
docker compose up --build
```

La primera ejecución puede tardar más mientras inicializa datos y entrena modelos demostrativos. Cuando los servicios estén saludables, abra:

| Servicio | URL |
| --- | --- |
| Dashboard Streamlit | http://localhost:8501 |
| Referencia interactiva de la API principal | http://localhost:8000/docs |
| Referencia interactiva de la API del asistente | http://localhost:8001/docs |

La imagen apunta a Linux x86-64. Docker Desktop puede emular ese destino en hosts ARM compatibles. El proyecto no ofrece un runtime de modelos nativo separado para Windows; los comandos Python locales requieren Python 3.11 o posterior. El contenedor fijado usa Python 3.12 sobre Linux x86-64.

## Desarrollo local

Use un entorno virtual e instale el proyecto con herramientas de desarrollo. En PowerShell de Windows:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

En una shell de Linux o macOS (la ejecución nativa depende de la resolución de dependencias de cada plataforma; este release no probó de forma independiente todas las distribuciones):

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
```

Genere y prepare datos, y entrene/evalúe solo si desea crear artefactos sintéticos locales:

```sh
python scripts/generate_synthetic_dataset.py
python scripts/prepare_data.py
python scripts/train_model.py
python scripts/evaluate_model.py
```

Inicie cada servicio en una terminal separada desde la raíz del repositorio:

```sh
uvicorn api.main:app --reload --port 8000
uvicorn assistant_api.main:app --reload --port 8001
streamlit run app/dashboard.py
```

Mantenga las dos API activas al usar predicciones de escenarios o chat. `python scripts/initialize_runtime.py` es el inicializador de Docker; en desarrollo local es más fácil revisar por etapas la secuencia de generación/preparación/entrenamiento.

## Secciones del dashboard

| Sección | Qué permite explorar |
| --- | --- |
| Overview | Alcance, disponibilidad de artefactos actuales y enlaces a flujos principales. |
| Live Scenario | Envía un escenario sintético de ubicación/tiempo a la API principal y muestra clasificación, estimación de conexiones, explicación y trazabilidad. |
| Demand Explorer | Filtra y resume observaciones generadas por hora, demanda, zona y campos admitidos. |
| Geospatial Intelligence | Explora ubicaciones simuladas y patrones por zona; las coordenadas no representan un inventario oficial de AP. |
| Scenario Workbench | Compara un caso base con supuestos acotados de capacidad para zonas sintéticas. |
| Network Analysis | Inspecciona indicadores de red generados; no son telemetría en vivo. |
| Model Performance | Consulta resúmenes guardados de evaluación de clasificación/regresión y límites de datos sintéticos. |
| AI Assistant | Acepta preguntas compatibles en inglés y español; usa herramientas deterministas del proyecto, sin servicio LLM. |
| Advanced Prediction | Explora el flujo de predicción existente con contexto adicional permitido. |
| Experiment History | Examina, compara y exporta registros guardados de escenarios/optimizaciones. |
| Experiment Orchestration | Ejecuta candidatos ML sintéticos permitidos y consulta su procedencia persistida. No reemplaza artefactos productivos. |
| Real Connectivity Intelligence | Muestra suscripciones fijas municipales oficiales MinTIC, procedencia, historial de actualización, calidad, periodos y concentración de proveedores. Se mantiene separada del ML sintético y no mide tráfico ni calidad WiFi. |
| About | Presenta diagnósticos sanitizados de arquitectura, contadores operativos e inventario de artefactos ML. Distingue comprobaciones no disponibles de fallos confirmados. |

Los nombres corresponden a `app/dashboard.py`. Las secciones que dependen de datos requieren inicialización válida y, cuando aplica, una instantánea local disponible.

## Probar el asistente

El asistente es determinista y se basa en herramientas del proyecto. No necesita una clave LLM, no ejecuta código enviado por usuarios y no acepta SQL arbitrario. Ejemplos admitidos:

| English | Español |
| --- | --- |
| `How is demand historically?` | `¿Cómo es históricamente la demanda?` |
| `When is demand usually highest?` | `¿Cuándo suele ser más alta?` |
| `Compare two zones.` | `Compara dos zonas.` |
| `What day has the highest demand?` | `¿Qué día tiene mayor demanda?` |
| `Show experiment history.` | `¿Qué muestra el historial de experimentos?` |

También puede preguntar por la sección visible o el escenario actual. Las predicciones y respuestas de demanda se refieren al dataset sintético. Los conteos fijos MinTIC son una fuente descriptiva independiente y no se interpretan como uso WiFi.

## Ejemplos rápidos de API

Las páginas OpenAPI en `/docs` y `/openapi.json` son la referencia para esquemas completos de solicitudes/respuestas. La API principal usa el puerto 8000 y la API del asistente el 8001. Ejemplo de estado:

```sh
curl http://localhost:8000/health
```

```json
{"status":"ok","project":"WiFi Tunja Smart Predictor","version":"1.0.0"}
```

Consultar al asistente:

```sh
curl -X POST http://localhost:8001/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"¿Cómo es históricamente la demanda?"}'
```

La respuesta contiene `answer`, `intent` y campos de fuente/procedencia cuando aplican. Para solicitar un agregado permitido del dataset sintético:

```sh
curl -X POST http://localhost:8001/dataset/query \
  -H 'Content-Type: application/json' \
  -d '{"metric":"count","group_by":["demand_level"],"filters":{"hour":18}}'
```

Los grupos comunes de API principal incluyen `GET /health`, `GET /ready`, `GET /model-info`, `GET /model-diagnostics`, `POST /predict`, `GET /locations`, `POST /scenario/predict`, `POST /evaluation/temporal`, las rutas `/experiments` y `/ml-experiments` de historial/informe/comparación/políticas/gates/auditoría, y `/connectivity` para los registros MinTIC y su procedencia guardada. Consulte la [referencia API en español](api.es.md) para rutas, métodos, parámetros, filtros, errores y ejemplos completos. Swagger muestra el contrato activo de este checkout.

Las rutas de creación `POST` suelen responder HTTP 201; errores de validación, HTTP 422; recursos necesarios no disponibles, HTTP 503; e identificadores guardados inexistentes, HTTP 404. Use el esquema específico en OpenAPI, sin adivinar campos obligatorios. No incluya credenciales ni información personal en las solicitudes de ejemplo.

## Comandos de datos y modelos

Ejecute desde la raíz del repositorio. El generador crea filas sintéticas; la preparación valida y construye características; el entrenamiento guarda modelos locales de clasificación/regresión; la evaluación crea diagnósticos sintéticos. `python scripts/generate_drift_report.py --evaluation-split validation` genera un informe versionado de distribuciones sin reentrenar. La deriva es una señal estadística, no prueba de degradación real.

Actualice datos municipales oficiales de manera explícita con `python scripts/refresh_official_data.py` cuando haya acceso en línea. Usa la fuente existente y la persistencia de instantáneas local. Una instantánea en caché puede estar desactualizada y se etiqueta como tal; un fallo conserva la última válida. Nunca se denomina dato en vivo.

## Verificación offline de exportaciones de auditoría

Verifique una exportación JSON/CSV descargada junto con su manifiesto, sin iniciar la aplicación ni usar red/base de datos:

```powershell
python scripts/verify_audit_export.py exportacion.json exportacion.manifest.json
python scripts/verify_audit_export.py exportacion.csv exportacion.manifest.json --save-history historial-verificaciones.sqlite
python scripts/verify_audit_export.py history summary --store historial-verificaciones.sqlite --format csv
```

El verificador termina con `0` para `VALID`, `1` para `INVALID` y `2` para `UNSUPPORTED` (los errores de historial/almacenamiento también son distintos de cero). El historial es optativo y conserva metadatos de verificación, no filas exportadas. Un digest local válido permite detectar inconsistencias con el manifiesto; no demuestra autenticidad ni almacenamiento invulnerable a cambios. Consulte la [guía de exportación de auditoría](evaluation-audit-export.es.md) para filtros, resúmenes, snapshots y comparaciones.

## Configuración, persistencia y limpieza segura

Los valores predeterminados de Compose funcionan sin `.env`. Los principales ajustes son:

| Variable | Predeterminado | Uso |
| --- | --- | --- |
| `RANDOM_SEED` | `42` | Semilla existente de generación/modelos sintéticos. |
| `LOG_LEVEL` | `INFO` | Nivel de registro de la aplicación. |
| `CORS_ALLOWED_ORIGINS` | Orígenes locales del dashboard | Orígenes de navegador permitidos por la API. |
| `MAIN_API_HOST_PORT`, `ASSISTANT_API_HOST_PORT`, `DASHBOARD_HOST_PORT` | `8000`, `8001`, `8501` | Puertos loopback del host. |
| `MAIN_API_URL`, `ASSISTANT_API_URL` | URL de servicios Compose | Destinos API usados por el servidor dashboard. |
| `EXPERIMENT_DB_PATH`, `OFFICIAL_DATA_DB_PATH` | Rutas internas | Ubicaciones SQLite de experimentos y conectividad oficial. |
| `SOCRATA_APP_TOKEN` | Sin definir | Token opcional de origen; no incluya un token real en la documentación ni lo suba al repositorio. |

La [guía de despliegue](deployment.md) documenta defaults y validaciones completos. Los volúmenes Compose conservan datos/modelos generados, informes, historial de experimentos e instantáneas de conectividad tras `docker compose down`. Haga respaldos mediante el mecanismo de volúmenes Docker adecuado para su host. `docker compose down -v` elimina todos los volúmenes de este proyecto; úselo solo si acepta perder esos recursos locales. No elimina los archivos de código rastreados por Git.

## Solución de problemas

| Síntoma | Primeras comprobaciones |
| --- | --- |
| Servicios no inician | `docker compose ps --all` y luego `docker compose logs runtime-init main-api assistant-api dashboard`. |
| Docker no alcanza el motor | Inicie Docker Desktop/Engine; ejecute `docker info` y `docker compose version`. |
| Dashboard no llega a API | En Compose use `main-api:8000` y `assistant-api:8001`, no `localhost` del contenedor. Revise salud/preparación y puertos ocupados. |
| Modelos/datos no disponibles | Revise inicialización y estado de volúmenes. El entrenamiento local es explícito; la API no reentrena en silencio. |
| Endpoint de conectividad sin datos | Revise historial de actualización/disponibilidad de fuente. La caché puede estar desactualizada; no disponible no significa cero y caché no significa dato en vivo. |
| CLI rechaza archivos de evidencia | Confirme que exportación y manifiesto correspondan y revise el resultado. No edite evidencia para forzar su aceptación. |

Para salud, preparación y recuperación, consulte [despliegue](deployment.md) y [desarrollo Docker](docker-for-developers.md). Las métricas y predicciones de este proyecto usan exclusivamente datos sintéticos. MinTIC describe suscripciones fijas; no mide tráfico, cobertura, calidad, congestión ni saturación WiFi.
