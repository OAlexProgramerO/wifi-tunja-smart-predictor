## V10.0.0 — Stable portfolio release

Publishes package/Docker version 1.0.0 after the five documented 0.9.x foundation releases. Consolidates the architecture, data/ML lifecycle, bilingual onboarding, API, operations, security limitations, and final acceptance gates. No prediction or model behavior changed. Stability refers to the versioned software and its documented portfolio scope; it does not claim public-production readiness or real-world forecast validity. ML results remain synthetic and MinTIC data remains separate descriptive fixed-internet information.

## V10.0.0 — Release estable de portafolio

Publica el paquete/imagen Docker 1.0.0 después de los cinco releases base 0.9.x documentados. Consolida arquitectura, ciclo de datos/ML, inicio bilingüe, API, operaciones, límites de seguridad y compuertas de aceptación. No cambia predicciones ni modelos. Estabilidad se refiere al software versionado y al alcance de portafolio documentado; no afirma preparación para producción pública ni validez de pronósticos reales. Los resultados ML siguen siendo sintéticos y MinTIC permanece separado como dato descriptivo de internet fijo.

## V9.5.0 — Quality, security, and stable-release readiness

Adds English/Spanish release-readiness guides and a gate checklist for the 1.0.0 cycle. The runtime lock updates `opentelemetry-api` from 1.45.1 to 1.45.2 after pip-audit identified CVE-2026-126360; a follow-up audit found no known vulnerabilities in the runtime lock. Docker Compose configuration is locally valid, but this host cannot reach its Docker Engine; container smoke/persistence evidence must come from the exact-commit CI run. No prediction behavior changed. Python/Docker package version: 0.9.5.

## V9.5.0 — Calidad, seguridad y preparación de versión estable

Agrega guías bilingües de preparación y una lista de compuertas para el ciclo 1.0.0. El lock runtime actualiza `opentelemetry-api` de 1.45.1 a 1.45.2 tras detectar pip-audit CVE-2026-126360; la nueva auditoría no encontró vulnerabilidades conocidas en el lock runtime. Compose se valida localmente, pero este equipo no accede al motor Docker; la evidencia de smoke/persistencia debe proceder de CI para el commit exacto. No cambió la predicción. Versión del paquete Python/Docker: 0.9.5.

## V9.4.0 — User guide, API, and operations

Adds equivalent English/Spanish onboarding guides for existing dashboard sections, assistant examples, API entry points, local and Docker startup, command-line workflows, configuration, persistent storage, safe cleanup, and troubleshooting. Expands the API reference with route groups and request/response examples. No application behavior changed. Python/Docker package version: 0.9.4.

## V9.4.0 — Guía de usuario, API y operaciones

Agrega guías equivalentes en inglés/español para secciones del dashboard, ejemplos del asistente, grupos API, inicio local/Docker, CLI, configuración, almacenamiento persistente, limpieza segura y solución de problemas. Amplía la referencia API con rutas y ejemplos de solicitud/respuesta. No cambia el comportamiento de la aplicación. Versión del paquete Python/Docker: 0.9.4.

## V9.3.0 — Synthetic data and ML lifecycle

Documents the generated dataset schema and quality checks, feature and target boundaries, chronological training/evaluation, metrics and interpretation, artifact provenance, experiment evidence, and drift scope. All ML examples remain synthetic and are not evidence of real-world Tunja WiFi forecast validity. Python/Docker package version: 0.9.3.

## V9.3.0 — Datos sintéticos y ciclo de vida ML

Documenta el esquema y control de calidad del dataset generado, límites entre características y objetivos, entrenamiento/evaluación cronológicos, métricas, procedencia de artefactos, evidencia experimental y alcance de la deriva. Los ejemplos ML usan datos sintéticos y no validan pronósticos de WiFi real en Tunja. Versión del paquete Python/Docker: 0.9.3.

## V9.2.0 — Architecture and technical documentation

Documents actual module responsibilities, Compose services and volume permissions, scenario/assistant/ML/official-data request lifecycles, persistence separation, API route groups, error handling, and dependency/configuration sources. Python/Docker package version: 0.9.2.

## V9.2.0 — Documentación técnica y de arquitectura

Describe responsabilidades de módulos, servicios y permisos de volúmenes Compose, ciclos de solicitud, separación de persistencia, grupos de rutas API, errores y fuentes de configuración/dependencias. Versión del paquete Python/Docker: 0.9.2.

## V9.0.0 — Unified operational overview

Adds an Overview workflow map linking existing scenario analysis, synthetic evaluation, drift, experiment history, and local evidence tools. It preserves existing services and clearly separates official MinTIC descriptive data. Product V9.0.0 maps to Python/Docker 0.9.0.

## V9.0.0 — Resumen operativo integrado

Agrega un mapa de flujos en Overview que conecta análisis de escenarios, evaluación sintética, deriva, historial de experimentos y herramientas de evidencia local. Reutiliza servicios y mantiene separados los datos descriptivos oficiales MinTIC. V9.0.0 corresponde a Python/Docker 0.9.0.

## V8.19.0 — Dashboard diagnostics comparison

Adds a bounded Streamlit workflow to compare two local JSON/CSV reports, inspect filtered differences, and download JSON/CSV/Markdown. Uploaded content is not persisted or sent to external services. Product V8.19.0 maps to Python/Docker 0.8.19.

## V8.19.0 — Comparación de diagnósticos en el dashboard

Agrega un flujo Streamlit acotado para comparar informes JSON/CSV locales, filtrar diferencias y descargar JSON/CSV/Markdown. El contenido no se persiste ni se envía a servicios externos. V8.19.0 corresponde a Python/Docker 0.8.19.

## V8.18.0 — Multi-format comparison reports

Adds stable CSV and readable Markdown renderers for offline diagnostics comparisons; JSON remains canonical/default. Output files are created exclusively and never overwrite inputs. Product V8.18.0 maps to Python/Docker 0.8.18.

## V8.18.0 — Informes de comparación en varios formatos

Agrega CSV estable y Markdown legible para comparaciones offline; JSON sigue como formato canónico/predeterminado. Los archivos de salida se crean en modo exclusivo y nunca sobrescriben los informes de entrada. V8.18.0 corresponde a Python/Docker 0.8.18.

## V8.17.0 — Diagnostics comparison reliability

Strengthens offline diagnostics report comparison with structured compatibility findings, field-level reason codes, and safer input errors that do not reveal local paths. JSON and CSV comparisons remain read-only and deterministic. Product V8.17.0 maps to Python/Docker 0.8.17.
## V8.17.0 — Confiabilidad de comparación de diagnósticos

Refuerza la comparación offline con hallazgos estructurados de compatibilidad, códigos de motivo por campo y errores de entrada más seguros que no revelan rutas locales. La comparación JSON/CSV sigue siendo determinista y de solo lectura. V8.17.0 corresponde a Python/Docker 0.8.17.
## V8.16.0 — Offline snapshot diagnostics report comparison

Adds offline comparison of exported diagnostics JSON/CSV reports. Both formats normalize to allowlisted scalar fields; reports include compatibility, added/removed/changed/unchanged/unavailable values, and source metadata. Missing evidence is not treated as zero. The command is read-only and does not use SQLite or a network. Product V8.16.0 maps to Python/Docker 0.8.16.

## V8.16.0 — Comparación offline de informes de diagnóstico de snapshots

Agrega comparación offline de informes JSON/CSV exportados. Ambos formatos se normalizan a campos escalares permitidos; el informe incluye compatibilidad, valores agregados/eliminados/cambiados/iguales/no disponibles y metadatos de origen. La evidencia faltante no se considera cero. El comando es de solo lectura y no usa SQLite ni red. V8.16.0 corresponde a Python/Docker 0.8.16.

## V8.15.0 — Snapshot diagnostics report export

Adds deterministic JSON and normalized CSV export for existing read-only snapshot diagnostics, to stdout or a new output file. Existing files are not overwritten; CSV uses stable scalar columns and row order. Exports reuse the existing diagnostics calculation and do not modify SQLite. Product V8.15.0 maps to Python/Docker 0.8.15.

## V8.15.0 — Exportación del informe de diagnóstico de snapshots

Agrega exportación determinista JSON y CSV normalizado para los diagnósticos existentes de solo lectura, hacia salida estándar o un archivo nuevo. No sobrescribe archivos; CSV usa columnas escalares y filas estables. La exportación reutiliza el cálculo existente y no modifica SQLite. V8.15.0 corresponde a Python/Docker 0.8.15.

## V8.14.0 — Verification snapshot storage diagnostics

Adds a read-only history snapshots diagnostics CLI report using the existing snapshot validator and canonical digest. It reports validation/schema counts, available UTC creation range, privacy-safe findings, and an optional non-destructive age preview. Missing catalogs are distinguished from empty catalogs; local digest validity does not imply authenticity. Product V8.14.0 maps to Python/Docker 0.8.14.

## V8.14.0 — Diagnósticos del almacenamiento de snapshots de verificación

Agrega el informe CLI de solo lectura history snapshots diagnostics, reutilizando el validador de snapshots y el digest canónico existentes. Informa conteos de validación/esquema, rango UTC disponible, hallazgos privados y una vista previa de antigüedad no destructiva. Distingue catálogos ausentes de catálogos vacíos; un digest local válido no implica autenticidad. V8.14.0 corresponde a Python/Docker 0.8.14.

## V8.14.0 — Verification snapshot storage diagnostics

