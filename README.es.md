# WiFi Tunja Smart Predictor — V8.17.0

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://www.python.org/) [![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E)](https://scikit-learn.org/) [![FastAPI](https://img.shields.io/badge/FastAPI-API-009688)](https://fastapi.tiangolo.com/) [![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B)](https://streamlit.io/) [![pytest](https://img.shields.io/badge/pytest-tests-0A9EDC)](https://pytest.org/) [![Licencia MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Leer en [English](README.md)

**Versión actual:** Producto V8.17.0; paquete Python e imagen Docker `0.8.17`. Consulte la [guía de arquitectura](docs/architecture.md), la [referencia API](docs/api.es.md), la [guía de auditoría de evaluaciones](docs/evaluation-audit-trail.es.md), la [guía de exportación y verificación offline](docs/evaluation-audit-export.es.md), la [guía de monitoreo de deriva sintética](docs/synthetic-drift-monitoring.es.md), la [guía de orquestación de experimentos](docs/experiment-orchestration.es.md), la [guía de comparación avanzada](docs/experiment-comparison.es.md), la [guía de gates de evaluación](docs/experiment-evaluation-gates.es.md), la [guía del registro reutilizable de políticas](docs/evaluation-policy-registry.es.md), la [guía de inventario de artefactos ML](docs/model-artifact-inventory.md), la [guía de comparación de ejecuciones ML](docs/model-run-comparison.es.md) y el [historial de versiones](docs/release-history.md).

WiFi Tunja Smart Predictor combina su demostración sintética de clasificación horaria y estimación de conexiones con análisis descriptivos de un conjunto oficial MinTIC opcional. V7.5.0 resume la concentración de proveedores a partir de suscripciones fijas municipales informadas; no describe tráfico WiFi ni desempeño del servicio. V7.6.0 agrega diagnósticos de arquitectura sanitizados; V7.7.0 agrega contadores operativos privados; V7.8.0 inventaría artefactos ML sintéticos; V7.9.0 compara evaluaciones guardadas; V8.0.0 monitorea cambios de distribución entre particiones cronológicas sintéticas.

Se conservan las verificaciones de huellas de artefactos de V4.3.0 y la trazabilidad de predicciones y validaciones de V4.2.0. Consulte el [diseño de diagnósticos V4.4.0](docs/model-diagnostics.md) para ver el esquema, las métricas, las ventanas temporales y la comprobación de procedencia.

V8.1.0 agrega una base modular para experimentos ML reproducibles: ejecución sincrónica de candidatos sintéticos permitidos, estados y procedencia persistidos, API de historial/informes e interfaz de orquestación. Consulte la [guía de orquestación](docs/experiment-orchestration.es.md) y la [arquitectura](docs/architecture.md) para conocer límites y ciclo de vida.

V8.2.0 agrega comparación por pares de experimentos ML finalizados, con verificaciones de compatibilidad, dirección de métricas, procedencia y explicación de evidencia faltante o incompatible. No selecciona un mejor modelo universal. Consulte la [guía de comparación avanzada](docs/experiment-comparison.es.md).

V8.3.0 agrega gates configurables de aceptación por métricas para experimentos guardados compatibles. Los resultados son `PASSED`, `FAILED` o `INCONCLUSIVE`, incluyen evidencia por criterio e informe JSON versionado; son de solo lectura y nunca promueven modelos. Consulte la [guía de gates de evaluación](docs/experiment-evaluation-gates.es.md).

V8.4.0 agrega políticas de evaluación reutilizables con versiones inmutables, API paginada para el registro, consulta de versiones históricas e informes de evaluación por política. El dashboard permite crear perfiles/versiones, consultar versiones guardadas y evaluar experimentos finalizados con una versión seleccionada. Consulte la [guía del registro de políticas](docs/evaluation-policy-registry.es.md).

V8.5.0 persiste cada evaluación de política como una ejecución inmutable, agrega historial filtrable/paginado, informes JSON y comparación de ejecuciones con validación de compatibilidad. El dashboard permite filtrar, inspeccionar y comparar ejecuciones sin modificar políticas o experimentos anteriores. Consulte la [guía de historial de ejecuciones de políticas](docs/evaluation-policy-registry.es.md).

