# Investigación avanzada · El coste de exigir muestras más recientes

[English](freshness-sensitivity.md) · [Comparación de dos reglas](freshness-comparison.es.md) · [Experimento original](README.es.md)

**Investigación exclusivamente sintética, acotada y sin conexión.** ¿Cuánto puede cambiar una alerta cuando dejan de llegar mediciones? No hay telemetría real, notificaciones, ajuste operativo ni afirmación de que un límite de antigüedad sea óptimo.

## El experimento

A intervalos de un minuto, la serie ficticia empieza en un 35 % (minuto 0) y baja a un 14 % (minuto 1). Omitimos entre cero y cuatro muestras posteriores, luego aportamos tres nuevas muestras del 14 % y una última del 15 %, justo en el límite. Cada una de las cinco series se evalúa con la regla original sin cambios y cuatro límites ilustrativos de antigüedad (0, 60, 120 y 180 segundos). La regla experimental existente de 60 segundos se conserva; las otras tres variantes solo existen en almacenamiento temporal de pruebas. Los dos minutos de duración de la alerta se mantienen constantes.

Un modelo de referencia sencillo e independiente calcula las expectativas para este diseño fijo; Promtool 3.13.1 fijado las evalúa por separado. No se aceptan reglas arbitrarias ni datos de equipos. Las cinco comprobaciones de análisis de reglas devolvieron SUCCESS y los datos de comparación generados devolvieron SUCCESS agregado en Linux amd64. Cinco grupos / 200 comprobaciones de alertas activas y 9 de antigüedad = **209 comprobaciones declaradas**. Este experimento adicional no sustituye a los archivos anteriores de 43 o 69 comprobaciones.

![Dos matrices sintéticas muestran recuentos de evaluaciones con alerta activa durante 0–4 muestras omitidas y minutos tras volver una muestra reciente, comparando la regla original con cuatro límites de antigüedad; no son tasas de rendimiento](../../../media/synthetic-capacity-sensitivity.es.svg)

## Interpretar las dos matrices

Son recuentos derivados de **expectativas declaradas superadas en agregado**, no resultados independientes exportados de cada evaluación ni tasas reales.

**1. Evaluaciones con alerta activa durante el intervalo omitido** (una evaluación cada minuto). Cero puede significar que no hay aviso aunque se desconozca la capacidad.

| Minutos omitidos | Original, sin límite de antigüedad | 0 s | 60 s | 120 s | 180 s |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 0 |
| 2 | 1 | 0 | 0 | 1 | 1 |
| 3 | 2 | 0 | 0 | 1 | 2 |
| 4 | 3 | 0 | 0 | 1 | 2 |

**2. Minutos desde la primera nueva muestra del 14 % hasta la primera activación en ese momento o después.** Cero incluye alertas ya activas o que completan su duración al llegar la muestra; no significa un retraso total de detección de cero.

| Minutos omitidos | Original, sin límite de antigüedad | 0 s | 60 s | 120 s | 180 s |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1 | 1 | 1 | 1 | 1 |
| 1 | 0 | 2 | 0 | 0 | 0 |
| 2 | 0 | 2 | 2 | 0 | 0 |
| 3 | 0 | 2 | 2 | 2 | 0 |
| 4 | 0 | 2 | 2 | 2 | 2 |

Ejemplos: con dos omisiones, la original está activa en una evaluación durante la interrupción y sigue activa cuando llega un nuevo valor bajo; la condición de 60 segundos no se activa durante la interrupción y tarda dos minutos adicionales en activarse tras volver la evidencia reciente. Con cuatro omisiones, los límites de 120 y 180 segundos permiten inicialmente un aviso, pero pierden continuidad más tarde y exigen una nueva duración. Que desaparezca una alerta sigue sin ser evidencia de capacidad normal.

El [registro de verificación](../../../docs/synthetic-soc-validation-2026-12-30.es.md) enlaza la evidencia de CI en las tres plataformas. La prueba de correspondencia visual comprueba las 50 celdas de cada representación de las matrices con el modelo de referencia, en ambos idiomas y sus descripciones accesibles; no es evidencia adicional del motor.

## Qué aprendimos y qué no

Restringir la antigüedad de las muestras implica una contrapartida entre alertas basadas en valores retenidos y continuidad de la condición de alerta. En este diseño fijo, la regla original conserva su observación baja durante los cuatro minutos omitidos porque la última muestra sigue dentro del intervalo de búsqueda retrospectiva por defecto de Prometheus. Las marcas explícitas `stale`, otras frecuencias de evaluación, retrasos reales de recopilación, comportamiento del almacenamiento, impacto de interrupciones y otros umbrales **no** están representados en esta matriz. El caso separado con marca de obsolescencia se cubre en la [comparación anterior](freshness-comparison.es.md), no se confunde con muestras omitidas.

No podemos inferir una frecuencia empírica, tasa de falsos positivos, estimación de sensibilidad, probabilidad de interrupción ni una política óptima a partir de estas 25 celdas elegidas deliberadamente. El resultado útil es una contrapartida explícita y reproducible que debatir antes de que una persona cambie una regla operativa.

## Reproducir (avanzado, opcional)

Desde la raíz del repositorio, comprueba Python 3.9 o posterior (preferiblemente una versión mantenida). Usa un ejecutable Promtool 3.13.1 de confianza, en PATH o mediante una ruta explícita. Si no está disponible, sustituye el parámetro `--promtool ...` por `--fetch-official` para descargar y verificar explícitamente el mismo archivo oficial fijado; sin instalación ni descarga automática. El comando de comparación combinado `tests/run_synthetic_freshness.py --fetch-official --sensitivity` reutiliza un único ejecutable verificado para ambos experimentos, cuyos resultados se mantienen separados.

```sh
python3 --version
python3 tests/run_freshness_sensitivity.py --promtool /ruta/a/promtool
```

```powershell
py -3 --version
py -3 tests/run_freshness_sensitivity.py --promtool "C:\ruta\a\promtool.exe"
```

El lanzador solo escribe reglas fijas y datos de prueba generados en un directorio temporal privado, verifica los hashes de las dos reglas de origen, ejecuta cinco comprobaciones de análisis de reglas y los datos generados y vuelve a comprobar que los archivos no han cambiado. Imprime un resumen JSON acotado con procedencia, recuentos declarados, matriz e indicadores explícitos de ausencia de actividad real. No montes estos archivos en una pila en funcionamiento.

Datos de prueba generados en la ejecución local verificada: SHA-256 `5015a236df63e606b2e8ba6fca41fcb9f28a5b002540c5ba10824462a12f60b1`. Reproduce la misma matriz antes de atribuir un cambio a una política.