Adds a read-only `history snapshots diagnostics` CLI report using the existing snapshot validator and canonical digest. It reports validation/schema counts, available UTC creation range, privacy-safe findings, and an optional non-destructive age preview. Missing catalogs are distinguished from empty catalogs; local digest validity does not imply authenticity. Product V8.14.0 maps to Python/Docker 0.8.14.

## V8.14.0 — Diagnósticos del almacenamiento de snapshots de verificación

Agrega el informe CLI de solo lectura `history snapshots diagnostics`, reutilizando el validador de snapshots y el digest canónico existentes. Informa conteos de validación/esquema, rango UTC disponible, hallazgos privados y una vista previa de antigüedad no destructiva. Distingue catálogos ausentes de catálogos vacíos; un digest local válido no implica autenticidad. V8.14.0 corresponde a Python/Docker 0.8.14.

## V8.13.0 — Persisted verification history summary snapshots

Adds optional immutable aggregate snapshots in the existing local verification-history SQLite store, with normalized filters, UTC timestamps, canonical SHA-256 consistency digests, list/show, and compatibility-checked comparison. Older stores remain readable; snapshots contain no source rows or filenames. Digests do not prove authenticity or prevent privileged rewriting. Product V8.13.0 maps to Python/Docker 0.8.13.

## V8.13.0 — Snapshots persistidos del resumen del historial de verificaciones

Agrega snapshots agregados e inmutables opcionales en el SQLite local existente, con filtros normalizados, marcas UTC, digests SHA-256 canónicos, consulta y comparación con validación de compatibilidad. Los almacenes anteriores siguen siendo legibles; los snapshots no contienen filas de origen ni nombres de archivo. Los digests no prueban autenticidad ni evitan reescrituras privilegiadas. V8.13.0 corresponde a Python/Docker 0.8.13.

# Changelog

## V8.12.0 — Verification History Summary Integrity Checks

Adds read-only `history check` to compare summary-service aggregates against a fresh recomputation from matching verification metadata using the same result/date filters. Reports deterministic JSON outcomes `CONSISTENT`, `INCONSISTENT`, or `INDETERMINATE` with machine-readable findings; it never repairs or changes history. This checks local summary consistency only, not authenticity or tamper-proof storage. Product V8.12.0 maps to Python/Docker `0.8.12`; verification history remains separate from synthetic ML metrics and official MinTIC descriptive data.

Agrega `history check` de solo lectura para comparar agregados del servicio de resumen con un recálculo a partir de metadatos coincidentes y los mismos filtros de resultado/fecha. Devuelve JSON determinista con `CONSISTENT`, `INCONSISTENT` o `INDETERMINATE` y hallazgos legibles por máquina; nunca repara ni modifica el historial. Comprueba solo consistencia local, no autenticidad ni almacenamiento invulnerable. V8.12.0 corresponde a Python/Docker `0.8.12`; el historial permanece separado de métricas ML sintéticas y datos descriptivos oficiales MinTIC.

## V8.11.0 — CSV Export for Verification History Summaries

Adds opt-in CSV output to the existing read-only history summary CLI while keeping deterministic JSON as the default. CSV has fixed columns, UTF-8 encoding, LF endings, stable summary/result/format row order, and empty cells for unavailable optional values. Supports the same filters and optional file output; it exports aggregate metadata only. Product V8.11.0 maps to Python/Docker `0.8.11`; counts are local verification outcomes, not model/WiFi performance or proof of authenticity.

Agrega salida CSV opcional al CLI existente de resumen de historial de solo lectura y conserva JSON determinista como predeterminado. CSV usa columnas fijas, UTF-8, finales LF, orden estable de filas resumen/resultado/formato y celdas vacías para valores opcionales ausentes. Admite los mismos filtros y archivo de salida opcional; solo exporta metadatos agregados. V8.11.0 corresponde a Python/Docker `0.8.11`; los conteos son resultados locales, no rendimiento del modelo/WiFi ni prueba de autenticidad.

## V8.10.0 — Verification History Summary Reports

Adds read-only, deterministic JSON summaries over saved V8.9 verification history. The CLI groups matching metadata by result and available export format, reports missing format metadata, matched total, and time range, and accepts result/date filters. It never exposes record contents or changes stored history. Summary counts do not represent model quality, WiFi performance, or service reliability. Product V8.10.0 maps to Python/Docker `0.8.10`; synthetic ML verification history stays separate from official MinTIC descriptions.

Agrega resúmenes JSON deterministas y de solo lectura sobre el historial V8.9 guardado. El CLI agrupa metadatos coincidentes por resultado y formato disponible, informa formatos faltantes, total y rango de fechas, y acepta filtros de resultado/fecha. Nunca expone el contenido de registros ni modifica el historial. Los conteos no representan calidad del modelo, rendimiento WiFi ni confiabilidad del servicio. V8.10.0 corresponde a Python/Docker `0.8.10`; el historial de verificaciones ML sintéticas sigue separado de las descripciones oficiales MinTIC.

## V8.9.0 — Audit Verification History

Adds opt-in local SQLite history for offline export verifications. The CLI can save a verification and list, filter, paginate, or inspect metadata-only records with deterministic JSON output. History stores the verification ID/time, export filename and format, manifest schema, record count, digest, and result; it never copies exported records. Missing, corrupted, or unsupported stores produce explicit errors without resetting or discarding data. Product V8.9.0 maps to Python/Docker `0.8.9`; synthetic ML audit evidence remains separate from official MinTIC descriptive data.

Agrega historial SQLite local y opcional para verificaciones offline de exportaciones. El CLI permite guardar una verificación y listar, filtrar, paginar o consultar registros que contienen solo metadatos, con salida JSON determinista. El historial guarda identificador/fecha de verificación, nombre y formato del archivo, esquema del manifiesto, cantidad de registros, digest y resultado; nunca copia los registros exportados. Los almacenes ausentes, dañados o incompatibles generan errores explícitos sin reiniciarse ni descartar datos. V8.9.0 corresponde a Python/Docker `0.8.9`; las evidencias ML sintéticas siguen separadas de los datos descriptivos oficiales MinTIC.

## V8.8.0 — Offline Audit Export Verification

Adds a downloadable versioned manifest for JSON/CSV audit exports and a standard-library CLI verifier that works offline. Manifests record format, generation timestamp, record count, filters, canonicalization identifier, and SHA-256 over the canonical ordered records array (not JSON whitespace or CSV formatting). Verification reports `VALID`, `INVALID`, or `UNSUPPORTED` with exit codes 0, 1, or 2. The dashboard provides a separate manifest for each exact downloaded file; the API also exposes a manifest endpoint. No stored audit events, runs, policy versions, or V8.6 digests are changed. Digests are local consistency checks, not authenticity or tamper-proof guarantees. Product V8.8.0 maps to Python/Docker `0.8.8`; audited data remains synthetic-only and separate from official MinTIC records.

Agrega un manifiesto descargable versionado para exportaciones de auditoría JSON/CSV y un verificador CLI de biblioteca estándar que funciona offline. Los manifiestos registran formato, fecha de generación, cantidad de registros, filtros, identificador de canonicalización y SHA-256 del arreglo ordenado de registros canónico (no del espacio JSON ni del formato CSV). La verificación devuelve `VALID`, `INVALID` o `UNSUPPORTED` con códigos de salida 0, 1 o 2. El dashboard genera un manifiesto para cada archivo descargado exacto; la API también expone un endpoint de manifiesto. No modifica eventos guardados, ejecuciones, versiones de políticas ni digests V8.6. Los digests son comprobaciones locales de consistencia, no garantías de autenticidad ni de invulnerabilidad a cambios. V8.8.0 corresponde a Python/Docker `0.8.8`; los datos auditados siguen siendo sintéticos y separados de MinTIC oficial.

## V8.7.0 — Audit Evidence Export

Adds filtered JSON and CSV downloads for the full matching set of V8.6 policy audit events, with export schema/timestamp/filter/count metadata, stable ordering, original digest values, and per-record verification state. A metadata row preserves CSV export metadata when no events match. Exports use an allowlist, include all matching records independent of dashboard pagination, and do not modify audit events or runs. Malformed historical event JSON remains exportable as `UNVERIFIABLE` when linked run metadata is available. Product V8.7.0 maps to Python and Docker `0.8.7`; synthetic ML audit records remain separate from official MinTIC descriptive data.

Agrega descargas JSON y CSV filtradas con el conjunto completo de eventos V8.6 coincidentes, metadatos de esquema/fecha/filtros/cantidad, orden estable, digests originales y estado de verificación por registro. Una fila de metadatos conserva la información del CSV cuando no hay eventos. Las exportaciones usan una lista permitida, incluyen todos los resultados independientemente de la paginación del dashboard y no modifican eventos ni ejecuciones. El JSON histórico malformado sigue siendo exportable como `UNVERIFIABLE` cuando existe metadato de ejecución relacionado. V8.7.0 corresponde a Python y Docker `0.8.7`; la auditoría ML sintética continúa separada de los datos descriptivos oficiales MinTIC.

## V8.6.0 — Evaluation Audit Trail and Integrity Verification

Adds one privacy-safe local audit event atomically for each new policy evaluation run, with deterministic canonical JSON and a SHA-256 consistency digest. Adds filtered/paginated audit history and endpoints to verify an event against its digest and linked run/report, plus dashboard inspection. Verification distinguishes `VERIFIED`, `INVALID`, and `UNVERIFIABLE`; older V8.5 records are not modified and have no audit event. The digest detects local inconsistencies but does not prove authenticity or prevent a privileged database operator from rewriting both event and digest. Synthetic ML audit data remains separate from official MinTIC records. Product V8.6.0 maps to Python and Docker `0.8.6`.