V8.6.0 registra un evento de auditoría local y privado por cada nueva evaluación de política, con digest SHA-256 determinista, historial paginado/filtrable y verificación de consistencia entre evento y ejecución. `VERIFIED` solo indica consistencia local; no significa autenticidad criptográfica ni almacenamiento invulnerable a modificaciones. Las ejecuciones anteriores sin evento aparecen como no verificables y permanecen intactas. Consulte la [guía de auditoría de evaluaciones](docs/evaluation-audit-trail.es.md).

V8.7.0 agrega descargas JSON y CSV filtradas con todos los registros coincidentes, metadatos de exportación, digests locales y estados de verificación. Las descargas no cambian registros guardados y usan una lista explícita de campos que protege la privacidad. Consulte la [guía de exportación de evidencias](docs/evaluation-audit-export.es.md).

V8.8.0 agrega un manifiesto por exportación y un verificador CLI offline. Verifica estructura JSON o CSV, filtros, cantidad de registros y un digest canónico compartido sin iniciar la aplicación ni acceder a la red o la base de datos. Ejemplo: `python scripts/verify_audit_export.py policy-evaluation-audit.csv policy-evaluation-audit.csv.manifest.json`. Un digest válido detecta cambios accidentales o inconsistencias; no prueba autenticidad ni impide que un operador privilegiado cambie tanto la evidencia como el manifiesto.

V8.9.0 agrega un historial local y opcional de verificaciones. Verifique con `python scripts/verify_audit_export.py EXPORTACION MANIFIESTO --save-history historial.sqlite`; liste resultados con `python scripts/verify_audit_export.py history list --store historial.sqlite --result VALID`; consulte un registro con `python scripts/verify_audit_export.py history show ID_VERIFICACION --store historial.sqlite`. El catálogo guarda solo metadatos de verificación, nunca el contenido de los registros exportados.

V8.10.0 agrega resúmenes JSON de solo lectura del historial guardado, que agrupan resultados coincidentes por estado y formato disponible e incluyen el rango de fechas. Ejemplo: `python scripts/verify_audit_export.py history summary --store historial.sqlite --from-utc 2026-11-01T00:00:00Z --result VALID`. Los conteos describen solo resultados de verificación local; no miden calidad del modelo, rendimiento WiFi ni confiabilidad del servicio.

V8.11.0 conserva JSON como salida predeterminada del resumen y agrega `--format csv`, con `--output resumen.csv` opcional. CSV exporta solo metadatos agregados y usa columnas y filas estables; consulte la [guía de exportación de auditoría](docs/evaluation-audit-export.es.md).

V8.12.0 agrega el comando offline y de solo lectura `history check`. Compara el resumen con agregados recalculados desde metadatos guardados y devuelve `CONSISTENT`, `INCONSISTENT` o `INDETERMINATE`; ejemplo: `python scripts/verify_audit_export.py history check --store historial.sqlite --result VALID`. Solo comprueba consistencia local, no autenticidad ni almacenamiento invulnerable.
V8.13.0 agrega snapshots inmutables y agregados del historial de verificaciones en el SQLite existente. Cree uno con `python scripts/verify_audit_export.py history snapshot --store historial.sqlite --result VALID`; liste con `history snapshots list`, consulte con `history snapshots show ID` o compare alcances compatibles con `history snapshots compare ID_ANTERIOR ID_NUEVO`. Las lecturas validan digests SHA-256 canónicos y los snapshots malformados generan un error explícito. Los digests solo detectan inconsistencias locales; no prueban autenticidad ni almacenamiento invulnerable. Consulte la [guía de exportación de auditoría](docs/evaluation-audit-export.es.md).
V8.14.0 agrega diagnósticos de solo lectura del catálogo, con conteos de validación y esquemas, rango UTC de creación, hallazgos privados y vista previa de antigüedad sin modificaciones. Ejemplo: `python scripts/verify_audit_export.py history snapshots diagnostics --store historial.sqlite --older-than-days 90`. El diagnóstico no modifica el almacén ni prueba autenticidad del digest; consulte la [guía de exportación](docs/evaluation-audit-export.es.md).
V8.15.0 agrega exportación JSON/CSV determinista de diagnósticos. JSON sigue como predeterminado; CSV usa columnas y filas escalares estables. Los archivos solo se crean si no existen y los diagnósticos no cambian SQLite. Consulte la [guía de exportación](docs/evaluation-audit-export.es.md).
V8.17.0 agrega comparación offline de informes JSON/CSV exportados. Comprueba compatibilidad con códigos de motivo estructurados y enumera valores escalares agregados, eliminados, cambiados, iguales y no disponibles sin acceder a SQLite ni a la red. Los errores de entrada evitan revelar rutas locales. Consulte la [guía de exportación](docs/evaluation-audit-export.es.md).




