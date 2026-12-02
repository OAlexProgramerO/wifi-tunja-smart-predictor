# Exportación de evidencias de auditoría

V8.7 agrega exportación de solo lectura para la auditoría local de evaluaciones de políticas de V8.6. Las exportaciones reutilizan los mismos filtros exactos y rangos de fechas UTC inclusivos del historial, e incluyen todas las filas coincidentes, no solo la página visible del dashboard.

## API

- `GET /ml-experiments/policy-audit/export.json`
- `GET /ml-experiments/policy-audit/export.csv`
- `GET /ml-experiments/policy-audit/export.manifest.json?export_format=json|csv`

Ambos endpoints aceptan filtros opcionales `policy_id`, `policy_version`, `experiment_id`, `outcome`, `execution_source`, `created_from_utc` y `created_to_utc`. Los límites de fecha deben ser marcas ISO ordenadas y con zona UTC. Rangos inválidos devuelven HTTP 422. Los resultados se ordenan por fecha descendente e ID de auditoría ascendente si las fechas coinciden. El orden de registros JSON es estable; la fecha de generación cambia naturalmente entre solicitudes.

El documento JSON incluye `export_schema_version`, `generated_at_utc`, `applied_filters`, `record_count` y `records`. Cada registro contiene una lista permitida de identificadores de auditoría/ejecución/evento, referencias a experimento y política si están disponibles, fecha, origen, resultado, digest local, estado/motivos de verificación y campos seleccionados de procedencia sintética. Se excluyen propiedades desconocidas del evento. Si el JSON está ausente o malformado, se representan los metadatos disponibles de la ejecución relacionada con estado `UNVERIFIABLE`, sin copiar el contenido corrupto.

El CSV usa columnas fijas. Su primera fila de datos tiene `row_type=metadata` e incluye esquema, fecha de generación, JSON canónico de filtros y cantidad de registros. Las siguientes filas tienen `row_type=audit_record`; una exportación vacía conserva el encabezado y la fila de metadatos.

Los filtros de auditoría del dashboard controlan ambas descargas. “Preparar exportaciones completas filtradas” solicita JSON y CSV usando solo los filtros; omite deliberadamente el `limit` y `offset` de la página visible.

## Manifiesto offline y verificación CLI (V8.8)

El dashboard genera un manifiesto separado para cada respuesta JSON/CSV descargada y ofrece los cuatro archivos: exportación JSON, manifiesto JSON, exportación CSV y manifiesto CSV. El endpoint API de manifiesto usa los mismos filtros y permite `export_format=json` o `export_format=csv`. Si solicita por separado una exportación API y su manifiesto, use los mismos filtros; si los registros coincidentes cambian entre solicitudes, la verificación detectará la diferencia. Los manifiestos del dashboard se calculan directamente desde los bytes descargados.

Ejemplos:

```powershell
python scripts/verify_audit_export.py policy-evaluation-audit.json policy-evaluation-audit.json.manifest.json
python scripts/verify_audit_export.py policy-evaluation-audit.csv policy-evaluation-audit.csv.manifest.json
```

El verificador solo lee archivos locales y usa la biblioteca estándar. Sin `--save-history`, no inicia FastAPI/Streamlit, no abre SQLite ni accede a la red. Termina con código `0` para `VALID`, `1` para `INVALID` y `2` para `UNSUPPORTED`; imprime el estado y una razón breve. Archivos/manifiestos malformados, filtros/cantidades distintas y cambios en el digest de registros son inválidos. Versiones desconocidas de manifiesto/exportación, formatos o canonicalización no son compatibles.

### Digest de registros canónico

Primero se analizan los registros JSON y CSV a los mismos objetos de campos permitidos y privados. El arreglo ordenado `records` se serializa como UTF-8 con claves de objetos ordenadas recursivamente, separadores compactos, Unicode sin escapar y rechazo de números no finitos. Equivale a `json.dumps(records, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")`. Se conserva el orden del arreglo. El manifiesto guarda el SHA-256 hexadecimal en minúsculas de esos bytes e identifica esta regla como `json-sort-keys-compact-utf8-v1`. El escape CSV, saltos de línea e indentación JSON no afectan el digest; cambiar un registro o su orden sí.