Agrega un evento de auditoría local y privado, de forma atómica, para cada nueva evaluación de política, con JSON canónico determinista y digest de consistencia SHA-256. Añade historial filtrable/paginado y endpoints para verificar el evento con su digest y ejecución/informe relacionado, además de inspección en el dashboard. La verificación diferencia `VERIFIED`, `INVALID` y `UNVERIFIABLE`; los registros V8.5 anteriores no se modifican y no tienen evento de auditoría. El digest detecta inconsistencias locales, pero no prueba autenticidad ni impide que un operador privilegiado reescriba el evento y el digest. La auditoría ML sintética permanece separada de los datos oficiales MinTIC. V8.6.0 corresponde a Python y Docker `0.8.6`.

## V8.5.0 — Evaluation Policy Run History — released 2026-11-20

Persists every reusable-policy evaluation as an immutable run with a run ID, timestamp, exact experiment and policy version, outcome, criteria evidence, and synthetic provenance. Adds filtered/paginated history, run detail and JSON report APIs, and comparison that suppresses criterion comparisons across incompatible experiments, policy profiles, datasets, evaluation windows, or evaluator versions. The dashboard filters, inspects, and compares saved runs. Product V8.5.0 maps to Python and Docker `0.8.5`. Annotated tag [`v8.5.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.5.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.5.0) target `8aa5b88c19797acbf93dc95d1086b9b439d7f944`. `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet`, and `git diff --check` passed locally.

Persiste cada evaluación de una política reutilizable como ejecución inmutable con ID, fecha, experimento y versión exactos de la política, resultado, evidencia por criterio y procedencia sintética. Agrega historial filtrable/paginado, API de detalle/informe JSON y comparación que omite criterios cuando difieren el experimento, perfil, dataset, ventana de evaluación o versión del evaluador. El dashboard filtra, inspecciona y compara ejecuciones guardadas. V8.5.0 corresponde a Python y Docker `0.8.5`. La etiqueta anotada [`v8.5.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.5.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.5.0) apuntan a `8aa5b88c19797acbf93dc95d1086b9b439d7f944`. Pasaron localmente `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet` y `git diff --check`.

## V8.4.0 — Reusable Evaluation Policy Registry — released 2026-11-19

Adds named classification and/or regression policy profiles with immutable numbered versions, descriptive metadata, additive SQLite persistence, paginated listing and exact-version retrieval APIs, and evaluation of one compatible saved synthetic experiment through the existing V8.3 gates engine. Reports include the selected policy ID/version, exact criteria and experiment provenance. The dashboard can create new profiles/versions, browse history and evaluate/export a selected version. Unsupported tasks or missing compatibility/metric evidence are explicitly inconclusive. Product V8.4.0 maps to Python/Docker `0.8.4`. Annotated tag [`v8.4.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.4.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.4.0) target `9c970076c09422c5632444be4ccf646b22f7d5f6`. `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet`, and `git diff --check` passed locally.

Agrega perfiles de políticas con criterios de clasificación y/o regresión, versiones numeradas inmutables, metadatos descriptivos, persistencia aditiva SQLite, API paginada y consulta de versiones exactas, además de evaluar un experimento sintético compatible mediante el motor V8.3 existente. Los informes incluyen ID/versión de la política seleccionada, criterios exactos y procedencia del experimento. El dashboard permite crear perfiles/versiones, consultar el historial y evaluar/exportar una versión elegida. Tareas no admitidas o evidencia incompatible/ausente quedan explícitamente inconclusas. V8.4.0 corresponde a Python/Docker `0.8.4`. La etiqueta anotada [`v8.4.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.4.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.4.0) apuntan a `9c970076c09422c5632444be4ccf646b22f7d5f6`. Pasaron localmente `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet` y `git diff --check`.

## V8.3.0 — Automated Experiment Evaluation Gates — released 2026-11-18

Adds configurable task-specific metric thresholds for compatible persisted synthetic experiments, with criterion explanations, `PASSED`/`FAILED`/`INCONCLUSIVE` outcomes, provenance-rich versioned JSON reports, an API route, and dashboard criteria/results/export workflow. Incompatible datasets, tasks, splits, or chronological windows are inconclusive. No artifacts are modified and no model is promoted. Product V8.3.0 maps to Python and Docker version `0.8.3`. Annotated tag [`v8.3.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.3.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.3.0) target `1f543cd82cd2343bf1591ff72ee2956b124b04c8`. `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet`, and `git diff --check` passed locally.

Agrega umbrales configurables por tarea para métricas de experimentos sintéticos guardados compatibles, con explicación por criterio, resultados `PASSED`/`FAILED`/`INCONCLUSIVE`, informes JSON versionados con procedencia, ruta API e interfaz para configurar, consultar y exportar. Datos, tareas, particiones o ventanas cronológicas incompatibles producen resultado inconcluso. No modifica artefactos ni promueve modelos. V8.3.0 corresponde a las versiones Python y Docker `0.8.3`. La etiqueta anotada [`v8.3.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.3.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.3.0) apuntan a `1f543cd82cd2343bf1591ff72ee2956b124b04c8`. Pasaron localmente `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet` y `git diff --check`.

## V8.2.0 — Advanced Experiment Comparison — released 2026-11-17

Adds read-only pairwise comparison for persisted synthetic ML experiments, compatibility checks for task/data/runtime/configuration/chronological windows, task-specific metric direction and improvement/regression/tie assessments, missing-metric and incompatibility explanations, versioned provenance reports, a FastAPI route, and a dashboard comparison section with JSON export. No universal best model is declared; history and artifacts are not modified. Product V8.2.0 maps to Python and Docker version `0.8.2`. Annotated tag [`v8.2.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.2.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.2.0) target `ec2a1e830888a2927d2dcbbd328763f7bd8f2fcf`. `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet`, and `git diff --check` passed locally.

Agrega comparación por pares, de solo lectura, de experimentos ML sintéticos guardados; valida tarea, datos, entorno, configuración y ventanas cronológicas; indica dirección de métricas, mejoras/regresiones/empates, métricas ausentes e incompatibilidades; genera informes versionados con procedencia, ruta FastAPI y sección de dashboard con exportación JSON. No declara un mejor modelo universal ni modifica historial o artefactos. V8.2.0 corresponde a las versiones Python y Docker `0.8.2`. La etiqueta anotada [`v8.2.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.2.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.2.0) apuntan a `ec2a1e830888a2927d2dcbbd328763f7bd8f2fcf`. Pasaron localmente `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet` y `git diff --check`.

## V8.1.0 — Reproducible ML Experiment Orchestrator — released 2026-11-16

Adds validated, task-separated synthetic classification/regression runs with bounded candidate parameters, UUIDs, UTC lifecycle states, chronological split and dataset provenance, evaluation metrics, sanitized failures, an additive SQLite history table, idempotent creation, paginated detail/report APIs, and a focused dashboard workflow. Fitted candidates are not persisted and production artifacts or predictions are unchanged. All inputs and metrics remain synthetic; official MinTIC records are excluded. Product V8.1.0 maps to Python package and Docker image `0.8.1`. Annotated tag [`v8.1.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.1.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.1.0) target `579d14da34cf64511385d4410b912c066bedbb09`. `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet`, and `git diff --check` passed locally.

Agrega ejecuciones sintéticas validadas de clasificación/regresión con tareas separadas, parámetros acotados, UUID, estados del ciclo de vida en UTC, procedencia de dataset y partición cronológica, métricas, errores sanitizados, tabla aditiva SQLite, creación idempotente, API paginada de historial/detalle/informes e interfaz dedicada. Los candidatos ajustados no se guardan y no cambian artefactos de producción ni predicciones. Todos los datos y métricas son sintéticos; se excluyen los registros oficiales MinTIC. El producto V8.1.0 corresponde a las versiones `0.8.1` del paquete Python y de la imagen Docker. La etiqueta anotada [`v8.1.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.1.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.1.0) apuntan a `579d14da34cf64511385d4410b912c066bedbb09`. Pasaron localmente `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet` y `git diff --check`.

## V8.0.0 — Synthetic Data Drift Monitoring — released 2026-11-15

Adds reproducible feature-distribution monitoring between synthetic training and selected validation/test partitions. Numerical/categorical summaries, missing/unseen categories, sample adequacy, fingerprints, target-leakage safeguards, a read-only API, a dashboard view, and an explicit command to persist versioned JSON reports. Product V8.0.0 maps to Python package and Docker image `0.8.0`. Drift is descriptive and does not establish real-world model degradation or public WiFi demand changes; official MinTIC data remains excluded. Annotated tag [`v8.0.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.0.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.0.0) target `9de3becaca53546baa7e3438f3527832107fd923`. `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet`, and `git diff --check` passed locally.

Agrega monitoreo reproducible de distribuciones entre entrenamiento sintético y una partición validation/test seleccionada. Incluye estadísticas numéricas/categóricas, faltantes/categorías nuevas, suficiencia de muestras, huellas, protecciones contra filtración de objetivos, API de solo lectura, vista de dashboard y comando explícito para guardar informes JSON versionados. V8.0.0 corresponde al paquete Python y la imagen Docker `0.8.0`. La deriva es descriptiva y no demuestra degradación real del modelo ni cambios en la demanda de WiFi público; los datos MinTIC oficiales permanecen excluidos. La etiqueta anotada [`v8.0.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v8.0.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v8.0.0) apuntan a `9de3becaca53546baa7e3438f3527832107fd923`. Pasaron localmente `pytest -q`, `ruff check .`, `black --check .`, `docker compose config --quiet` y `git diff --check`.