Consulte la [guía de arquitectura del sistema](docs/architecture.md) para ver los componentes, flujos de solicitudes y datos, servicios Compose y separación entre ML sintético y registros oficiales MinTIC.

Los modelos ML, evaluaciones guardadas, experimentos y monitoreo de deriva usan solo datos sintéticos; sus métricas no demuestran rendimiento predictivo para la demanda real de WiFi público ni para infraestructura municipal en Tunja. Los experimentos registran tarea, candidato, configuración, partición cronológica, huella del dataset y métricas sin modificar artefactos de producción. La deriva compara solo features permitidas y excluye objetivos, información futura y datos oficiales MinTIC. Un cambio estadístico no demuestra degradación del modelo. Las suscripciones oficiales son datos descriptivos, no evidencia de tráfico, congestión o saturación. Consulte la [guía de conectividad oficial](docs/official-connectivity.es.md), [metodología](docs/methodology.md), [limitaciones](docs/limitations.md), [guía de API](docs/api.es.md), [guía de observabilidad](docs/observability.md) y [guía del asistente](docs/assistant.md).

La sección **Real Connectivity Intelligence** usa una instantánea local opcional del conjunto oficial MinTIC [hwrp-3su3](https://www.datos.gov.co/Ciencia-Tecnolog-a-e-Innovaci-n/Accesos-Fijos-a-Internet-por-Proveedor-Departament/hwrp-3su3), filtrada por código DIVIPOLA 15001 y agregada por municipio, trimestre, proveedor, tecnología y velocidades informadas. V7.4.0 muestra calidad y cobertura de la instantánea; V7.5.0 resume participaciones de suscripciones fijas por proveedor y HHI para un trimestre seleccionado, sin extrapolar a calidad de servicio o red WiFi. Ejecute `python scripts/refresh_official_data.py` para actualizarla. El asistente determinista responde preguntas en inglés y español a partir de la misma instantánea cuando está disponible; no usa predicciones sintéticas como reemplazo de datos oficiales ausentes. Consulte [datos oficiales de conectividad](docs/official-connectivity.es.md).

**Límite de seguridad:** Las protecciones de API son una base práctica. No se incluyen autenticación, autorización, limitación de velocidad para producción, WAF ni despliegue probado mediante pentesting.

> **Solo datos sintéticos.** Los puntos de acceso, coordenadas, demanda, clima, eventos, métricas de red y valores históricos son simulados. No representan uso real de WiFi ni infraestructura municipal en Tunja.

> **Alcance de los datos oficiales:** MinTIC informa registros de suscripciones fijas a nivel municipal. No contiene cobertura barrial, disponibilidad en tiempo real, tráfico ni evidencia de saturación. Actualice con `python scripts/refresh_official_data.py`; una instantánea local válida se conserva cuando la fuente no está disponible.

## Inicio rápido con Docker

Requisito: instale e inicie Docker Desktop (o Docker Engine con Compose). La demostración en contenedores no requiere instalar Python en el host, crear un entorno virtual, generar los datos ni entrenar los modelos manualmente.

```powershell
git clone https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor.git
cd wifi-tunja-smart-predictor
docker compose up --build --wait --wait-timeout 900
```

En el primer inicio, `runtime-init` genera el dataset sintético, entrena los dos modelos existentes y los evalúa para crear el informe de diagnóstico en volúmenes administrados por Compose. Espere a que las API y el dashboard estén disponibles. Abra el dashboard en <http://localhost:8501>, la documentación de la API principal en <http://localhost:8000/docs> y la del asistente en <http://localhost:8001/docs>. Revise `docker compose ps`, siga los registros con `docker compose logs -f`, ejecute las pruebas HTTP desde el contenedor del dashboard con `docker compose exec -T dashboard python scripts/smoke_test.py` y detenga con `docker compose down`. Los volúmenes de datos/modelos persisten después de `down`; `docker compose down -v` elimina solo los volúmenes generados de este proyecto.

El registro V5.3.0 incluye verificaciones remotas aprobadas de compilación y arranque de Docker, smoke HTTP y persistencia; esta máquina local no tenía un daemon Docker activo. Consulte el [registro de validación V5.3.0](docs/releases/v5.3.0.md) para ver los resultados y el alcance de la auditoría.

V7.0.0 agrega la instantánea oficial opcional en un volumen Compose dedicado. Actualícela desde el contenedor del dashboard con `docker compose exec dashboard python scripts/refresh_official_data.py`; la API principal lee esa instantánea persistida y Compose la conserva al reiniciar. V7.1.0 agregó exportaciones CSV/JSON; V7.2.0 el historial; V7.3.0 la comparación de periodos; V7.4.0 la calidad y cobertura de datos. V7.5.0 agrega participaciones de suscripciones e HHI por proveedor para el periodo seleccionado, y muestra como no disponibles los cálculos afectados por datos incompletos.

## 1. Descripción del proyecto

El proyecto demuestra un flujo mantenible de clasificación y regresión con construcción de escenarios por ubicación y hora, evaluación temporal y uso mediante API o dashboard.

## 2. Funcionalidades

- Generador determinista y validación estructurada.
- Variables históricas con semántica temporal explícita.
- Particiones cronológicas de entrenamiento, validación y prueba.
- Cinco clasificadores y dos regresores base, con artefactos separados.
- Constructor determinista de escenarios, resolución de AP sintéticos y contexto histórico; sin telemetría en vivo ni clave de mapas de pago.
- Clasificador y regresor separados, entrenados con las mismas particiones cronológicas.
- Asistente determinista basado en herramientas y API independiente en el puerto 8001; no requiere credenciales LLM.
- Registros JSON de ciclo de solicitud y eventos operativos correlacionados con `X-Request-ID`, sin guardar mensajes ni cuerpos de solicitud.
- Protecciones básicas de API: límites de solicitudes, CORS controlado, encabezados de seguridad, errores de validación saneados y contexto restringido.
- Conversación básica en inglés y español para saludos, identidad y capacidades, sin distinguir mayúsculas ni puntuación externa.
- Consultas naturales de demanda con zonas, horas y contexto de ubicación reutilizado en preguntas posteriores.
- Explicaciones deterministas del asistente para las secciones del panel, escenarios actuales, indicadores y métricas, en inglés y español.
- Análisis histórico de demanda en inglés y español: comparación de zonas, frecuencia HIGH, horas/días pico y periodos del día.
- Diez secciones: resumen, escenario, explorador, análisis geográfico y de red, rendimiento, historial de experimentos, asistente, predicción avanzada y acerca de.
- Experimentos reproducibles de planificación de capacidad, persistidos en SQLite, con asignación determinista, historial paginado e informes JSON/Markdown. «Experiment History» compara dos escenarios guardados mediante la API existente, que verifica compatibilidad, y permite exportar la comparación con procedencia; la demanda y capacidad son datos sintéticos, no mediciones reales de WiFi público ni recomendaciones operativas.
- Inteligencia geoespacial con filtros por fechas inclusivas, zona, hora, día y clase de demanda sobre observaciones históricas generadas, y mapa sintético sin mosaicos externos.
- Banco de escenarios que compara predicciones fijas del modelo con supuestos alternativos de capacidad y presupuesto, guarda experimentos reproducibles y exporta informes con el análisis.
- El banco también permite optimizar asignaciones enteras deterministas para minimizar déficits sintéticos totales o ponderados explícitamente; consulte [método y restricciones](docs/optimizacion.md).
- V6.2.0 agrega análisis acotado de sensibilidad sintética de demanda por zona y barridos de presupuesto sobre optimizaciones guardadas; consulte la [guía de sensibilidad y robustez](docs/robustness.es.md). Estos casos seleccionados no estiman probabilidades ni confiabilidad real.
- V6.3.0 agrega una API de evaluación temporal acotada y una vista en Model Performance con informes versionados JSON/Markdown; consulte la [guía](docs/temporal-evaluation.es.md). Los resultados usan solo datos sintéticos.
- V7.0.0 integra una instantánea local opcional de accesos fijos oficiales de MinTIC para Tunja, con procedencia, análisis por periodo y respaldo sin conexión; no representa saturación real. Consulte [datos oficiales de conectividad](docs/official-connectivity.es.md).
- V6.5.0 agrega explicaciones breves al pasar el cursor sobre las métricas de clasificación y regresión en Model Performance.

## Inicio rápido de desarrollo local

Para desarrollo local, instale con `python -m pip install -e ".[dev]"`, entrene ambos modelos con `python scripts/train_model.py` y evalúe con `python scripts/evaluate_model.py`. Inicie el dashboard con `streamlit run app/dashboard.py`, la API principal con `uvicorn api.main:app --reload --port 8000` y el asistente con `uvicorn assistant_api.main:app --reload --port 8001`. `pyproject.toml` es la fuente única de dependencias; los dos archivos `requirements` son entradas de compatibilidad. El desarrollo local admite Python 3.11 o posterior; CI y el contenedor usan Python 3.12. Las dependencias de ejecución bloqueadas con hashes se dirigen a Linux x86-64; Compose selecciona `linux/amd64` para permitir emulación en Docker Desktop sobre equipos ARM.

Consulte [Predicción de escenarios](docs/scenario_prediction.md), [Asistente](docs/assistant.md), [Rendimiento](docs/performance.md), [Geoespacial](docs/geospatial.md), [Seguridad](docs/security.md) y [Limitaciones, privacidad y seguridad](docs/limitations.md).

La API incluye `POST /evaluation/temporal`, `POST /experiments/scenarios`, `POST /experiments/what-if`, V6.1 `POST /experiments/optimize`, V6.2.0 `POST /experiments/robustness`, `GET /experiments` con paginación, `GET /experiments/{id}` y `GET /experiments/{id}/report` en JSON o Markdown. El historial acepta filtros `search`, `zone_id`, `start_date` y `end_date`, aplicados antes de paginar, y devuelve analíticas del resultado filtrado junto con la página solicitada. Las fechas límite usan la fecha UTC de creación e incluyen ambos extremos. Las analíticas agrupan experimentos por ID de zona sintética y fecha UTC de creación, resumen capacidad configurada por zona y presupuesto por experimento, y resumen estimaciones guardadas en `result.zones[].demand`. Mínimo, máximo, media y mediana se muestran con al menos dos observaciones válidas. La clase de demanda no está disponible en los registros guardados. Las rutas usan el puerto 8000. Consulte [referencia API en español](docs/api.es.md), [evaluación temporal](docs/temporal-evaluation.es.md), [planificación de capacidad](docs/capacity-planning.md), [experimentos e informes](docs/experiments.md), el [banco de escenarios](docs/scenario-workbench.md), [optimización](docs/optimizacion.md) y [sensibilidad y robustez](docs/robustness.es.md).

Para guardar un experimento, abra **Live Scenario**, elija una zona y hora sintéticas, ejecute la predicción, indique la capacidad simulada y un presupuesto opcional de conexiones y pulse **Run and save experiment**. **Experiment History** permite buscar por ID o nombre, filtrar por ID de zona sintética y rango inclusivo de fechas UTC de creación; muestra analíticas de todo el resultado filtrado, no solo de la página visible. Use **Clear filters** para volver al historial completo. Las analíticas distinguen el total de registros coincidentes de las observaciones disponibles por métrica, agrupan IDs de zona configurada y fechas `created_at_utc` (no fechas del escenario), resumen capacidad configurada, presupuestos, estimaciones guardadas y campos incompletos. Los registros con integridad inválida se cuentan en el resumen de integridad, pero se excluyen de agrupaciones por zona y analíticas numéricas. La clase de demanda no está guardada. Seleccione un experimento para inspeccionar su fecha/hora del escenario, IDs de zonas sintéticas y capacidades configuradas, presupuesto, estimaciones por zona, integridad, huella del dataset, versiones de modelos y huellas de artefactos disponibles. Los campos ausentes se identifican como no registrados y no se infieren. Siguen disponibles los informes individuales JSON/Markdown y la comparación de experimentos con sus exportaciones JSON/Markdown. La compatibilidad exige igualdad de hora del escenario, huella del dataset, huellas de artefactos de modelo y versiones registradas. Los experimentos y sus diferencias usan datos sintéticos; no son mediciones de WiFi público real ni recomendaciones operativas.

## 3. Problema

Clasificar el nivel esperado para una hora de predicción. `demand_level` es el objetivo principal (`LOW`/`HIGH`); esto no es un servicio de producción.

## 4. Arquitectura

```text
CSV sintético → validación/deduplicación → partición temporal → pipeline sklearn
                                                           ↙               ↘
                                                    API FastAPI       Streamlit
```

La lógica reutilizable está en `src/wifi_tunja_smart_predictor/`. Consulte [arquitectura](docs/architecture.md).

## 5. Dataset

`data/raw/wifi_tunja_public.csv` contiene aproximadamente 60.000 filas, 55 columnas, 30 puntos de acceso y 12 zonas sintéticas en 2024–2025. Incluye valores faltantes esperados y duplicados exactos.

## 6. Aviso sobre los datos

**El dataset es sintético y fue generado para desarrollo de software, experimentación de machine learning, demostración y propósitos de portafolio.** Todas las observaciones, coordenadas, clima, eventos, red y valores históricos son simulados.

## 7. Flujo de ML

Preparación valida, elimina duplicados solo de la copia procesada y genera variables. Los pipelines combinan ingeniería, `ColumnTransformer` y estimador; el preprocesamiento se ajusta solo con entrenamiento.

## 8. Prevención de fugas

La marca temporal es el instante de predicción. Las variables históricas preceden ese instante y las métricas de red resumen el periodo anterior. `demand_level` y `connections_next_hour` nunca son entradas. Las particiones son temporales.

## 9. Modelos

La clasificación compara cinco modelos y selecciona por F1 de `HIGH` en validación. La regresión compara Random Forest y HistGradientBoosting y selecciona por MAE de validación. Un intervalo split conformal usa residuos de validación; la cobertura de prueba se informa aparte.

## 10. Evaluación

Se reportan exactitud, precisión, exhaustividad, F1, ROC-AUC y matriz de confusión. **La evaluación se basa en datos sintéticos.** Consulte [métricas](reports/metrics/selected_model_test_metrics.json) y [metadatos](models/model_metadata.json); no representan precisión real.

Model Performance presenta el [informe de diagnóstico versionado](docs/model-diagnostics.md) con versión del modelo, fecha de evaluación, métricas principales de clasificación y regresión y el aviso de datos sintéticos. Cada ventana cronológica usa solo filas sintéticas anteriores; los resultados no validan demanda pública real de WiFi.

## 11. Dashboard

Ejecute `streamlit run app/dashboard.py`. Incluye diez secciones, escenarios por ubicación/hora, mapa de AP sintéticos, historial de experimentos y asistente determinista. No presenta telemetría en vivo.

## 12. API

Ejecute `uvicorn api.main:app --reload`; Swagger: [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Endpoints: `GET /health`, `GET /model-info`, `POST /predict`. Consulte [contratos](docs/api.md).

## 13. Estructura

`api/` API; `app/` dashboard; `data/` datasets; `docs/` documentación; `models/` artefactos; `notebooks/` análisis; `reports/` resultados; `scripts/` flujo de trabajo; `src/` paquete; `tests/` pruebas.

## 14. Instalación

Requiere Python 3.11+.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## 15. Generar datos

`python scripts/generate_synthetic_dataset.py` genera el CSV sintético de origen.

## 16. Preparar datos

`python scripts/prepare_data.py` valida y escribe los archivos procesados sin modificar el origen.

## 17. Entrenar

`python scripts/train_model.py`

## 18. Evaluar

`python scripts/evaluate_model.py`

## 19. Ejecutar la API

`uvicorn api.main:app --reload`

## 20. Ejecutar el dashboard

`streamlit run app/dashboard.py`

## 21. Pruebas y calidad

`pytest -q` · `ruff check .` · `black --check .`

## 22. Limitaciones

Las observaciones de entrenamiento y los resultados de evaluación de los modelos son sintéticos. La página opcional de conectividad oficial muestra agregados de accesos fijos a internet por municipio y trimestre; no es telemetría WiFi, conteo de suscriptores ni un conjunto de validación de modelos en el mundo real. La fuente se consulta bajo demanda y se guarda localmente; no ofrece mediciones por barrio, condiciones de red en vivo ni monitoreo de modelos. Los intervalos pueden perder cobertura ante cambios de distribución; la sensibilidad local no es causal. La capacidad usa conexiones como aproximación.

## 23. Mejoras futuras

Fuentes verificadas con resolución por barrio, despliegue y monitoreo requieren trabajo futuro, fuera de este prototipo.

## 24. Autor

Creado por [OAlexProgramerO](https://github.com/OAlexProgramerO). [Repositorio](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor).
