# Referencia de API — WiFi Tunja Smart Predictor

## Servicios y ejemplos de solicitud actuales

El servicio principal escucha en el puerto 8000 y el asistente determinista en el 8001. En Docker, el navegador abre `localhost`, mientras que las llamadas entre servicios usan nombres DNS de Compose. OpenAPI en `http://localhost:8000/docs` y `http://localhost:8001/docs` muestra los esquemas completos actuales y formularios interactivos.

| Servicio y grupo | Operaciones | Respuesta |
| --- | --- | --- |
| Principal: `/health`, `/ready` | Estado/versión del proceso y preparación de recursos. | Estado y versión; preparación devuelve 503 sanitizado si faltan recursos requeridos. |
| Principal: `/model-info`, `/model-diagnostics`, `/evaluation/temporal` | Leer metadatos/diagnósticos o solicitar evaluación temporal acotada. | Procedencia de artefactos/evaluación; la evaluación es sintética. |
| Principal: `/predict`, `/scenario/predict`, `/locations` | Clasificar una fila explícita de características, ejecutar escenario o listar ubicaciones sintéticas admitidas. | Predicción, trazabilidad, aviso o ubicaciones acotadas. |
| Principal: `/experiments` | Crear escenarios/what-if/optimizaciones/robustez; listar, comparar, recuperar y exportar ejecuciones. | Registros e informes de experimentos guardados. |
| Principal: `/ml-experiments` | Crear/listar ejecuciones candidatas; comparar, evaluar gates/políticas e inspeccionar historial e informes de políticas/auditoría. | Metadatos sintéticos persistidos; no promueve modelos productivos. |
| Principal: `/connectivity` | Leer fuentes, análisis MinTIC, comparaciones, calidad, concentración e historial de actualización. | Estadísticas descriptivas oficiales de internet fijo con vigencia/procedencia; falta de datos no equivale a cero. |
| Principal: `/architecture/diagnostics`, `/observability/diagnostics`, `/model-artifacts/inventory`, `/model-runs/comparison`, `/drift/monitor` | Diagnósticos de solo lectura de sistema, servicios, artefactos, comparación de candidatos y deriva sintética. | Estado/metadatos sanitizados; disponibilidad desconocida se distingue de un fallo. |
| Asistente: `/health`, `/ready`, `/suggestions`, `/chat`, `/dataset/query`, `/observability/metrics` | Revisar servicio, sugerencias, preguntar determinísticamente, agregar datos permitidos o inspeccionar métricas del proceso. | Respuesta basada en herramientas o agregado acotado; no se usa LLM. |

Solicitud y respuesta de salud (la versión depende del paquete instalado):

```sh
curl http://localhost:8000/health
```

```json
{"status":"ok","project":"WiFi Tunja Smart Predictor","version":"1.0.0"}
```

Ejemplo de pregunta al asistente:

```sh
curl -X POST http://localhost:8001/chat -H 'Content-Type: application/json' \
  -d '{"message":"¿Cómo es históricamente la demanda?"}'
```

El contrato de respuesta incluye `answer`, `intent`, `sources`, `scenario`, `structured_result` y `session_id`; algunos campos pueden ser nulos. Forma de ejemplo: `{"answer":"<respuesta>","intent":"<intención>","sources":[],"scenario":null,"structured_result":null,"session_id":"<sesión>"}`. El contenido depende de los datos sintéticos disponibles y la intención reconocida.

Consulta agregada permitida, agrupada por nivel sintético de demanda:

```sh
curl -X POST http://localhost:8001/dataset/query -H 'Content-Type: application/json' \
  -d '{"metric":"count","group_by":["demand_level"],"filters":{"hour":18}}'
```

La respuesta contiene `result`, el `disclaimer` de datos sintéticos y la consulta normalizada `query`. Las filas agrupadas incluyen la clave de grupo, agregado y número de filas. Los valores dependen del dataset generado. Columnas/filtros no admitidos o valores inválidos responden HTTP 422. No envíe secretos ni información personal.

Crear una evaluación de candidato sintético (el candidato está permitido y la ejecución se guarda en el historial existente):

```sh
curl -X POST http://localhost:8000/ml-experiments \
  -H 'Content-Type: application/json' \
  -H 'X-Idempotency-Key: guide-run-001' \
  -d '{"task":"classification","model_candidate":"logistic_regression","evaluation_split":"validation","hyperparameters":{"C":1.0}}'
```