## V7.9.0 — Model Run Comparison — released 2026-11-14

Adds a read-only comparison of the persisted classifier and regressor candidate evaluation tables. Candidate metrics are compared only within the same task and saved temporal split; metric deltas are suppressed for incompatible dataset/artifact fingerprints or evaluation windows. The API and Model Performance dashboard expose model/dataset/artifact provenance, timestamps, windows, available metrics, and VALID/PARTIAL/INCOMPATIBLE/UNAVAILABLE states. No training is run and no artifacts are overwritten. Only the latest candidate tables are retained, so this is not a historical run archive. Product V7.9.0 maps to Python package and Docker image `0.7.9`. All evaluation remains synthetic and separate from official MinTIC data. Annotated tag [`v7.9.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.9.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.9.0) target `35139bd10d5cbfb30700bd71be53ab9b7113a057`. `pytest -q`, `ruff check .`, `black --check .`, and `git diff --check` passed locally.

Agrega una comparación de solo lectura de las tablas guardadas de evaluación de candidatos del clasificador y regresor. Las métricas se comparan únicamente dentro de la misma tarea y división temporal; las diferencias se omiten ante huellas de dataset/artefacto o ventanas incompatibles. La API y Model Performance muestran procedencia de modelo/dataset/artefacto, marcas de tiempo, ventanas, métricas disponibles y estados VALID/PARTIAL/INCOMPATIBLE/UNAVAILABLE. No se ejecuta entrenamiento ni se sobrescriben artefactos. Solo se conserva la tabla de candidatos más reciente, por lo que no es un archivo histórico de ejecuciones. La versión de producto V7.9.0 corresponde al paquete Python y a la imagen Docker `0.7.9`. Toda evaluación sigue usando datos sintéticos y permanece separada de los datos oficiales MinTIC. La etiqueta anotada [`v7.9.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.9.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.9.0) apuntan a `35139bd10d5cbfb30700bd71be53ab9b7113a057`. `pytest -q`, `ruff check .`, `black --check .` y `git diff --check` pasaron localmente.

## V7.8.0 — ML Artifact Inventory — released 2026-11-13

Adds a read-only inventory for persisted synthetic classifier/regressor artifacts, metadata consistency, and fingerprints, with API diagnostics and an About dashboard view. No artifact is retrained or modified. Product V7.8.0 maps to Python package and Docker image `0.7.8`. Annotated tag [`v7.8.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.8.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.8.0) target `ab95a82cdf4be121b9b8745c2ed3154cae7aa286`.

Agrega un inventario de solo lectura para artefactos sintéticos de clasificación/regresión, consistencia de metadatos y huellas, con diagnósticos API y vista About. No se reentrena ni modifica ningún artefacto. La versión de producto V7.8.0 corresponde al paquete Python y a la imagen Docker `0.7.8`. La etiqueta anotada [`v7.8.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.8.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.8.0) apuntan a `ab95a82cdf4be121b9b8745c2ed3154cae7aa286`.

## V7.7.0 — Operational Observability — released 2026-11-12

Adds bounded in-process API request and response-status counters, error totals, monotonic duration aggregates, a read-only diagnostics endpoint with verified/unavailable service checks, and a compact dashboard summary. Metrics use registered route templates and retain no request bodies, chat messages, credentials, personal data, or sensitive headers. They reset on process restart and are not durable monitoring. Synthetic ML data and official MinTIC analytics remain separate. Product V7.7.0 maps to Python package and Docker image `0.7.7`. Annotated tag [`v7.7.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.7.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.7.0) target `e57c7d321f3302b7228228425d52b3e65d3719dd`. Pytest, Ruff, Black, Compose configuration, and `git diff --check` passed locally.

Agrega contadores acotados en memoria de solicitudes y respuestas API, errores y duraciones monotónicas; un endpoint de diagnósticos de solo lectura con comprobaciones verificadas/no disponibles; y un resumen compacto en el dashboard. Las métricas usan plantillas de rutas registradas y no conservan cuerpos, mensajes del chat, credenciales, datos personales ni cabeceras sensibles. Se reinician al reiniciar el proceso y no son monitoreo duradero. Los datos ML sintéticos siguen separados del análisis MinTIC oficial. La versión de producto V7.7.0 corresponde al paquete Python y a la imagen Docker `0.7.7`. La etiqueta anotada [`v7.7.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.7.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.7.0) apuntan a `e57c7d321f3302b7228228425d52b3e65d3719dd`. Pytest, Ruff, Black, la configuración Compose y `git diff --check` pasaron localmente.

## V7.6.0 — Architecture and System Diagnostics — released 2026-11-11

Adds a read-only `GET /architecture/diagnostics` endpoint and an existing-dashboard About section showing project components, responsibilities, and only reliably checked status. Unconfigured/unreachable dependencies are distinguished from verified failures; Docker daemon status, secrets, environment values, and internal paths are not exposed. Adds the Mermaid architecture and data-flow guide. Synthetic ML resources remain separate from official MinTIC descriptive records. Product V7.6.0 maps to Python package and Docker image `0.7.6`. Annotated tag [`v7.6.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.6.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.6.0) target `2749659ff79bf3a063314c7581660f9ce361c77b`. Pytest, Ruff, Black, Compose configuration, and `git diff --check` passed locally. Docker image build and live-container status were not checked.

Agrega el endpoint de solo lectura `GET /architecture/diagnostics` y una sección en About del dashboard existente con componentes, responsabilidades y estados únicamente cuando hay comprobaciones confiables. Dependencias sin configurar/inalcanzables se distinguen de fallos verificados; no se exponen estado del daemon Docker, secretos, variables de entorno ni rutas internas. Agrega la guía Mermaid de arquitectura y flujos de datos. Los recursos de ML sintético siguen separados de los registros descriptivos oficiales MinTIC. La versión de producto V7.6.0 corresponde al paquete Python y la imagen Docker `0.7.6`. La etiqueta anotada [`v7.6.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.6.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.6.0) apuntan a `2749659ff79bf3a063314c7581660f9ce361c77b`. Pytest, Ruff, Black, la configuración Compose y `git diff --check` pasaron localmente. No se verificó compilación de imagen Docker ni estado de contenedores en vivo.

## V7.5.0 — Provider Concentration Analysis — released 2026-11-10

Adds a deterministic selected-period provider share and HHI indicator for official MinTIC fixed-internet subscription records. Exact duplicate source rows are ignored; incomplete, invalid, zero-total, or unavailable-period calculations are clearly marked unavailable/undefined. The statistic is descriptive and does not measure WiFi traffic or network performance. Product V7.5.0 maps to Python package and Docker image `0.7.5`. Annotated tag [`v7.5.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.5.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.5.0) target `e85b2471afe6b88ced6345161c2f4c28e4a4441c`. Pytest, Ruff, Black, `git diff --check`, and Compose configuration passed locally. See the [V7.5.0 validation record](docs/releases/v7.5.0.md).

Agrega participaciones deterministas por proveedor e indicador HHI para un periodo seleccionado de registros oficiales MinTIC de suscripciones fijas. Se ignoran filas fuente exactamente duplicadas; los cálculos incompletos, inválidos, con total cero o periodo no disponible se identifican como no disponibles/no definidos. La estadística es descriptiva y no mide tráfico WiFi ni desempeño de red. El producto V7.5.0 corresponde al paquete Python y a la imagen Docker `0.7.5`. La etiqueta anotada [`v7.5.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.5.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.5.0) apuntan a `e85b2471afe6b88ced6345161c2f4c28e4a4441c`. Pytest, Ruff, Black, `git diff --check` y la configuración de Compose pasaron localmente. Consulte el [registro de validación V7.5.0](docs/releases/v7.5.0.md).

## V7.4.0 — Official Data Quality & Coverage — released 2026-11-09

Adds a provenance-aware quality report for official MinTIC source rows, including missing required fields, exact duplicates, observed period coverage, incomplete-period indicator availability, and validation status. The dashboard and read-only API expose the report; source records are not modified, missing values are not treated as zero, and synthetic ML data remains separate. Product V7.4.0 maps to Python package and Docker image `0.7.4`. Annotated tag [`v7.4.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.4.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.4.0) target `46cfed52a54d6c6248531069b8e2d1dea4e77c25`. Pytest, Ruff, Black, and `git diff --check` passed locally. See the [V7.4.0 validation record](docs/releases/v7.4.0.md).

Agrega un informe de calidad con procedencia para filas MinTIC oficiales: campos requeridos ausentes, duplicados exactos, cobertura de periodos observados, disponibilidad de indicadores por periodo incompleto y estado de validación. El dashboard y la API de solo lectura exponen el informe; no se modifican filas, los valores faltantes no se tratan como cero y los datos ML sintéticos permanecen separados. El producto V7.4.0 corresponde al paquete Python y a la imagen Docker `0.7.4`. La etiqueta anotada [`v7.4.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.4.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.4.0) apuntan a `46cfed52a54d6c6248531069b8e2d1dea4e77c25`. Pytest, Ruff, Black y `git diff --check` pasaron localmente. Consulte el [registro de validación V7.4.0](docs/releases/v7.4.0.md).

## V7.3.0 — Official Connectivity Period Comparison — released 2026-11-08

