# Registro de verificación · Caso SOC sintético, 30 de diciembre de 2026

[English](synthetic-soc-validation-2026-12-30.md) · [Competencias y evidencia](skills-and-evidence.es.md) · [Caso rápido de analista](../exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.es.md)

**Alcance:** ejecución local y alojada de datos de prueba deliberadamente ficticios de Prometheus. Las reglas no monitorizaron un equipo real ni enviaron alertas. No se completó ningún ejercicio operativo, ajuste, sistema de notificaciones ni validación física de Raspberry Pi; FS-001 sigue abierto.

## Cronología

Cada fila añade un experimento distinto. Las reglas compartidas y los controles repetidos no son eventos reales únicos.

| Hito | Fuente e implementación | Verificación observada |
| --- | --- | --- |
| 1 · Triaje: estado de alerta frente a evidencia utilizable | [PR #25](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/25) · [Caso y datos de prueba](../exercises/005-detection-rule-tuning/synthetic-capacity/README.es.md) | 8 grupos / 43 comprobaciones declaradas. SUCCESS agregado del motor local y alojado. Se rechazó una expectativa temporal incorrecta, y los datos originales volvieron a superar las pruebas. |
| 2 · Condición de antigüedad de las muestras | [PR #26](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/26) · [Comparación separada](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-comparison.es.md) | 5 grupos / 69 comprobaciones declaradas. Regla original y otra experimental separada; SUCCESS agregado en tres plataformas alojadas. Un límite temporal de 59 segundos hizo fallar los controles del límite previsto; las fuentes sin modificar volvieron a superar las pruebas. |
| 3 · Sensibilidad acotada y navegación por la evidencia | [PR #27](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/27) · [25 combinaciones fijas de políticas y escenarios](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-sensitivity.es.md) | 5 grupos / 209 comprobaciones declaradas (200 de alertas, 9 de antigüedad); SUCCESS agregado en tres plataformas alojadas. Sin inferir tasas empíricas ni un límite óptimo. |

## Fuente fijada y comprobación alojada

La fuente conjunta de los experimentos publicada en la [fusión ba9663c](https://github.com/JimBLogic/defensive-homelab-blue-team/commit/ba9663c87461d6f789445d30b407b3accea38fa4) se volvió a comprobar mediante la [CI de la rama principal](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52827388693) y la [validación del repositorio](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52827388659). La [CI de la PR #27](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52827164014) correspondiente registró por separado las tres etiquetas de plataforma nativas de Promtool 3.13.1, las comprobaciones del hash del archivo oficial, los resultados originales y de la comparación, y el mismo SHA-256 de los datos de sensibilidad generados:

`5015a236df63e606b2e8ba6fca41fcb9f28a5b002540c5ba10824462a12f60b1`

| Plataforma alojada | Original · 43 | Comparación · 69 | Matriz · 209 |
| --- | --- | --- | --- |
| Linux amd64 | SUCCESS | SUCCESS | SUCCESS |
| Linux arm64 | SUCCESS | SUCCESS | SUCCESS |
| Windows amd64 | SUCCESS | SUCCESS | SUCCESS |

Los hashes fijados de la regla y los datos de prueba originales permanecieron sin cambios. Los artefactos descargables del informe sanitizado sin firma cubren **únicamente el experimento original de 43 comprobaciones**. La comparación y la matriz generada se registran por separado en los registros de ejecución, no se añaden a dicho informe. Un resultado agregado del motor no es una observación individual exportada; los valores de la matriz se derivan de las expectativas del modelo independiente superadas en agregado.

Validación del repositorio en esa fuente: **96 pruebas Python**, además de generación real de la configuración de Compose y controles estáticos. No es una prueba de la pila en funcionamiento. ARM64 alojado no acredita compatibilidad física con Raspberry Pi; Windows alojado no acredita el despliegue en un equipo Windows 11/WSL2 concreto.

## Reproducción segura y evidencia futura

- Empieza por la [guía rápida sin conexión](../exercises/005-detection-rule-tuning/synthetic-capacity/README.es.md#reproducir).
- Utiliza la [comparación separada](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-comparison.es.md#reproducir-la-comparación) y la [matriz opcional](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-sensitivity.es.md#reproducir-avanzado-opcional) para estudiar la contrapartida, no como recomendación de una regla operativa.
- La comprobación de correspondencia entre modelo y documentación verifica ambas tablas numéricas, ambos SVG localizados y las descripciones accesibles; detecta desincronización de la documentación, no nuevos resultados de Promtool. Otra comprobación protege las marcas temporales, muestras de recursos y códigos de estado de los hallazgos del informe histórico WSL2 en inglés/español. La equivalencia de significado de una traducción sigue requiriendo revisión humana.
- El cierre operativo exige la [guía de operador autorizada](../exercises/001-baseline-health-review/operator-guide.es.md), observaciones reales y revisión humana privada. Consulta los [criterios de finalización (EN)](../exercises/001-baseline-health-review/README.md#completion-criteria).