La ruta responde HTTP 201 con un registro de experimento: ID generado, estado, configuración normalizada, métricas/procedencia al completar y fallo sanitizado si corresponde. Repetir la clave de idempotencia reutiliza la ejecución. Solo guarda registros de evaluación sintética; no reemplaza artefactos de modelos.

Las secciones siguientes describen rutas de experimentos y flujos ML. Use el documento OpenAPI activo como fuente final para campos obligatorios, límites y modelos de respuesta; esta guía no sustituye la validación de las rutas.

## Rutas de experimentos guardados

| Método y ruta | Comportamiento |
|---|---|
| `POST /experiments/scenarios` | Valida y ejecuta estimaciones para 1–12 zonas sintéticas, aplica planificación determinista de capacidad y guarda el experimento (201). |
| `POST /experiments/what-if` | Ejecuta un caso base y 1–5 alternativas para las mismas zonas y hora; guarda una comparación reproducible (201). |
| `GET /experiments?limit=50&offset=0` | Devuelve una página acotada del historial (límite 1–100). |
| `GET /experiments/{experiment_id}` | Recupera un experimento guardado (404 si no existe). |
| `POST /experiments/compare` | Compara de 2 a 10 registros compatibles en ventana, dataset y huellas del artefacto del modelo (409 si no son compatibles). |
| `GET /experiments/{experiment_id}/report?format=json` | Descarga un informe estructurado; `format=markdown` devuelve un informe legible. |

V8.1 agrega rutas sincrónicas para experimentos ML sintéticos: `POST /ml-experiments`, `GET /ml-experiments?limit=20&offset=0`, `GET /ml-experiments/{experiment_id}` y `GET /ml-experiments/{experiment_id}/report`. La creación define tarea, candidato permitido, partición validation/test e hiperparámetros acotados; `X-Idempotency-Key` opcional hace seguros los reintentos. Las páginas se limitan a 100 registros. Solo se escribe en una tabla aditiva del historial; nunca se modifican artefactos. Consulte la [guía de orquestación de experimentos](experiment-orchestration.es.md).

V8.2 agrega `POST /ml-experiments/compare`, de solo lectura, para comparar de dos a diez IDs únicos. Valida huella del dataset sintético, tarea, objetivo/features, entorno, partición y ventanas cronológicas; devuelve todos los pares con dirección de métricas, diferencias y causas de incompatibilidad. No elige un mejor modelo universal ni escribe en el historial. Consulte la [guía de comparación avanzada de experimentos ML](experiment-comparison.es.md).

V8.3 agrega `POST /ml-experiments/gates`, de solo lectura. Recibe de 2 a 10 IDs únicos, una tarea y criterios únicos `{metric, operator, threshold}`. Clasificación acepta accuracy/precision/recall/F1/ROC-AUC con `gte`; regresión acepta MAE/RMSE con `lte` y R² con `gte`. Cada ejecución devuelve `PASSED`, `FAILED` o `INCONCLUSIVE`, evidencia por criterio y procedencia de dataset/evaluación. Las ejecuciones deben ser compatibles según la tarea, huella sintética, entorno, configuración y ventanas cronológicas de V8.2; las incompatibles quedan inconclusas y no se evalúan los umbrales. Consulte la [guía de gates automáticos de evaluación](experiment-evaluation-gates.es.md).

V8.4 agrega un registro inmutable de políticas reutilizables: `POST /ml-experiments/policies` crea la versión 1; enviar un `policy_id` existente agrega la siguiente versión. `GET /ml-experiments/policies?limit=20&offset=0` lista la última versión de cada perfil; `GET /ml-experiments/policies/{policy_id}` obtiene la última, `?version=n` obtiene una versión exacta y `GET /ml-experiments/policies/{policy_id}/versions` lista sus versiones. `POST /ml-experiments/policies/{policy_id}/versions/{version}/evaluate` recibe `{"experiment_id":"..."}` y genera un informe versionado que identifica política y criterios exactos. Reutiliza la compatibilidad y el motor de umbrales V8.3. Tareas no admitidas, procedencia incompleta o métricas faltantes quedan explícitamente inconclusas. Solo se escribe en la tabla aditiva de políticas; no se modifican experimentos ni modelos. Consulte la [guía del registro reutilizable de políticas](evaluation-policy-registry.es.md).