Adds dashboard selectors and a read-only API route to compare available MinTIC Tunja reporting periods. The existing snapshot is compared across reported access totals, providers, technologies, and downstream/upstream bandwidth categories. Absolute and valid percentage differences are exposed; zero baselines and categories absent from a period are explicitly marked rather than treated as zero. Incomplete rows are ignored and counted, and missing periods are not interpolated. Official municipal data remains separate from synthetic ML inputs and predictions. Product V7.3.0 maps to Python package and Docker image `0.7.3`. Annotated tag [`v7.3.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.3.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.3.0) target `aa4fb65eb7072c8b4396e034966c646555eedb18`. Pytest, Ruff, Black, and `git diff --check` passed locally. See the [V7.3.0 validation record](docs/releases/v7.3.0.md).

Agrega selectores en el dashboard y una ruta API de solo lectura para comparar periodos MinTIC disponibles de Tunja. Compara totales de accesos informados, proveedores, tecnologías y bandas de bajada/subida. Expone diferencias absolutas y porcentuales cuando son válidas; las bases en cero y categorías ausentes se marcan explícitamente en lugar de tratarlas como cero. Las filas incompletas se omiten y cuentan; los periodos faltantes no se interpolan. Los datos municipales oficiales siguen separados de las entradas y predicciones de ML sintéticas. El producto V7.3.0 corresponde al paquete Python y a la imagen Docker `0.7.3`. La etiqueta anotada [`v7.3.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.3.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.3.0) apuntan a `aa4fb65eb7072c8b4396e034966c646555eedb18`. Pytest, Ruff, Black y `git diff --check` pasaron localmente. Consulte el [registro de validación V7.3.0](docs/releases/v7.3.0.md).

## V7.2.0 — Official Data Refresh History — released 2026-11-07

Records every MinTIC refresh attempt in the existing SQLite database, including status, source, retrieved row count when known, latest reporting period, validation result, sanitized error type, and snapshot batch. Adds latest-status and paginated-history read-only routes and a dashboard history view that distinguishes the refresh attempt from locally cached or stale data. Failed attempts do not replace the prior successful snapshot. No synthetic ML behavior changes. Product V7.2.0 maps to Python package and Docker image `0.7.2`. Annotated tag [`v7.2.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.2.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.2.0) target `785fa9d01fd4dd16b0b5356bedca79afe65e22a2`. Pytest, Ruff, Black, compileall, Compose configuration, and `git diff --check` passed locally. See the [V7.2.0 validation record](docs/releases/v7.2.0.md).

Registra cada intento de actualización MinTIC en la base SQLite existente, con estado, fuente, filas recuperadas cuando se conocen, último periodo informado, resultado de validación, tipo de error sanitizado y lote asociado. Agrega rutas de solo lectura para el último estado y el historial paginado, además de una vista en el dashboard que distingue el intento de los datos locales en caché u obsoletos. Los fallos no reemplazan la última instantánea válida. No cambia el comportamiento de ML sintético. El producto V7.2.0 corresponde al paquete Python y a la imagen Docker `0.7.2`. La etiqueta anotada [`v7.2.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.2.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.2.0) apuntan a `785fa9d01fd4dd16b0b5356bedca79afe65e22a2`. Pytest, Ruff, Black, compileall, configuración de Compose y `git diff --check` pasaron localmente. Consulte el [registro de validación V7.2.0](docs/releases/v7.2.0.md).

## V7.1.0 — Official Connectivity Data Exports — released 2026-11-06

Adds CSV export of accepted official MinTIC records and JSON export of separated raw/processed records, aggregate analysis, and source/batch provenance from the existing validated local snapshot. Exports include source metadata, reporting periods, municipality granularity, validation and cache freshness status when available; stale cached data are explicitly identified and never presented as live. Missing or incomplete normalized fields remain visible with an incomplete status, while unavailable aggregate analysis is withheld. No model behavior, API contract, or synthetic workflow changes. Product V7.1.0 maps to Python package and Docker image `0.7.1`. Annotated tag [`v7.1.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.1.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.1.0) target `0ff5e340c30076ac472f74c8fba72eb2f40dfdef`. Pytest, Ruff, Black, compileall, Compose configuration, and `git diff --check` passed locally. See the [V7.1.0 validation record](docs/releases/v7.1.0.md).

Agrega exportación CSV de registros oficiales MinTIC aceptados y exportación JSON con registros crudos/normalizados separados, análisis agregado y procedencia de fuente/lote a partir de la instantánea local validada existente. Incluye metadatos, periodos, granularidad municipal, validación y frescura de caché cuando están disponibles; las cachés obsoletas se identifican explícitamente y no se presentan como datos en vivo. Los campos normalizados faltantes quedan marcados como incompletos y se omite el análisis agregado no disponible. No cambia los modelos, contratos API ni flujos sintéticos. El producto V7.1.0 corresponde al paquete Python y la imagen Docker `0.7.1`. La etiqueta anotada [`v7.1.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.1.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.1.0) apuntan a `0ff5e340c30076ac472f74c8fba72eb2f40dfdef`. Pytest, Ruff, Black, compileall, configuración de Compose y `git diff --check` pasaron localmente. Consulte el [registro de validación V7.1.0](docs/releases/v7.1.0.md).

## V7.0.0 — Real Connectivity Intelligence — released 2026-11-05

Adds a separately labeled, optional MinTIC fixed-internet connector for official municipality-level Tunja access records, with paginated refresh, schema validation, raw/normalized SQLite snapshots, provenance, offline reuse, and read-only source/analysis API plus dashboard. The deterministic assistant answers source-grounded real-connectivity questions when a local snapshot is present and never falls back to synthetic data for them. This does not add real-data ML or a saturation proxy. CRC Postdata QoE and ONTIC resources are documented as unintegrated references because no stable machine-readable Tunja feed/layer was verified. Product V7.0.0 uses package and Docker image 0.7.0. Annotated tag [`v7.0.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.0.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.0.0) target `33c76266d08077566f4043de393afb655de66c5b`. Pytest, Ruff, Black, compileall, Compose configuration, and `git diff --check` passed locally. Docker image build and runtime smoke were not run because Docker Engine was unavailable. A post-release fix on `main` (`6290cc42d73224a2b15bff8aed1a566628fe1914`) moved dashboard refresh into a background task; the immutable `v7.0.0` tag does not include that follow-up. See the [V7.0.0 validation record](docs/releases/v7.0.0.md).

Agrega un conector opcional y claramente separado para registros oficiales MinTIC de accesos fijos a nivel municipal en Tunja, con actualización paginada, validación de esquema, instantáneas SQLite crudas/normalizadas, procedencia, uso sin conexión y API de solo lectura con dashboard. El asistente determinista responde preguntas respaldadas por la fuente cuando hay una instantánea local y no sustituye con datos sintéticos las consultas reales. No agrega ML con datos reales ni un indicador de saturación. Los recursos QoE de CRC Postdata y ONTIC se documentan como referencias no integradas porque no se validó una descarga estructurada estable para Tunja. El producto V7.0.0 corresponde al paquete y la imagen Docker 0.7.0. La etiqueta anotada [`v7.0.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v7.0.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v7.0.0) apuntan a `33c76266d08077566f4043de393afb655de66c5b`. Pytest, Ruff, Black, compileall, configuración de Compose y `git diff --check` pasaron localmente. No se ejecutaron la construcción ni la prueba de ejecución de la imagen porque Docker Engine no estaba disponible. Una corrección posterior en `main` (`6290cc42d73224a2b15bff8aed1a566628fe1914`) ejecuta la actualización del dashboard en segundo plano; el tag inmutable `v7.0.0` no incluye ese cambio posterior. Consulte el [registro de validación V7.0.0](docs/releases/v7.0.0.md).

## V6.10.0 — Experiment History Analytics — 2026-11-04

Adds filtered-history analytics to the existing Experiment History response and dashboard. It groups matching records by configured synthetic zone and UTC creation date, summarizes persisted per-zone configured capacity and demand estimates plus per-experiment allocation budgets, and reports integrity and missing-field counts. Summaries span all filtered records before pagination; invalid-integrity records are counted but excluded from zone/numeric summaries. Statistics require at least two valid observations. Results remain synthetic.

Agrega analíticas del historial filtrado a la respuesta existente y al dashboard. Agrupa registros coincidentes por zona sintética configurada y fecha UTC de creación, resume capacidad y estimaciones persistidas por zona, presupuesto por experimento y conteos de integridad/campos ausentes. Los agregados cubren todos los registros filtrados antes de paginar; los registros con integridad inválida se cuentan, pero se excluyen de las estadísticas numéricas y agrupaciones por zona. Las estadísticas requieren al menos dos observaciones válidas. Los resultados siguen siendo sintéticos.

## V6.9.0 — Experiment detail inspection and provenance view — 2026-11-03

Adds a structured detail view in Experiment History for persisted scenario context, configured zones and capacity, allocation budget, per-zone connection estimates, record integrity, and available dataset/model provenance. Unrecorded fields are labeled explicitly. Individual JSON and Markdown reports remain available; demand classification is not present in saved records, and all displayed results remain synthetic. Product V6.9.0 maps to Python package and Docker image `0.6.9`. Annotated tag [`v6.9.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.9.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.9.0) target `9cdc434a45ef94ec9ae236575694a249f0a61e8f`. Full pytest, Ruff, Black, and `git diff --check` passed locally.

Agrega en Experiment History una vista estructurada del contexto persistido, zonas y capacidad configuradas, presupuesto, estimaciones por zona, integridad del registro y procedencia de datos/modelos disponible. Los campos ausentes se indican explícitamente. Se mantienen los informes individuales JSON y Markdown; la clase de demanda no está en los registros y todos los resultados mostrados siguen siendo sintéticos. La versión de producto V6.9.0 corresponde al paquete Python y la imagen Docker `0.6.9`. La etiqueta anotada [`v6.9.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.9.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.9.0) apuntan a `9cdc434a45ef94ec9ae236575694a249f0a61e8f`. Pasaron localmente pytest completo, Ruff, Black y `git diff --check`.