El manifiesto incluye `manifest_schema_version`, `export_format`, `canonicalization`, `generated_at_utc`, `record_count`, `applied_filters` y `records_sha256`. Su fecha no se incluye en el digest de registros. La verificación también compara formato, filtros, esquema y cantidad con la exportación.

## Integridad y límites de datos

Los digests exportados conservan los valores y semántica de verificación de V8.6; las exportaciones no regeneran, actualizan ni reparan eventos o digests guardados. `VERIFIED`, `INVALID` y `UNVERIFIABLE` continúan siendo estados distintos. El digest local permite comprobar consistencia, pero no autenticidad criptográfica ni almacenamiento invulnerable a cambios; un operador privilegiado podría reescribir tanto el evento como su digest.

El exportador usa una lista explícita de campos y no serializa informes completos ni diccionarios de eventos sin filtrar. No exporta mensajes de chat, cuerpos de solicitudes, credenciales, datos personales ni cabeceras sensibles. Los informes solo cubren evaluaciones de políticas ML sintéticas; no incluyen los datos descriptivos oficiales de conectividad MinTIC.

Un resultado offline `VALID` solo comprueba que los registros de la exportación coinciden con el manifiesto bajo la canonicalización documentada. No es una firma, prueba de origen ni garantía contra modificaciones: quien pueda reemplazar ambos archivos también puede cambiar el digest del manifiesto.

## Historial local de verificaciones (V8.9)

Guardar es opcional. Añada `--save-history RUTA.sqlite` a una verificación para persistir una fila local:

```powershell
python scripts/verify_audit_export.py policy-evaluation-audit.json policy-evaluation-audit.json.manifest.json --save-history verification-history.sqlite
python scripts/verify_audit_export.py history list --store verification-history.sqlite --result VALID --limit 25 --offset 0
python scripts/verify_audit_export.py history list --store verification-history.sqlite --from-utc 2026-11-01T00:00:00Z --to-utc 2026-11-30T23:59:59Z
python scripts/verify_audit_export.py history summary --store verification-history.sqlite --from-utc 2026-11-01T00:00:00Z --result VALID
python scripts/verify_audit_export.py history show ID_VERIFICACION --store verification-history.sqlite
```

`history summary` acepta `--result`, `--from-utc` y `--to-utc`; agrega todas las filas coincidentes sin paginación. Sus campos JSON deterministas son `history_schema_version`, `filters`, `total_records`, `result_counts`, `format_counts`, `missing_format_count` y `date_range_utc` (`null` si no hay coincidencias). Los conteos por resultado siempre incluyen los tres estados. Los formatos nulos/desconocidos se informan aparte. Este resumen usa solo metadatos: las cantidades no miden calidad del modelo, rendimiento WiFi ni confiabilidad del servicio. Resumen/listado/detalle abren SQLite en modo de solo lectura.

El JSON del historial tiene esquema fijo, claves ordenadas y orden estable por fecha de verificación descendente y luego ID ascendente; `limit`/`offset` permiten paginar de forma estable. Cada fila contiene solo ID y fecha de verificación, nombre base y formato de exportación, versión de esquema del manifiesto, cantidad de registros, digest y resultado. El contenido de los registros exportados nunca se copia a SQLite ni a los informes. El comando normal sigue sin guardar historial salvo que se proporcione `--save-history`. Los errores de consulta del historial devuelven código `3`. Para listar se requiere un almacén existente; un almacén SQLite ausente, dañado o incompatible produce un error claro y nunca se recrea, reinicia ni migra silenciosamente. El historial contiene metadatos locales y no es un sistema de eventos de auditoría adicional.

El historial corresponde solo a evidencias de evaluación de políticas ML sintéticas y no incluye registros descriptivos oficiales MinTIC.

## Salida CSV del resumen (V8.11)

`history summary` continúa usando JSON determinista en la salida estándar de forma predeterminada. Seleccione CSV explícitamente; opcionalmente escriba cualquiera de los formatos en un archivo UTF-8:

```powershell
python scripts/verify_audit_export.py history summary --store verification-history.sqlite
python scripts/verify_audit_export.py history summary --store verification-history.sqlite --format csv
python scripts/verify_audit_export.py history summary --store verification-history.sqlite --result INVALID --from-utc 2026-11-01T00:00:00Z --format csv --output resumen-verificacion.csv
```

CSV usa UTF-8 sin marca BOM, finales de línea LF, columnas en orden fijo y `\n` como terminador de registro. Incluye una fila `summary`, tres filas `result` en orden `VALID`, `INVALID`, `UNSUPPORTED` y luego una fila `format` por cada formato disponible en orden alfabético. Los valores opcionales ausentes son celdas vacías; los conteos numéricos cero se escriben como `0`.

| Columna | Significado |
| --- | --- |
| `row_type` | Tipo de fila: `summary`, `result` o `format` |
| `history_schema_version` | Esquema del historial existente, en la fila resumen |
| `filter_result`, `filter_from_utc`, `filter_to_utc` | Filtros aplicados al resumen |
| `total_records` | Cantidad de verificaciones coincidentes con los filtros |
| `result` | Estado de cada fila de resultados |
| `result_count` | Cantidad para ese estado |
| `export_format` | Formato disponible en cada fila de formato |
| `format_count` | Cantidad para ese formato |
| `missing_format_count` | Filas coincidentes sin metadatos de formato |
| `date_range_from_utc`, `date_range_to_utc` | Marcas temporales mínima y máxima; vacías si no hay coincidencias |

JSON y CSV usan el mismo servicio y filtros; sus totales y conteos por grupo coinciden. El CSV solo contiene metadatos agregados de verificación; no incluye nombres de archivo, evidencias ni campos sensibles. Los conteos describen resultados locales, no autenticidad, calidad del modelo, rendimiento WiFi ni confiabilidad operativa. Un `--format` no soportado se rechaza; los errores de archivo de salida devuelven código `3`.

## Comprobación de integridad del resumen (V8.12)

Use `history check` para comparar el resumen existente con un recálculo sobre los mismos metadatos coincidentes. Es de solo lectura, funciona offline y acepta los mismos filtros de resultado/fecha:

```powershell
python scripts/verify_audit_export.py history check --store verification-history.sqlite
python scripts/verify_audit_export.py history check --store verification-history.sqlite --result VALID --from-utc 2026-11-01T00:00:00Z --to-utc 2026-11-30T23:59:59Z
```

El comando siempre genera JSON determinista. `CONSISTENT` (código `0`) significa que el total, conteos de resultados/formatos, formatos faltantes, rango de fechas, esquema y filtros coinciden entre el servicio de resumen y el recálculo. `INCONSISTENT` (código `1`) incluye hallazgos como diferencias de conteos o límites de fecha. `INDETERMINATE` (código `2`) significa que el almacén no está disponible o que las filas coincidentes no contienen metadatos suficientes/compatibles. Filtros inválidos y errores de uso CLI devuelven error no cero; el historial no se repara ni modifica.

Ejemplo de informe `CONSISTENT` (aquí se abrevian otros campos):

```json
{
  "integrity_report_schema_version": "1.0",
  "status": "CONSISTENT",
  "filters": {"result": null, "from_utc": null, "to_utc": null},
  "records_checked": 2,
  "findings": [],
  "summary": {"total_records": 2, "result_counts": {"VALID": 2}},
  "recomputed_summary": {"total_records": 2, "result_counts": {"VALID": 2}}
}
```

El arreglo `findings` contiene códigos legibles por máquina, campos afectados y valores observados/recálculados cuando existen. La comprobación solo detecta desacuerdos entre los metadatos locales y los agregados derivados. No valida exportaciones de origen, digests, autenticidad, no repudio ni almacenamiento invulnerable; un operador privilegiado puede cambiar la base local. Estos conteos locales no son métricas ML sintéticas, estadísticas oficiales MinTIC, calidad del modelo, rendimiento WiFi ni confiabilidad operativa.

## Snapshots persistidos del resumen (V8.13)

Los snapshots guardan un resumen agregado e inmutable en el mismo almacén SQLite local. Incluyen ID aleatorio, fecha UTC normalizada, versión de esquema, filtros normalizados, resumen agregado y digest SHA-256 del JSON canónico (UTF-8, claves ordenadas, separadores compactos y sin escape ASCII). No copian filas de verificación, nombres de exportaciones, evidencias ni rutas. Al guardar sobre un almacén V8.12 se aplica una migración aditiva; los comandos de solo lectura pueden consultar almacenes V8.12 sin migrarlos.