V8.5 persiste cada respuesta de evaluación de política como ejecución inmutable. `GET /ml-experiments/policy-runs` devuelve paginación acotada (`limit` 1–100, `offset` hasta 100000) y permite filtros exactos `policy_id`, `policy_version`, `experiment_id`, `status` y fechas ISO inclusivas `created_from_utc`/`created_to_utc`. `GET /ml-experiments/policy-runs/{run_id}` devuelve metadatos, evidencia por criterio, procedencia e informe guardado; `GET /ml-experiments/policy-runs/{run_id}/report` descarga el informe JSON. `POST /ml-experiments/policy-runs/compare` recibe `left_run_id` y `right_run_id`. Exige el mismo experimento e ID de política, tarea, huella sintética, partición/ventana, versión del evaluador y métricas/operadores; las versiones de umbrales pueden diferir. Los contextos incompatibles incluyen motivos y no muestran comparación de criterios; evidencia métrica ausente produce `PARTIAL`. Consulte [historial y comparación de ejecuciones de políticas](evaluation-policy-registry.es.md).

V8.6 crea un evento de auditoría privado en la misma transacción que cada nueva ejecución de política. `GET /ml-experiments/policy-audit` ofrece paginación acotada y filtros opcionales `policy_id`, `policy_version`, `experiment_id`, `outcome`, `execution_source`, `created_from_utc` y `created_to_utc`; cada elemento incluye el estado de verificación. `GET /ml-experiments/policy-runs/{run_id}/audit/verify` verifica por ID de ejecución, incluso si falta el evento. `GET /ml-experiments/policy-audit/{audit_id}/verify` verifica por ID de auditoría. Los estados son `VERIFIED`, `INVALID` o `UNVERIFIABLE`. El digest SHA-256 cubre el JSON canónico del evento y el verificador comprueba campos indexados y la ejecución/informe relacionado. Detecta inconsistencias locales, pero no garantiza autenticidad criptográfica ni impide que un operador privilegiado reescriba ambos registros y digests. Las ejecuciones V8.5 no se completan retroactivamente y quedan `UNVERIFIABLE`. Consulte la [guía de auditoría de evaluaciones](evaluation-audit-trail.es.md).

V8.7 agrega `GET /ml-experiments/policy-audit/export.json` y `GET /ml-experiments/policy-audit/export.csv`. Ambos reutilizan los filtros V8.6 (`policy_id`, `policy_version`, `experiment_id`, `outcome`, `execution_source` y límites UTC inclusivos), pero omiten deliberadamente la paginación del historial e incluyen todos los eventos coincidentes en orden determinista descendente por fecha y ascendente por ID de auditoría. JSON incluye versión de esquema, fecha de generación, filtros aplicados, cantidad de registros y campos permitidos de evento/procedencia. CSV usa una fila de metadatos seguida de filas de auditoría, incluso para resultados vacíos. Las respuestas establecen nombres de archivo y tipos de contenido apropiados. Rangos de fechas inválidos devuelven HTTP 422. Las exportaciones incluyen estados de verificación y digests originales sin cambiar los datos guardados; no serializan propiedades desconocidas. Se mantienen los límites del digest descritos arriba. Consulte la [guía de exportación de evidencias](evaluation-audit-export.es.md).

V8.8 agrega `GET /ml-experiments/policy-audit/export.manifest.json?export_format=json|csv`, que devuelve un manifiesto descargable con versión de esquema, formato, fecha de generación, cantidad, filtros, identificador de canonicalización y SHA-256 del arreglo `records` analizado canónicamente. El dashboard genera cada manifiesto a partir de los bytes exactos descargados y ofrece descargas separadas para manifiestos JSON y CSV. La verificación CLI offline se ejecuta con `python scripts/verify_audit_export.py <archivo-exportado> <archivo-manifiesto>`. No usa base de datos ni red; comprueba metadatos/estructura y digest; sale con 0=`VALID`, 1=`INVALID`, 2=`UNSUPPORTED`. La canonicalización ordena recursivamente claves de objetos y usa JSON UTF-8 compacto, preservando el orden del arreglo; no calcula sobre puntuación CSV ni espacios JSON. El digest del manifiesto es una comprobación local de consistencia, no prueba de autenticidad ni almacenamiento invulnerable a cambios. Consulte la [guía de verificación offline de exportaciones](evaluation-audit-export.es.md).

