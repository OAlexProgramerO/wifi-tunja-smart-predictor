# Revisión de preparación del release V9.5.0

Esta revisión evalúa el repositorio como aplicación demostrativa de portafolio con datos sintéticos. Aprobar esta lista no certifica un servicio de producción ni valida científicamente las estimaciones de demanda.

## Lista de evidencias

| Área | Estado | Evidencia y límites |
| --- | --- | --- |
| Entrada y errores de API | Revisado | Esquemas estrictos, campos de dataset permitidos, cuerpos acotados (256 KiB API principal / 64 KiB asistente), CORS explícito, cabeceras de seguridad y errores sanitizados están implementados y cubiertos por pruebas. |
| Logs con cuidado de privacidad | Revisado | Los eventos HTTP registran ID de solicitud, servicio, método, plantilla de ruta, estado, duración y resultado. No guardan cuerpos, mensajes de chat, credenciales ni cabeceras sensibles. El contexto del asistente es acotado, local al proceso y no almacena transcripciones. |
| Cargas y exportaciones | Revisado | El dashboard acepta dos informes JSON/CSV para comparación local, limita cada uno a 2 MiB, usa archivos temporales que elimina al terminar y no persiste el contenido cargado. Las exportaciones de auditoría usan campos permitidos explícitos. Hay pruebas para entradas malformadas y privacidad. |
| Configuración y runtime Docker | Aprobados en CI | `docker compose config --quiet` pasó localmente. Esta estación no conecta al motor Linux de Docker Desktop, pero `container-smoke` de CI para el commit exacto V9.5.0 compiló e inició los servicios, probó salud/comportamiento HTTP y verificó persistencia tras reiniciar. |
| Coherencia de dependencias | Aprobada | Los rangos están en `pyproject.toml`; `requirements.lock` fija las dependencias del contenedor Linux x86-64/Python 3.12. Las versiones directas fijadas cumplen los rangos declarados y `pip check` pasó. Una regeneración sin restricciones elige versiones permitidas más recientes y no se considera por sí sola un lock inconsistente. |
| Revisión de seguridad de dependencias | Aprobada tras corrección | `pip-audit -r requirements.lock --disable-pip --no-deps` encontró inicialmente CVE-2026-126360 en `opentelemetry-api 1.45.1`. Se actualizó el lock a 1.45.2 con hashes generados; la nueva auditoría no encontró vulnerabilidades conocidas. El alcance es el lock runtime; no es una evaluación completa de seguridad del host/contenedor. |
| Flujo CI | Aprobado para candidato V9.5.0 | La ejecución [47221039007](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/actions/runs/47221039007) del commit `76c3310d182b857dbe33517cffa05aa3a285d736` terminó correctamente. Pasaron ambos jobs: lint/pruebas/auditoría y contenedor build/inicio/smoke/persistencia. |
| Pruebas y casos límite | Aprobados local y remotamente | En el paquete 0.9.5 pasaron `pytest -q`, `ruff check .` y `black --check .` localmente y en CI. La suite incluye pruebas de middleware de seguridad, readiness, errores API, parsing de informes, exportaciones privadas y flujos principales. |
| Instalación e inicio | Revisado | Se documentan entorno virtual PowerShell, servicios Python locales, inicio Compose, puertos, inicialización, verificación CLI y limpieza segura de volúmenes en ambos idiomas. La instalación Python nativa en Linux/macOS no se probó independientemente aquí. |
| Documentación inglés/español | Revisada | Ambos README enlazan guías de usuario equivalentes; los ejemplos API/operativos se comprobaron contra modelos y rutas. Los enlaces Markdown deben pasar la validación del release. |

## Compuertas del release 1.0.0

- [x] El código candidato pasó localmente `pytest -q`, `ruff check .` y `black --check .`; CI para el commit exacto sigue siendo una compuerta separada requerida.
- [ ] El commit exacto pasa GitHub Actions, incluida auditoría de dependencias y build/inicio/smoke/persistencia del contenedor; registrar URL de la ejecución final.
- [ ] Metadatos de versión, estado de README, historial y guías en ambos idiomas coinciden en versión producto/paquete/Docker.
- [ ] Rutas, ejemplos y comandos documentados coinciden con el código etiquetado; los enlaces Markdown locales son válidos.
- [ ] Siguen explícitos los límites sintético/oficial, controles de privacidad y ausencia de validación real de pronósticos.
- [ ] Las notas finales explican alcance y límites sin calificar el servicio como listo para producción.

## Bloqueos y límites de alcance

| Elemento | Efecto | Clasificación |
| --- | --- | --- |
| Se requiere CI completo aprobado para el commit exacto candidato. | V9.5.0 quedó verificado en la ejecución 47221039007; el commit final 1.0.0 debe pasar los mismos jobs independientemente. | Compuerta 0.9.5 cerrada; compuerta 1.0.0 aún requerida. |
| Este equipo no puede conectarse al motor Linux de Docker Desktop. | No se puede ejecutar Docker de manera independiente en esta estación. | Límite del entorno; usar el job `container-smoke` de CI. |
| No hay autenticación, autorización, terminación TLS, secretos administrados, rate limit distribuido, WAF ni pruebas de penetración. | No exponer la demostración directamente a internet ni describirla como lista para producción. | Bloquea un despliegue público productivo; no contradice el alcance local de portafolio documentado. |
| Observaciones, etiquetas, coordenadas y métricas ML son sintéticas. | No se establece precisión WiFi real ni comportamiento de la red municipal. Suscripciones fijas MinTIC siguen siendo descriptivas y separadas. | Límite científico; un cambio de versión no lo resuelve. |
| No se ejecutó Python nativo en Linux/macOS desde este equipo. | Compose es la ruta de despliegue que se podrá verificar mediante CI; la resolución local puede variar por plataforma. | Brecha de evidencia de compatibilidad; no afirmar validación por sistema operativo. |

El software puede denominarse release estable de portafolio 1.0.0 solo si las compuertas pasan para su commit exacto. “Estable” describe la interfaz y el proceso de release, no la preparación para producción ni la validez de pronósticos reales.

## Resultado de verificación V9.5.0

El candidato V9.5.0 en el commit `76c3310d182b857dbe33517cffa05aa3a285d736` pasó las comprobaciones locales y la ejecución GitHub Actions [47221039007](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/actions/runs/47221039007), incluidos build/inicio Docker, smoke HTTP y persistencia. Se publicó en el tag anotado `v0.9.5`: https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.5. Esto no cierra las compuertas independientes de 1.0.0.
