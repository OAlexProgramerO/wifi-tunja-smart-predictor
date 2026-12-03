# Project glossary / Glosario del proyecto

| Term / Término | Meaning / Significado |
| --- | --- |
| Assistant / Asistente | Deterministic intent-and-provider component that answers supported questions from allowlisted project data. / Componente determinista de intenciones y proveedores que responde preguntas compatibles con datos permitidos. |
| Artifact fingerprint / Huella de artefacto | SHA-256 digest used to identify artifact bytes for local traceability. It is not proof of authorship. / Digest SHA-256 para identificar bytes de un artefacto; no prueba autoría. |
| Chronological split / División cronológica | Train, validation, and test partitioning that preserves time order. / Partición de entrenamiento, validación y prueba que respeta el orden temporal. |
| Drift / Deriva | Statistical distribution difference between synthetic reference and evaluation features. It is not proof of real-world degradation. / Diferencia estadística entre distribuciones sintéticas; no prueba degradación real. |
| Evaluation gate / Gate de evaluación | Configurable metric criteria yielding pass, fail, or inconclusive evidence for a compatible saved run. / Criterios de métricas que producen evidencia aprobada, fallida o inconclusa para una ejecución compatible. |
| Fingerprint / Huella | Stable digest calculated from defined input bytes or canonical metadata. / Digest estable calculado desde bytes o metadatos canónicos definidos. |
| HHI | Herfindahl–Hirschman Index calculated from provider shares in reported fixed-internet subscriptions; it does not describe WiFi traffic. / Índice calculado con participaciones de suscripciones fijas informadas; no describe tráfico WiFi. |
| MinTIC | Colombia's Ministry of Information Technologies and Communications; this project uses optional municipal descriptive data. / Ministerio TIC de Colombia; el proyecto usa datos descriptivos municipales opcionales. |
| Provenance / Procedencia | Recorded origin, versions, configuration, fingerprints, and evaluation window for a result. / Origen, versiones, configuración, huellas y ventana de evaluación registradas. |
| Snapshot / Instantánea | Locally persisted data copy or immutable aggregate record, depending on the relevant module. / Copia local de datos o registro agregado inmutable, según el módulo. |
| Synthetic data / Datos sintéticos | Generated observations and labels used for demonstration and ML workflows, not real Tunja WiFi measurements. / Observaciones y etiquetas generadas; no son mediciones reales de WiFi en Tunja. |
| Target leakage / Fuga del objetivo | Use of target or future information in model features or evaluation. / Uso de información objetivo o futura como característica o evaluación. |
| Verification digest / Digest de verificación | Local consistency value used to detect mismatches; it does not provide cryptographic authenticity or tamper-proof storage. / Valor de consistencia local; no acredita autenticidad criptográfica ni almacenamiento inviolable. |

| API contract / Contrato API | The versioned request/response shape, validation rules, and error semantics exposed by a route. / Forma versionada de solicitud/respuesta, reglas de validación y semántica de errores de una ruta. |
| Liveness / Vitalidad | A shallow signal that a process responds; it does not establish that dependencies or models are usable. / Señal básica de respuesta del proceso; no demuestra que modelos/dependencias funcionen. |
| Readiness / Disponibilidad operativa | A deeper check that required runtime resources are present and usable for service work. / Comprobación más profunda de recursos necesarios para prestar el servicio. |
| Runtime initialization / Inicialización de ejecución | First-run generation and validation of container-managed synthetic assets before application services start. / Generación y validación inicial de recursos sintéticos administrados por contenedores. |
| Named volume / Volumen con nombre | Docker-managed persistent storage declared by Compose and retained across normal container removal. / Almacenamiento persistente administrado por Docker y declarado en Compose. |