V8.9 agrega al mismo CLI offline un catálogo SQLite local y optativo: use `--save-history historial.sqlite` al verificar y luego `history list --store historial.sqlite` o `history show <id-verificacion> --store historial.sqlite`. Este catálogo es persistencia local del CLI, no una API HTTP ni un sistema de eventos de auditoría. Consulte la guía de exportación para filtros, paginación, esquema y errores.

V8.10 agrega `history summary --store historial.sqlite` para agrupar metadatos guardados por resultado y formato. Acepta `--result`, `--from-utc` y `--to-utc`, devuelve JSON determinista con la cantidad coincidente y el rango de fechas y usa SQLite en modo de solo lectura. No informa rendimiento de modelos ni redes. Consulte la guía de exportación para ver el esquema JSON y ejemplos.

V8.11 conserva JSON como formato predeterminado del resumen y agrega `--format csv`; `--output ARCHIVO` escribe opcionalmente el formato seleccionado en un archivo UTF-8. El CSV tiene columnas y orden de filas fijos y representa valores opcionales ausentes con celdas vacías. Sigue siendo un comando CLI local offline, no un endpoint API.

V8.12 agrega el comando CLI offline `history check --store ARCHIVO` con filtros opcionales `--result`, `--from-utc` y `--to-utc`. Genera JSON determinista y termina con `0`=`CONSISTENT`, `1`=`INCONSISTENT` o `2`=`INDETERMINATE`. Es una comparación de agregados locales de solo lectura, no un endpoint de auditoría criptográfica.

V8.13 agrega snapshots locales por CLI: `history snapshot --store ARCHIVO [filtros]` guarda un resumen agregado inmutable; `history snapshots list|show` valida y consulta snapshots; `history snapshots compare ID ID` compara solo alcances de filtros normalizados idénticos. Es persistencia local offline, no un endpoint HTTP. Los digests SHA-256 detectan inconsistencias locales, pero no prueban autenticidad. Consulte la guía de exportación de auditoría.

V8.14 agrega `history snapshots diagnostics --store ARCHIVO [--older-than-days N]` de solo lectura. Informa estados de validación agregados, conteos por esquema, marcas de tiempo y vista previa de antigüedad sin modificaciones. Un catálogo ausente/no disponible devuelve código `2`; un diagnóstico completado devuelve `0`, incluso si encuentra hallazgos. Consulte la guía de exportación para campos y límites.

V8.15 conserva JSON como formato predeterminado y admite `--format json|csv`, `--output ARCHIVO` o salida estándar. CSV usa columnas escalares fijas y orden determinista. Los archivos se crean en modo exclusivo; no se sobrescriben y la carpeta padre debe existir. Consulte la guía de exportación.

V8.16 agrega `history snapshots compare-reports INFORME_A INFORME_B [--output ARCHIVO]` offline para diagnósticos JSON/CSV exportados. Normaliza ambos formatos, valida esquema/evidencia requerida y devuelve comparaciones escalares deterministas de valores agregados, eliminados, cambiados, iguales y no disponibles. Código `1` indica evidencia incompatible; no usa base de datos ni red. Consulte la guía de exportación.

V8.17 agrega códigos estructurados y campos identificadores en los motivos de incompatibilidad. Los errores de lectura evitan mostrar rutas locales; consulte la guía de exportación.

V8.18 agrega `--format json|csv|markdown` a la comparación offline; JSON sigue siendo el predeterminado. Consulte la guía de exportación para las columnas CSV y reglas de archivos.

La API principal corre en el puerto 8000; Swagger está disponible en `/docs`.