```powershell
python scripts/verify_audit_export.py history snapshot --store historial.sqlite --result VALID
python scripts/verify_audit_export.py history snapshots list --store historial.sqlite --limit 20
python scripts/verify_audit_export.py history snapshots show ID_SNAPSHOT --store historial.sqlite
python scripts/verify_audit_export.py history snapshots compare ID_ANTERIOR ID_NUEVO --store historial.sqlite
```

Cada lectura valida el esquema, la consistencia de agregados y el digest. IDs ausentes, datos malformados, esquemas desconocidos y digests distintos generan un error CLI; nunca se reparan snapshots. Solo se comparan snapshots con el mismo esquema y filtros normalizados idénticos de resultado/fecha. `INCOMPATIBLE` explica diferencias de alcance; `COMPARED` informa solo diferencias agregadas. El digest detecta inconsistencias locales, pero no prueba autenticidad ni impide que un operador privilegiado reescriba el contenido y su digest. Los snapshots son metadatos locales de verificación, separados de resultados ML sintéticos y datos descriptivos oficiales MinTIC.

## Diagnósticos del almacenamiento de snapshots (V8.14)

Ejecute un informe de solo lectura, con vista previa opcional de antigüedad:

```powershell
python scripts/verify_audit_export.py history snapshots diagnostics --store historial.sqlite
python scripts/verify_audit_export.py history snapshots diagnostics --store historial.sqlite --older-than-days 90
```

El JSON determinista incluye la hora UTC de generación, disponibilidad del catálogo, total, conteos por esquema y estado de validación, digests validados, rango de creación disponible y hallazgos agregados privados. Los estados son `VALID`, `INVALID`, `UNREADABLE`, `UNSUPPORTED_VERSION` e `INCOMPLETE`. La vista previa informa el corte UTC, cantidad de registros anteriores al corte por estado y marcas de tiempo ausentes/inválidas; nunca elimina ni cambia registros. Los diagnósticos usan SQLite de solo lectura y el mismo validador/digest que las consultas de detalle y listado. Un almacén o catálogo ausente devuelve `catalog_status: UNAVAILABLE` (código `2`); un diagnóstico completado devuelve `0`, aunque encuentre datos inválidos o versiones desconocidas. Una antigüedad inválida produce error CLI. Un digest local `VALID` indica consistencia según la serialización canónica documentada, no autenticidad, no repudio ni almacenamiento invulnerable. El informe no mide calidad del modelo ni demanda/rendimiento WiFi.

Los campos incluyen `diagnostics_schema_version`, `generated_at_utc`, `catalog_status`, `total_snapshot_count`, `snapshot_schema_version_counts`, `validation_status_counts`, `valid_digest_count`, `invalid_or_digest_mismatched_count`, `unreadable_snapshot_count`, `incomplete_snapshot_count`, `unsupported_version_count`, `creation_time_range_utc`, `retention_preview` y `findings`. El objeto de retención contiene `status`, `older_than_days`, `cutoff_utc`, `older_snapshot_count`, `older_validation_status_counts`, `timestamp_missing_count` y `timestamp_invalid_count`. Esquemas que no pueden representarse con seguridad se agrupan bajo `unrecognized`; los hallazgos contienen solo códigos/conteos agregados y explicaciones fijas, nunca IDs, payloads JSON, nombres de archivo ni digests.

Los diagnósticos pueden guardarse como JSON o CSV normalizado. JSON también es el formato predeterminado de salida estándar; CSV se imprime con `--format csv`. Los archivos se crean en modo exclusivo: nunca se sobrescribe un archivo existente y la carpeta de destino debe existir. Errores al escribir devuelven error CLI `3`.

```powershell
python scripts/verify_audit_export.py history snapshots diagnostics --store historial.sqlite --format json --output diagnosticos-snapshots.json
python scripts/verify_audit_export.py history snapshots diagnostics --store historial.sqlite --format csv --output diagnosticos-snapshots.csv --older-than-days 90
python scripts/verify_audit_export.py history snapshots diagnostics --store historial.sqlite --format csv
```