## V6.8.0 — Experiment history search and filters — 2026-11-02

Adds history-wide search by experiment ID/name and filters by synthetic zone ID and inclusive UTC creation-date range. Filtering is performed before pagination, with a filtered total count; demand-class filtering is unavailable because saved experiment records do not store that field. Product V6.8.0 maps to Python package and Docker image `0.6.8`. Annotated tag [`v6.8.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.8.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.8.0) target `6bdc439fd6d8d7ea76733634156c3b715dd11499`. Full pytest, Ruff, Black, and `git diff --check` passed locally. Saved experiments remain synthetic.

Agrega búsqueda global del historial por ID/nombre del experimento y filtros por ID de zona sintética y rango inclusivo de fechas UTC de creación. Los filtros se aplican antes de paginar y el total corresponde al resultado filtrado; no se ofrece filtro por clase de demanda porque ese campo no se guarda. La versión de producto V6.8.0 corresponde al paquete Python y la imagen Docker `0.6.8`. La etiqueta anotada [`v6.8.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.8.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.8.0) apuntan a `6bdc439fd6d8d7ea76733634156c3b715dd11499`. Pasaron localmente pytest completo, Ruff, Black y `git diff --check`. Los experimentos guardados siguen siendo sintéticos.

## V6.7.0 — Experiment comparison reports — 2026-11-01

Adds downloadable JSON and Markdown reports after a saved-experiment comparison. Reports preserve both experiment IDs, scenario context, recorded dataset/model provenance, the existing compatibility result and differences, and an explicit synthetic-data disclaimer. Product V6.7.0 maps to Python package and Docker image `0.6.7`. Annotated tag [`v6.7.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.7.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.7.0) target `b4942e6b6fec0c701239ae9766661e9d083120fb`. Focused and full pytest suites, Ruff, Black, and `git diff --check` passed locally; no GitHub Actions run was created.

Agrega informes descargables JSON y Markdown después de comparar experimentos guardados. Los informes conservan ambos IDs, el contexto del escenario, la procedencia registrada de datos/modelos, el resultado de compatibilidad y las diferencias existentes, además de un aviso explícito de datos sintéticos. La versión de producto V6.7.0 corresponde al paquete Python y la imagen Docker `0.6.7`. La etiqueta anotada [`v6.7.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.7.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.7.0) apuntan a `b4942e6b6fec0c701239ae9766661e9d083120fb`. Las pruebas focalizadas y completas, Ruff, Black y `git diff --check` pasaron localmente; GitHub Actions no creó una ejecución.

## V6.6.0 — Visual experiment comparison — 2026-10-31

Adds a two-experiment comparison workflow to Experiment History using the existing compatibility-checked API. It presents shared-zone demand, effective capacity, and overload values with API-provided differences; incompatible comparisons are explained and empty/error states are handled. Product V6.6.0 maps to Python package and Docker image `0.6.6`. Annotated tag [`v6.6.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.6.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.6.0) target `2c99a8cb8d9bcc70deed7f03cf5689d6636c49f9`. Focused and full pytest suites, Ruff, Black, and `git diff --check` passed locally; no GitHub Actions run was created. All compared results remain synthetic.

Agrega en Experiment History un flujo para comparar dos experimentos mediante la API existente, que verifica compatibilidad. Presenta demanda, capacidad efectiva y sobrecarga de zonas compartidas con las diferencias devueltas por la API; explica incompatibilidades y gestiona estados vacíos o errores. La versión de producto V6.6.0 corresponde al paquete Python y la imagen Docker `0.6.6`. La etiqueta anotada [`v6.6.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.6.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.6.0) apuntan a `2c99a8cb8d9bcc70deed7f03cf5689d6636c49f9`. Las pruebas focalizadas y completas, Ruff, Black y `git diff --check` pasaron localmente; GitHub Actions no creó una ejecución. Todos los resultados comparados siguen siendo sintéticos.

## V6.5.0 — Model metrics guide — 2026-10-30

Adds concise hover explanations for Accuracy, Precision, Recall, F1-score, MAE, RMSE, and R² in Model Performance, including the generally preferred direction for each metric. Evaluation calculations and synthetic-data disclaimer are unchanged. Product V6.5.0 maps to Python package and Docker image `0.6.5`. Annotated tag [`v6.5.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.5.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.5.0) target `4b7a243b005243531ce9e8d3e84830f1d23056b3`. Focused and full pytest suites, Ruff, Black, and `git diff --check` passed locally; CI was not run for this commit. See the [validation record](docs/releases/v6.5.0.md).

Agrega explicaciones breves al pasar el cursor sobre Accuracy, Precision, Recall, F1-score, MAE, RMSE y R² en Model Performance, incluida la dirección generalmente preferible para cada métrica. No cambia los cálculos de evaluación ni el aviso sobre datos sintéticos. La versión de producto V6.5.0 corresponde al paquete Python y la imagen Docker `0.6.5`. La etiqueta anotada [`v6.5.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.5.0) y el [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.5.0) apuntan a `4b7a243b005243531ce9e8d3e84830f1d23056b3`. Las pruebas focalizadas y completas, Ruff, Black y `git diff --check` pasaron localmente; CI no se ejecutó para este commit. Consulte el [registro de validación](docs/releases/v6.5.0.md).

## V6.4.0 — Clearer model evaluation summary — 2026-10-29

Improves the existing Model Performance diagnostics display with the recorded model version and headline classification metrics beside the already reported evaluation timestamp, regression metrics, and synthetic-data caveat. Reuses the existing report payload and does not change model evaluation or API contracts. Product V6.4.0 uses Python package and Docker image `0.6.4`; annotated Git tag [`v6.4.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.4.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.4.0) point to validated commit `8841996993aec18405f19e143796175cafa51540`. Local pytest, Ruff, and Black passed; both CI jobs passed in [workflow 40967789602](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/actions/runs/40967789602). Metrics remain synthetic and do not validate real Tunja WiFi demand. See [model diagnostics](docs/model-diagnostics.md) and the [validation record](docs/releases/v6.4.0.md).

## V6.3.0 — Temporal evaluation and synthetic drift lab — 2026-10-28

Adds bounded expanding chronological evaluation of cloned classifier and regressor pipelines, selected numeric/categorical feature-distribution diagnostics, dataset and model fingerprints, versioned JSON/Markdown reporting, a typed API route, and Model Performance dashboard controls. Product V6.3.0 uses Python package and Docker image `0.6.3`; annotated Git tag [`v6.3.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.3.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.3.0) point to validated commit `e6250f81b0bbe64c404cb9401b5a3a340ed58ff9`. Local quality checks passed, and both jobs passed in [workflow 40781788884](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/actions/runs/40781788884). All results remain limited to synthetic data; distribution differences do not establish model degradation or real-world drift. See [temporal evaluation](docs/temporal-evaluation.md) and the [validation record](docs/releases/v6.3.0.md).

## V6.2.0 — Sensitivity and robustness analysis — 2026-10-27

Adds bounded one-factor synthetic demand sensitivity and budget sweeps for saved V6.1 allocation runs; per-zone allocation stability, explicit hard-minimum budget shortfall, and incomplete-search reporting; additive persistence and report schema 1.4; Scenario Workbench and API integration; and bilingual documentation. Product V6.2.0 uses Python package and Docker image `0.6.2`; annotated tag [`v6.2.0`](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/tree/v6.2.0) and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.2.0) point to verified commit `4e218cba38e80ef22e6678d6b90d43ae10c313a9`. Local quality/security checks passed, and both jobs passed in [workflow 40597676230](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/actions/runs/40597676230). All analyses are limited to synthetic assumptions and do not establish real-world WiFi demand or reliability in Tunja. See the [V6.2 guide](docs/robustness.md) and [validation record](docs/releases/v6.2.0.md).

## V6.1.0 — Intelligent scenario optimization — 2026-10-26

Adds deterministic bounded integer allocation optimization to the existing synthetic scenario workbench. It minimizes total or explicitly priority-weighted predicted connection deficits subject to per-zone bounds and a shared budget, saves through the existing SQLite experiment store, and exports through existing report routes. Product release V6.1.0 maps to Python package and Docker image `0.6.1`; annotated Git tag `v6.1.0` and [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v6.1.0) target verified commit `29b0814`. Local pytest (278), Ruff, Black, and Compose configuration passed; both jobs, including Docker and locked dependency audit, passed in [workflow 40418511852](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/actions/runs/40418511852). All estimates remain conditional on synthetic model outputs and do not validate real public WiFi demand in Tunja. See the [V6.1.0 validation record](docs/releases/v6.1.0.md).

## V6.0.0 — Geospatial intelligence and what-if simulation — 2026-10-25

Adds reusable filtered analytics of historical synthetic observations, an offline Plotly geospatial view, and a typed deterministic what-if comparison service integrated with the existing scenario predictor, capacity planner, experiment store, API, and JSON/Markdown report schema 1.2. A bilingual dashboard workbench saves baseline and alternative assumptions. Predicted demand remains fixed while capacity assumptions vary. Product release V6.0.0 uses package and Docker image `0.6.0`. The release candidate passed 265 local tests, Ruff, Black, Compose configuration, and both remote CI jobs (including Docker startup, API smoke and persistent-volume restart) in [workflow 40240295823](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/actions/runs/40240295823). The local Docker daemon was unavailable. All data and model results remain synthetic and do not validate real public WiFi demand or infrastructure in Tunja. See the [V6.0.0 validation record](docs/releases/v6.0.0.md).

