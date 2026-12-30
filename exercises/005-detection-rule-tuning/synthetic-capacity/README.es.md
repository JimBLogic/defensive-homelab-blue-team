# Alerta sintética de capacidad de almacenamiento · experimento offline

[English](README.md) · [Ejercicio 005 (EN)](../README.md) · [Ejercicio 001 (EN)](../../001-baseline-health-review/README.md)

**Datos de prueba sintéticos verificados, no un caso SOC operativo.** El ejercicio 001, el ejercicio 005, FS-001 y la PR #20 siguen pendientes. No se ha llenado ningún disco, recogido ninguna métrica real, enviado ninguna alerta ni modificado una pila de monitorización en funcionamiento.

## Qué ocurre

La regla aislada evalúa la métrica ficticia `homelab_synthetic_filesystem_available_percent{lab="synthetic"}` una vez por minuto. Una muestra válida inferior al 15% durante dos minutos activa un aviso; exactamente el 15% queda fuera de esa condición. Los valores negativos, superiores al 100% y las etiquetas ajenas al experimento no se tratan como alertas válidas de baja capacidad. El umbral es un ejemplo educativo, no una recomendación para cualquier sistema de archivos real.

```mermaid
flowchart TD
    A["Muestra sintética"] --> B{"¿Evidencia útil?"}
    B -- No --> U["Desconocido: investigar telemetría"]
    B -- Sí --> C{"¿Disponible < 15%?"}
    C -- No --> N["Sin alerta: margen normal medido"]
    C -- Sí --> P["PENDIENTE: mantener 2 min"]
    P -- "Persiste la condición" --> F["ACTIVA: aviso"]
    P -- "Regresa un valor normal medido" --> N
    F -- "Regresa un valor normal medido" --> R["Recuperación respaldada por muestra"]
    F -- "La muestra deja de estar disponible" --> U
```

| Minuto simulado | Capacidad disponible: ciclo normal | Capacidad disponible: alerta seguida de ausencia |
| --- | --- | --- |
| 0 | 35% · sin alerta activa | 35% · sin alerta activa |
| 1 | 14% · pendiente | 14% · pendiente |
| 2 | 14% · todavía no activa | 14% · todavía no activa |
| 3 | 14% · activa | 14% · activa |
| 4 | 15% · sin alerta activa, límite medido | Sin dato · sin alerta activa, **desconocido** |
| 5 | 35% · sin alerta activa | 35% · sin alerta activa, retorno normal medido |

La diferencia crucial está en el minuto 4. Que la alerta desaparezca no demuestra por sí solo la recuperación. El caso sin datos pasa a estar ausente (`absent(...) = 1`); una muestra útil posterior del 35% respalda el retorno medido a la normalidad únicamente en este experimento sintético.

## Reproducir

Usa la [versión oficial Prometheus 3.13.1](https://github.com/prometheus/prometheus/releases/tag/v3.13.1) correspondiente a tu plataforma, verifica el hash del archivo de distribución antes de extraerlo y añade `promtool` al PATH. Windows PowerShell, WSL2 y Linux pueden emplear los mismos comandos desde la raíz del repositorio; todavía no se ha verificado la ejecución en Windows ni Pi.

```sh
cd tests/fixtures/synthetic-capacity
promtool --version
promtool check rules alert.rules.yml
promtool test rules alert.test.yml
```

Las pruebas no requieren un servidor Prometheus activo, Docker, objetivo de recopilación, acceso a servicios remotos ni carga sobre un disco real. La descarga de la herramienta es independiente de la evaluación sin conexión. No montes esos archivos en Compose real ni envíes una notificación.

## Evidencia — 30 de diciembre de 2026

| Comprobación | Resultado |
| --- | --- |
| Revisión exacta de datos de prueba | [f5b5db1](https://github.com/JimBLogic/defensive-homelab-blue-team/tree/f5b5db1e9ee340daa11516d4559f482f2212eeb2/tests/fixtures/synthetic-capacity) |
| Herramienta verificada | Promtool 3.13.1, Linux amd64; SHA-256 del archivo oficial `962b812371aff838d152b6ff2d56fdb7a6396f5542f48ebf73421b9721f0d103` |
| Validación de regla | SUCCESS: 1 rules found |
| Pruebas unitarias | SUCCESS, 4 grupos: 11 comprobaciones de alertas activas y 9 de PromQL (20 comprobaciones declaradas en total) |
| SHA-256 de regla | `2d2e280b8965c284c6b94230d9602c09cdc76de4ab48eb635d9b03c06974e4f9` |
| SHA-256 de datos de prueba | `42d7f06689ec4b3cba9fb18eb8dfc309d634d48bd1170b421c0e9bbb3de42bca` |

La herramienta registra un SUCCESS agregado, no un resultado numerado individual para cada comprobación. Son pruebas unitarias de lo esperado frente a lo observado; no 20 alertas reales ni 20 equipos. Consulta la [regla](../../../tests/fixtures/synthetic-capacity/alert.rules.yml) y los [datos de prueba](../../../tests/fixtures/synthetic-capacity/alert.test.yml). Referencias: [pruebas unitarias de reglas Prometheus (EN)](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/) y [semántica de reglas de alerta (EN)](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/).

## Hoja de triaje (solo sintética)

| Pregunta | Decisión |
| --- | --- |
| ¿Qué activó el aviso? | Registrar métrica, etiqueta, umbral y duración de dos minutos. |
| ¿Persiste la alerta? | Comprobar estados pendientes y activos esperados frente a observados. |
| ¿Ha desaparecido por recuperación o ausencia de datos? | Exigir una muestra válida medida; si está ausente, investigar telemetría, no declarar recuperación. |
| ¿Qué ocurrió con los controles de límite e inválidos? | Sin activaciones indeseadas. La evidencia inválida no demuestra salud. |
| ¿Qué actuación tuvo lugar? | Solo evaluación de regla y documentación; ninguna acción correctiva sobre un equipo. |

Posible traspaso simulado: el aviso se activó como estaba previsto; el caso sin datos dejó de estar activo sin evidencia de recuperación; una muestra sintética normal posterior confirmó el retorno medido. En un caso real, identifica el sistema de archivos, la frescura de datos, la carga y el impacto operativo antes de escalar. No se han verificado equipos físicos, entrega de notificaciones, ajuste de Wazuh, técnicas ATT&CK ni incidentes reales. Reanuda los ejercicios operativos solo tras revisar la evidencia real requerida.
