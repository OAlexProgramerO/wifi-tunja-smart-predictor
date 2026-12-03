# Lista de verificación del release estable de portafolio V10.0.0

“Estable” describe el software versionado y sus flujos locales/Compose documentados. No significa que el sistema pueda exponerse directamente en producción pública ni que las predicciones sintéticas estén validadas frente a demanda WiFi real de Tunja.

## Compuertas de aceptación

- [x] Los cinco releases intermedios 0.9.1–0.9.5 están publicados y registrados en `docs/roadmap-to-1.0.md`.
- [x] La revisión V9.5 registra la corrección del aviso de dependencia, controles de privacidad/seguridad, límites de despliegue y alcance pendiente.
- [x] Producto, paquete, Docker, README, changelog y registro identifican de forma consistente V10.0.0 / 1.0.0.
- [x] La instalación editable limpia funciona; `pytest -q`, `ruff check .` y `black --check .` completos pasan para el candidato.
- [x] El lock runtime pasa pip-audit en CI del commit exacto; pasan localmente `pip check` y compatibilidad de dependencias. pip-audit local no pudo resolver `uvloop`, incompatible con Windows en el lock Linux.
- [x] Compose es válido y CI para el commit exacto pasa build/inicio Docker, smoke de API/dashboard/asistente y reinicio con persistencia.
- [x] Contratos de salud/API y flujos de dashboard/asistente tienen cobertura automatizada o smoke CI aprobada.
- [x] Los enlaces Markdown de README y guías resuelven; los ejemplos y comandos CLI corresponden al código etiquetado.
- [x] README, guía de usuario, API, seguridad y release mantienen alcance equivalente en inglés y español.
- [x] ML sintético sigue separado de datos descriptivos oficiales MinTIC; no se agregan afirmaciones de validez real.
- [x] Se explican claramente los límites de despliegue público y las brechas de evidencia restantes.
- [x] Se verifican de forma independiente tag anotado `v1.0.0`, GitHub Release, commit remoto de rama y registro de validación.

## Declaración de alcance

Este release empaqueta la aplicación documentada de portafolio como versión 1.0.0. El clasificador, regresor, motor de escenarios y evaluación ML usan observaciones sintéticas. Las suscripciones fijas MinTIC son datos municipales descriptivos opcionales, almacenados y analizados por separado; no son telemetría WiFi, cobertura, congestión, calidad, saturación ni verdad de terreno.

La imagen Docker está dirigida a Linux x86-64. El flujo Python local requiere Python 3.11 o posterior; el lock del contenedor corresponde a Python 3.12/Linux x86-64. No se ofrecen autenticación, autorización, terminación TLS, gestión de secretos, controles distribuidos contra abuso ni pruebas de penetración. No exponga la demostración directamente a internet ni la describa como lista para producción.

## Registro de evidencia

El commit exacto, comprobaciones locales, URL/resultado CI, destino del tag y URL del GitHub Release se registran en el [informe de validación V10.0.0](releases/v10.0.0.md) después de verificar la publicación.