## V5.3.0 — Experiment observability and auditability

V5.3.0 adds derived experiment-integrity status and stable reason codes; safe history pagination that reports and omits unreadable persisted rows without hiding valid records; structured comparison diagnostics; and JSON/Markdown reports that state integrity, assessability, and missing historical provenance explicitly. The dashboard surfaces integrity warnings and only offers comparison for verified records. Package and Docker version `0.5.3` correspond to product release V5.3.0. See [the V5.3.0 validation record](docs/releases/v5.3.0.md). All experiment values remain synthetic and do not establish real-world demand validity.

## V5.2.0 — Engineering upgrade

### Summary

Improves experiment comparison interpretation and history navigation while preserving stored experiment formats, prediction behavior, and the synthetic-data scope.

### Added and improved

- Experiment comparison responses now explicitly distinguish matching technical provenance from limited scientific interpretation; comparisons with no shared synthetic zone IDs return the `not_assessable` marker and a reason while preserving existing fields and status codes.
- Experiment History now navigates bounded 25-record pages through the existing API and shows a clear empty-page state.

### Fixed and tested

- Added regression coverage for compatible/no-overlap comparison interpretation and dashboard page navigation. Local checks passed (240 pytest tests, Ruff, Black, compileall, and Compose configuration); GitHub Actions passed both code-quality and container-smoke jobs for tagged release commit `64c4d93` ([run 40039016215](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/actions/runs/40039016215)). See [the V5.2.0 validation record](docs/releases/v5.2.0.md).

### Compatibility and limitations

- Product target V5.2.0 uses Python package and Docker image `0.5.2`; no API route or saved-experiment schema changed. Comparison fields are additive. All data and estimates remain synthetic and do not establish real Tunja WiFi forecast validity.

## V5.1.0 — Stabilization Patch — 2026-10-22

### Fixed

- Experiment-store SQLite connections now close reliably after reads and writes, preventing open database handles from lingering (including on Windows).
- Experiment comparison now rejects malformed saved provenance, model traces, and zone metrics with a safe conflict response; the deterministic assistant returns a clarification for malformed comparisons instead of raising an internal exception.
- API and assistant resolve the same default experiment database under the repository root, independent of the process working directory. Relative `EXPERIMENT_DB_PATH` values also resolve from the repository root.
- Runtime initialization refreshes stale versioned evaluation reports only after validating the existing model bundle, without retraining or replacing model artifacts.
- The Docker image now creates and grants the unprivileged application user ownership of the mounted experiment-volume directory, allowing first-start SQLite initialization.
- Runtime model validation now checks classifier and regressor fingerprints against their corresponding metadata records, so newly generated integrity-tracked bundles pass readiness validation.

### Improved

- Updated the Python package and Docker image versions to `0.5.1` for product release V5.1.0. Model artifacts and their training metadata were not replaced.
- Updated the hashed runtime lock to Streamlit `1.66.1` so it accepts patched Pillow `13.0.0`; removed the no-longer-required `toml` transitive pin.

### Tested

- Regression coverage added for connection closure, working-directory-independent shared storage, malformed API/assistant comparisons, refreshing reports for existing model volumes without retraining, and integrity-tracked classifier/regressor bundles. Final check results are recorded in [the V5.1.0 validation record](docs/releases/v5.1.0.md).
- Remote CI exposed a Streamlit/Pillow lock conflict, missing synthetic test data, a missing writable experiment-volume mount point, and incorrect classifier/regressor fingerprint matching. Each was corrected; the final workflow passed both jobs, including container startup, HTTP smoke tests, and volume persistence (see the validation record for run evidence).

### Known limitations and compatibility

- Local quality and dependency checks and remote Docker/runtime and CI gates passed. Git tag `v5.1.0` and the GitHub Release were published as distinct operations.
- No API schemas, saved experiment schema, model artifacts, or prediction algorithms were changed. All data, observations, predictions, and capacity estimates remain synthetic and are not verified against real Tunja WiFi demand.

## V5.0.0 implementation candidate (historical; not released)

- Added reproducible synthetic capacity-planning scenarios, deterministic resource-budget allocation, SQLite experiment history, paginated retrieval, and JSON/Markdown exports through the existing API.
- Added compatibility-checked scenario comparison, dataset/model fingerprints, and a date-filtered synthetic demand summary by geographic zone.
- Added an Experiment History dashboard workflow, deterministic bilingual assistant explanations for saved results, and a dedicated persistent Compose volume. All demand, capacity, and allocation values remain synthetic connection-count simulations.
- Updated the project/package/image candidate version to `0.5.0`. Docker runtime, security audit, and remote CI results must be verified before publication; no V5.0.0 tag or GitHub Release is claimed.

## Unreleased — V4.4.0

### Candidate changes

- Adds a versioned diagnostics report with synthetic held-out classification/regression metrics, class support and confusion matrix, regression bias/error quantiles, and three expanding chronological windows whose pipelines are fit only on earlier rows.
- Validates report schema, package version, dataset fingerprint, and classifier/regressor fingerprints; missing or stale reports are unavailable to the API, dashboard, and deterministic assistant.
- Adds `GET /model-diagnostics`, report-backed Model Performance views, and bilingual assistant answers sourced from the validated report. Runtime initialization now evaluates models and creates the diagnostics artifact.
- Project release V4.4.0 uses Python package and Docker image candidate version `0.4.4`. All evaluation remains synthetic. No V4.4.0 tag or GitHub Release is claimed; see [the V4.4.0 validation record](docs/releases/v4.4.0.md).

## Unreleased — V4.3.0

### Added

- Newly trained classifier and regressor metadata now records the SHA-256 and byte length of the exact serialized artifact.
- Prediction, readiness, and model evaluation reject partial or mismatched artifact fingerprints before using newly fingerprinted bundles; legacy bundles without fingerprint fields remain supported.
- Added regression tests for fingerprint validation, fail-closed readiness, and sanitized prediction failure on artifact mismatch.

### Version and validation status

- Candidate project version V4.3.0 uses Python package and Docker image version `0.4.3`. No V4.3.0 tag or GitHub Release has been created.
- Local and remote validation is recorded in [the V4.3.0 validation record](docs/releases/v4.3.0.md). Docker runtime and GitHub Actions remain pending; this entry does not claim a stable release.

## Unreleased — V4.2.0

### Added

- Prediction traceability metadata now identifies the UTC prediction time, correlation/request ID, application and model versions, and SHA-256/size of the exact classifier and regressor artifact bytes used.
- Training outputs now include a shared training-run ID so readiness and scenario inference reject classifier/regressor artifacts from different runs.
- Dataset and metric validation now rejects malformed numeric values, non-finite observations/predictions, unsupported timestamps, inconsistent per-access-point timestamps, malformed classifier probabilities, and incompatible metric shapes.
- CI now supports manual dispatch, Python compilation, and a scoped audit of the hash-locked runtime dependency set.

### Improved

- Scenario UI presents LOW/HIGH classification separately from the numeric next-hour connection estimate and calibrated interval, shows model provenance, and displays sanitized failure messages.
- Python package and Docker image candidate versions are `0.4.2` for project release V4.2.0. No V4.2.0 tag or GitHub Release has been created.

### Verification status

- 204 tests, Ruff, Black, compilation, Compose configuration parsing, and the scoped `pip-audit` scan passed locally. A relative Markdown-link check passed after the validation record was added.
- Live HTTP smoke could not run because services were not started. Docker runtime is blocked by the missing Docker Desktop Linux engine; GitHub Actions lists an active workflow but zero runs. This is not a formal V4.2.0 release. See [the V4.2.0 implementation and validation record](docs/releases/v4.2.0.md) for exact commands and remaining gates.

## V4.1.0 — implementation tag; no GitHub Release

### Fixed

- Classifier artifact caching now keys cached estimators by file path, modification time, and size so replacing a persisted artifact during a running process reloads the model before subsequent predictions.
- Readiness and `/model-info` now reject classifiers that do not expose the supported `LOW`/`HIGH` label contract; regression model status checks validated, mutually consistent metadata.
- Runtime initialization validates an already complete persistent model bundle and fails safely without overwriting it when artifacts are invalid.
- Unexpected prediction failures now retain bounded stack-frame diagnostics in structured logs while returning sanitized client errors.

### Tests

- Added regression coverage for classifier cache refresh, unsupported classifier labels, invalid regression metadata/artifacts, safe refusal of corrupted complete volumes, inconsistent combined metadata, and sanitized prediction failures.

### Verification status

- Full test suite: 191 passed. Ruff, Black (65 files unchanged), compileall, `docker compose config --quiet`, and `git diff --check` passed on 2026-10-17. `pip-audit` reported no known vulnerabilities for `requirements.lock` with `--disable-pip --no-deps`.
- Docker image build, service startup, runtime health/smoke, and volume persistence were unverified: Docker could not connect to `npipe:////./pipe/dockerDesktopLinuxEngine`. The remote annotated tag `v4.1.0` now points to `edc10f0`; no GitHub Release exists. The tag was created after the earlier validation record was written, so references below to the then-missing tag are superseded by the current repository state.
- The detailed evidence and release blockers are recorded in [docs/releases/v4.1.0.md](docs/releases/v4.1.0.md).

## Unreleased — V4.0.0 preparation

### Fixed