CSV usa UTF-8 sin BOM, finales LF, escape CSV estándar y estas columnas en orden: `report_schema_version`, `generated_at_utc`, `section`, `category`, `count`, `status`, `detail`. Las filas tienen orden estable: total del catálogo, estados ordenados, esquemas ordenados, totales de validación, rango de creación, valores/estados de retención y hallazgos en el orden del informe. Cada celda es escalar; los objetos anidados se expanden en filas separadas. Valores opcionales se dejan vacíos. CSV y JSON exportan el informe ya calculado y nunca modifican SQLite.

## Comparación offline de informes de diagnóstico (V8.16)

Compare dos informes V8.14+ exportados previamente, sin abrir la base del historial ni acceder a la red:

```powershell
python scripts/verify_audit_export.py history snapshots compare-reports antes.json despues.json
python scripts/verify_audit_export.py history snapshots compare-reports antes.json despues.csv --output comparacion.json
```

Los informes JSON y CSV se normalizan a los mismos campos escalares permitidos. El resultado JSON determinista incluye nombre de cada archivo (solo nombre base), formato, versión de esquema, hora UTC de comparación, estado de compatibilidad/resultado y listas ordenadas de valores `added`, `removed`, `changed`, `unchanged` y `unavailable`. Las categorías se comparan por ruta; las que aparecen solo en un informe se indican como agregadas o eliminadas. Los valores nulos o ausentes nunca se convierten en cero: campos requeridos ausentes, estructura malformada o esquemas no soportados producen `INCOMPATIBLE`; los valores no disponibles aparecen con motivo y generan resultados `PARTIAL`. La hora de comparación es el único campo variable por tiempo; el servicio Python permite fijarla para reproducir el informe. El CLI escribe JSON a salida estándar o crea un archivo nuevo sin sobrescribir uno existente. Los códigos son `0` para comparaciones compatibles, `1` para evidencia incompatible y `3` para errores de lectura/escritura (errores de sintaxis los maneja argparse).

La comparación informa diferencias y comprobaciones de consistencia local únicamente. No prueba autenticidad, almacenamiento a prueba de cambios, calidad del modelo, rendimiento WiFi ni condiciones reales de red. Funciona offline y en modo de solo lectura; no usa SQLite, no cambia archivos de entrada ni incluye mensajes de hallazgos, contenido de snapshots, rutas de base de datos o digests en el resultado.

### Motivos de compatibilidad (V8.17)

Los informes incompatibles devuelven objetos ordenados con `report` (`report_a` o `report_b`), un `code` estable y un `field` sanitizado cuando el motivo identifica un campo. Los códigos distinguen campos ausentes/inválidos, estructuras malformadas, esquemas no soportados, categorías duplicadas/desconocidas y totales inconsistentes. Son códigos de diagnóstico, no mensajes sin filtrar del sistema de archivos o del parser. Los errores de lectura son genéricos; los errores JSON solo pueden incluir línea y columna. CSV debe estar en UTF-8 (se acepta BOM). Estructuras desconocidas se rechazan como incompatibles, sin interpretarlas como cero.

### Formatos de salida de comparación (V8.18)

JSON sigue como formato predeterminado y canónico. Use `--format csv` o `--format markdown` para formatos alternos; ambos incluyen metadatos de origen, hora de comparación, estados de compatibilidad/resultado y hallazgos. CSV tiene columnas fijas y orden estable, codificación UTF-8 y finales LF. Markdown presenta un resumen legible y una tabla. `--output ARCHIVO` crea un archivo nuevo en modo exclusivo y rechaza archivos existentes, incluidos los informes de origen. La operación es offline y no persiste datos.

### Comparación en el dashboard (V8.19)

The ML experiments section acepta dos informes JSON/CSV de hasta 2 MiB cada uno, los compara localmente, permite filtrar por tipo de cambio y sección, y ofrece descargas JSON, CSV y Markdown. Los archivos temporales se eliminan al terminar. Los errores se muestran de forma genérica. El contenido cargado no se persiste ni se envía a servicios externos.