- `GET /architecture/diagnostics` devuelve responsabilidades de componentes y comprobaciones de estado sanitizadas. Distingue servicios sin verificar/datos no disponibles de fallos confirmados. No inspecciona el estado del daemon Docker; consulte la [guía de arquitectura](architecture.md).
- `GET /model-artifacts/inventory` devuelve disponibilidad de clasificador/regresor, metadatos registrados de entrenamiento/evaluación, huellas SHA-256 actuales y registradas y estado de compatibilidad. Es de solo lectura y no vuelve a entrenar ni modifica artefactos; consulte la [guía del inventario de artefactos ML](model-artifact-inventory.md).
- `GET /model-runs/comparison` compara filas persistidas de candidatos dentro de la tarea de clasificación o regresión, informa diferencias de métricas frente al modelo seleccionado, procedencia de modelo/dataset/artefacto y ventanas temporales compartidas, y marca la evidencia como `VALID`, `PARTIAL`, `INCOMPATIBLE` o `UNAVAILABLE`. Nunca compara métricas de clasificación con métricas de regresión. Solo se conserva la tabla de candidatos más reciente; no es un archivo histórico de entrenamientos. Consulte la [guía de comparación de ejecuciones ML](model-run-comparison.es.md).
- `GET /drift/monitor?evaluation_split=validation|test` compara las features sintéticas permitidas del entrenamiento con la partición cronológica de evaluación seleccionada y devuelve PSI/variación total, faltantes, categorías nuevas, huellas y umbrales por feature. El endpoint calcula sin escribir. `scripts/generate_drift_report.py --evaluation-split validation|test` guarda explícitamente un informe JSON versionado. Excluye objetivos/columnas futuras y registros oficiales MinTIC; consulte [Monitoreo de deriva sintética](synthetic-drift-monitoring.es.md).
- `GET /observability/diagnostics` devuelve totales locales del proceso de solicitudes/errores de la API principal, estados HTTP y duraciones por ruta, y comprueba disponibilidad/preparación del asistente; si responde, incluye sus métricas agregadas. La API del asistente expone `GET /observability/metrics` para esa comprobación interna. Los contadores se reinician cuando reinicia cada proceso; no se guardan cuerpos ni cabeceras sensibles. Consulte [Observabilidad](observability.md).

## Evaluación temporal V6.3.0

`POST /evaluation/temporal` ajusta copias de los pipelines de clasificación y regresión en 2–5 ventanas cronológicas expansivas, con un mínimo de 100 filas de entrenamiento y 20 de prueba por defecto. La solicitud puede definir `min_train_rows` (2–50.000), `min_test_rows` (2–10.000) y entre 1 y 12 variables de entrada. La respuesta JSON versionada incluye límites, métricas, comparaciones de distribución sintética, huellas SHA-256 del dataset y artefactos y limitaciones. Use `POST /evaluation/temporal?report_format=markdown` para un resumen legible. Solo son datos sintéticos; las diferencias no prueban deterioro ni deriva real. Consulte la [guía de evaluación temporal](temporal-evaluation.es.md).

## Crear una optimización

`POST /experiments/optimize` valida y guarda un problema de asignación de conexiones enteras para entre una y doce zonas sintéticas. La solicitud incluye `name`, `datetime`, `objective`, `total_budget_connections` (0–100 000), `max_allocation_steps` (1–100 000) y `zones`. Cada zona incluye `zone_id`, `capacity_connections` y, opcionalmente, asignación de referencia y límites mínimos/máximos. El objetivo ponderado `MINIMIZE_WEIGHTED_DEFICIT` exige un `priority_weight` positivo por cada zona; el objetivo `MINIMIZE_TOTAL_DEFICIT` rechaza pesos.

Ejemplo ilustrativo, solo con valores sintéticos:

```json
{
  "name": "Asignación ilustrativa",
  "datetime": "2025-01-01T12:00:00",
  "objective": "MINIMIZE_TOTAL_DEFICIT",
  "total_budget_connections": 3,
  "zones": [
    {"zone_id": "zona_sintetica_a", "capacity_connections": 3},
    {"zone_id": "zona_sintetica_b", "capacity_connections": 4}
  ]
}
```

Una solicitud válida devuelve HTTP 201 y el registro guardado en el mismo almacén SQLite existente. Zona desconocida: 422. Artefactos de modelo no disponibles: 503. Las respuestas conservan el identificador de solicitud `X-Request-ID`; los mensajes de error son sanitizados.

## Recuperar y exportar