- Standard classification responses now report the package version recorded in the trained artifact metadata, matching scenario predictions and prediction trace logs when persistent model volumes outlive the application image.
- Missing, malformed, incomplete, or inconsistent classifier metadata now prevents a prediction and returns a sanitized `503`; model metadata is checked against the persisted feature contract and the separate classifier record.
- API `/ready` now verifies that classifier and regressor artifacts can be deserialized and that their metadata versions agree. `/health` remains a process liveness check, while `/model-info` reports application and classifier artifact versions separately.

## V3.9.0 — One-Command Docker Setup & Reliability (Git tag)

### Added

- Python 3.12 runtime dependency lock with hashes, one-time runtime resource initialization using the existing synthetic data/preparation/training scripts, and persistent Compose-managed data, model, and report volumes.
- Compatibility requirements files now delegate to the `pyproject.toml` runtime/dev extras; CI and local development install the same project extra. The Starlette test client uses its supported `httpx2` dependency.
- Validated server-side API clients, a deployment smoke-test script, initialization and HTTP-client tests, and a Docker Compose CI validation job.

### Improved

- Compose now waits for runtime initialization and API health; API readiness covers the dataset, model artifacts and metadata, and dashboard comparison reports.
- Dashboard live scenario/location actions call the main API, and assistant chat calls the assistant API using loopback defaults locally and Compose DNS inside containers. The advanced feature-vector view retains the shared in-process inference path.
- English and Spanish quick starts describe the one-command Docker flow, persisted generated resources, health checks, recovery, and the synthetic-data limitations.
- Compose explicitly targets the Linux x86-64 architecture represented by the hash lock, including under ARM Docker Desktop emulation. The CI workflow now includes a persistence check across a Compose shutdown and restart.

### Version and verification status

- The remote `v3.9.0` tag points to commit `16128ff`; the Python package and Compose image remain `0.3.8`. The public GitHub Releases page has no published releases, so this tag is not a GitHub Release. The repository README previously called V3.8 current, which accounts for the stale version shown on the repository landing page.
- Docker CLI and Compose are installed in the current audit environment, but the Docker Desktop Linux engine pipe is unavailable. Configuration parsing is available; this session cannot verify image build, startup, container health, network smoke checks, or persistence. A prior successful Docker run was described in the project request, but its logs are not present in this checkout and could not be independently repeated.

## [0.3.8] - 2026-10-09

### Added

- Reusable Python 3.12 application image and Docker Compose services for the main API, assistant API, and Streamlit dashboard.
- Read-only mounts for local synthetic data and model artifacts; services run non-root with dropped capabilities and loopback-only host ports.
- Safe `/ready` endpoints and service health checks that verify required local data/model files without loading or retraining them.
- Readiness tests, deployment documentation, and Compose environment port examples.

### Improved

- Documented local/container setup, operational troubleshooting, and the dashboard's actual in-process shared-service topology in English and Spanish.
- Bumped package version to 0.3.8.

### Validation

- All 153 Python tests pass; Ruff, Black, Python compilation, Compose YAML parsing, and `git diff --check` pass.
- Docker CLI is unavailable in the implementation environment, so Compose CLI validation, image build, health checks, and container smoke tests remain unverified.
- Model behavior, artifacts, and synthetic data are unchanged; deployment checks do not establish real-world forecast validity.

## [0.3.7] - 2026-10-08

### Added

- Shared JSON application logging, request correlation through `X-Request-ID`, and monotonic request lifecycle timing for both APIs.
- Traceable standard/scenario prediction, assistant, historical, and dataset-query operation events with privacy-safe metadata.
- Observability tests for correlation, log parsing, privacy, error handling, and handler idempotence.

### Improved

- Safe diagnostic correlation across requests and service operations while retaining sanitized client errors.
- Bumped package version to 0.3.7.

## [0.3.6] - 2026-10-07

### Improved

- Assistant dataset queries reuse the assistant service's validated, normalized query engine instead of rebuilding and copying its full dataframe per request.
- Scenario explanations reuse analog baselines computed during scenario construction and avoid reconstructing/scanning the complete historical dataframe for each prediction.
- Feature sensitivity scoring reuses its object-converted feature row while isolating each model input row.
- Bumped package version to 0.3.6.

### Performance audit

- Added structural regression checks for query-frame reuse and single analog selection per prediction; no machine-specific timing thresholds or query-result cache were added.

## [0.3.5] - 2026-10-06

### Added

- Bounded request bodies, assistant messages, session identifiers, and scenario context.
- Restrictive configurable CORS defaults, API security headers, and sanitized validation errors.
- Security regression coverage for schemas, query filters, HTTP behavior, and CORS.

### Improved

- Dataset filters now validate supported scalar types, values, and ranges as well as allowlisted columns.
- Assistant context sections and session identifiers are constrained, while in-memory sessions remain bounded by count and TTL.
- Bumped package version to 0.3.5.

## [0.3.4] - 2026-10-05

### Added

- Deterministic historical analysis of average next-hour connections and LOW/HIGH demand rates.
- Historical zone and time-period comparisons, peak-hour and peak-weekday analysis, and month-over-month span summaries.
- English and Spanish historical question suggestions and focused assistant tests.

### Improved

- Historical questions reuse the allowlisted dataset query engine and remembered zone context without replacing scenario state.
- Demand Explorer assistant prompts are arranged in compact rows.
- Bumped package version to 0.3.4.

## [0.3.3] - 2026-10-03

### Added

- Dashboard-aware deterministic assistant explanations for all nine existing sections, in English and Spanish.
- Optional dashboard section and current scenario result in the existing chat context.
- Conceptual explanations for classification and regression metrics, preserving synthetic-data and non-causality limits.
- Dashboard-context assistant tests and section-aware prompt suggestions.

### Improved

- Streamlit assistant now passes the last visited dashboard section and displayed scenario result.
- Bumped package version to 0.3.3.

## [0.3.2] - 2026-10-02

### Added

- Context-aware deterministic English and Spanish demand questions with synthetic-zone aliases and simple time extraction.
- Follow-up demand queries reuse the conversation's saved location and call the existing scenario prediction service.
- Clarifying responses for missing zones, unknown synthetic zones, and invalid times.
- Demand scenario example prompts in the existing assistant page.

## [0.3.1] - 2026-10-01

### Added

- Deterministic English and Spanish greeting, identity, and capabilities intents in the assistant.
- Basic punctuation and surrounding whitespace normalization for conversational matches.
- Unit coverage for the requested conversation examples and matching behavior.

### Changed

- Bumped package version to 0.3.1.

## [0.3.0] - 2026-09-30

### Added

- Location-and-time scenario builder with deterministic synthetic historical analogs, replay safeguards, and nearest-AP geospatial resolution.
- Separate next-hour connection regressor alongside the backward-compatible LOW/HIGH classifier.
- Validation-calibrated split-conformal prediction intervals and capacity-use estimates.
- Deterministic tool-grounded assistant service on port 8001 and allowlisted aggregate dataset queries.
- Nine-section Streamlit navigation, scenario prediction, interactive synthetic AP map, and advanced feature form.
- Regression and scenario service tests, model metadata, and V3 documentation.

### Changed

- Model training/evaluation now reports classifier and regressor metrics on the existing temporal split.
- Removed generated HTML evaluation charts; evaluation writes compact PNG figures and JSON/CSV metrics.
- Set package version to 0.3.0.

## [0.2.0] - 2026-09-29

### Changed

- Redesigned the Streamlit experience with explicit overview, exploration, analysis, prediction, performance, and about navigation.
- Removed runtime import-path mutations and rely on the editable `src/` package installation.
- Updated model metadata and generated evaluation reports from the current temporal holdout.
- Improved API, README, Spanish README, and technical documentation contracts and synthetic-data disclosures.

### Fixed

- Corrected the expected-missingness test to edit an existing datetime-indexed row.
- Made temporal split tests use consistent timestamps and added mixed-format parsing in split logic.
- Resolved Ruff import ordering and Black formatting findings.
- Bumped application/package version to 0.2.0.

## [0.1.0] - 2026-09-29

### Added

- Synthetic dataset generation
- Data validation
- Feature engineering
- Classification baseline models
- FastAPI prediction API
- Streamlit dashboard
- Automated tests
- Technical documentation
## V8.17.0 — Diagnostics comparison reliability

Strengthens offline diagnostics report comparison with structured compatibility findings, field-level reason codes, and safer read errors that do not reveal local paths. JSON and CSV comparisons remain read-only and deterministic. Product V8.17.0 maps to Python/Docker 0.8.17.

## V8.17.0 — Confiabilidad de comparación de diagnósticos

Refuerza la comparación offline con hallazgos estructurados de compatibilidad, códigos de motivo por campo y errores de lectura que no revelan rutas locales. La comparación JSON/CSV sigue siendo determinista y de solo lectura. V8.17.0 corresponde a Python/Docker 0.8.17.
## V9.1.0 — Complete bilingual documentation

Expands both READMEs with audience, purpose, feature workflows, data boundaries, operations, privacy limits, troubleshooting, and navigation. Adds a 56-tag evidence-based catalog, bilingual glossary, and documentation coverage checklist. Python/Docker package version: 0.9.1.

## V9.1.0 — Documentación bilingüe completa

Amplía ambos README con audiencia, propósito, flujos funcionales, límites de datos, operación, privacidad, solución de problemas y navegación. Agrega un catálogo basado en evidencia de 56 tags, glosario bilingüe y lista de cobertura documental. Versión del paquete Python/Docker: 0.9.1.