V6.2.0 agrega `POST /experiments/robustness` para una optimización guardada. Acepta rangos inclusivos acotados de multiplicador sintético (0,25–2; hasta 6 valores totales incluyendo la referencia 1,0), presupuesto (0–100 000; hasta 20 valores totales incluyendo el presupuesto padre), máximo 100 evaluaciones y máximo 10 000 pasos del optimizador por caso. Modifica una zona a la vez y barre presupuesto por separado; incluye las referencias originales si faltan en los rangos. Separa el puntaje de la asignación original bajo cada supuesto del resultado reoptimizado. La integridad incompleta del padre no se marca como verificada. Esta función se publicó en V6.2.0. Consulte [sensibilidad y robustez](robustness.es.md).

Use `GET /experiments?limit=50&offset=0` (límite 1–100), `GET /experiments/{id}` y `GET /experiments/{id}/report?format=json|markdown`. El informe JSON incluye `optimization_analysis` desde el esquema 1.3 y agrega `robustness_analysis` en esquema 1.4; ejecuciones anteriores siguen legibles con campos aditivos nulos. La recuperación no vuelve a ejecutar el predictor ni el análisis.

## Conectividad oficial (V7.5.0)

- `GET /connectivity/sources` devuelve las fuentes oficiales registradas y su estado de integración.
- `GET /connectivity/tunja` devuelve el análisis municipal de la última instantánea MinTIC válida guardada, su vigencia y procedencia. Responde 503 cuando no existe una instantánea válida.
- `GET /connectivity/refresh/latest` devuelve por separado el último intento, el último intento exitoso y el estado de la instantánea local. El estado siempre se identifica como `cached_local`, `stale_cached` o `unavailable`; nunca afirma que sean datos en vivo.
- `GET /connectivity/refresh/history?limit=20&offset=0` devuelve intentos en orden descendente con total y paginación por desplazamiento (`limit` 1–100; `offset` desde cero). Cada fila incluye fecha/hora, fuente, éxito/fallo, filas recuperadas cuando se conocen, periodo informado, validación, tipo de error sanitizado e ID del lote asociado.
- `GET /connectivity/tunja/compare?baseline_period=2025-Q1&comparison_period=2026-Q1` compara dos periodos presentes en la instantánea validada. Devuelve total de accesos informados, agregados por proveedor y tecnología, y categorías de bandas de bajada/subida con diferencias absolutas y porcentuales válidas. Si falta un periodo, devuelve `period_unavailable`; no rellena categorías ausentes con cero y omite el porcentaje cuando la base es cero. La respuesta incluye vigencia de la instantánea y procedencia.
- `GET /connectivity/tunja/quality` informa filas recuperadas y aceptadas, campos de origen requeridos ausentes, duplicados exactos, cobertura de periodos observados, periodos incompletos, disponibilidad por indicador, estado de validación y procedencia. Los valores vacíos se informan como faltantes, no como cero; una instantánea no disponible produce 503. Incluye el estado de la instantánea/caché y nunca la presenta como consulta en vivo.
- `GET /connectivity/tunja/concentration?reporting_period=2025-Q1` informa participaciones por proveedor, proveedor líder y su participación, cantidad de proveedores y HHI de 0 a 10 000 para un periodo disponible. Usa filas fuente MinTIC únicas preservadas, incluye procedencia de la instantánea y devuelve estados explícitos de no disponibilidad ante datos incompletos/inválidos o total cero. La medida describe únicamente conteos de suscripciones fijas.
- La actualización se inicia de forma controlada con `python scripts/refresh_official_data.py`; no se agregó una ruta pública de mutación.

Solo se integran accesos fijos MinTIC de `hwrp-3su3`. Los intentos se guardan en una tabla aditiva de la base SQLite local existente; las bases anteriores sin historial devuelven una lista vacía hasta el siguiente intento de actualización. Un fallo conserva la última instantánea válida. Consulte [datos oficiales de conectividad](official-connectivity.es.md) para metodología, límites y separación entre datos sintéticos y reales.

La demanda usada es una estimación fija del regresor para conexiones sintéticas de la próxima hora. El optimizador no modifica ni vuelve a entrenar modelos. La optimalidad solo se demuestra para los objetivos aditivos de déficit y las restricciones declaradas; si se alcanza el límite de pasos, se indica que la optimalidad no está probada. Consulte la [metodología de optimización](optimizacion.md) y [experimentos](experiments.md).

V8.19 agrega comparación local acotada JSON/CSV en el dashboard, filtros y descargas en los tres formatos. Las cargas no se persisten ni se envían a servicios externos.
