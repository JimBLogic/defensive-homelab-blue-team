# FS-001 · Un paquete de evidencia SOC defendible

[English](fs001-evidence-pack.md) · [Guía del operador](operator-guide.es.md) · [Hallazgo original](../../docs/validation-wsl2-2026-11-04.es.md) · [Caso de analista sintético](../005-detection-rule-tuning/synthetic-capacity/analyst-case.es.md#decisión-en-30-segundos)

**PRÁCTICA SIN CONEXIÓN · RESULTADO OPERATIVO SIN VERIFICAR.** El paquete permite ensayar cómo un analista documenta evidencia y toma una decisión. Que el validador termine correctamente no equivale a una investigación operativa satisfactoria. FS-001 sigue abierto; el almacenamiento físico de Windows y Raspberry Pi están SIN PROBAR.

## Lectura simple · 60 segundos

FS-001 se refería originalmente a **telemetría del sistema de archivos no disponible**, no a un disco lleno ni a un incidente de seguridad confirmado. El piloto WSL2 de noviembre registró un fallo y posteriormente una recuperación funcional en una observación concreta ([PR #18](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/18)). Esto no acredita una recuperación sostenida. El ejercicio independiente de alerta de capacidad sin conexión permite ensayar cómo actuar cuando desaparece una alerta, pero también desaparece la medición que la sustenta.

![Cuatro pasos ficticios: establecer la línea base, registrar la alerta, verificar una medición reciente y revisar el paquete de evidencia; validación física pendiente](../../media/fs001-evidence-flow.es.svg)

### La secuencia ficticia de cinco minutos

| Segundos | Disponible | Evaluación / decisión |
| ---: | ---: | --- |
| 0 | 35% | Establecer línea base; inactiva. |
| 60 / 120 | 14% / 14% | Pendiente. |
| 180 | 14% | **Activa** tras 120 segundos bajo el umbral. |
| 210 | — | **Confirmación simulada de recepción de la alerta por el analista**; no es una nueva muestra ni una notificación entregada. |
| 240 | 15% | Una medición reciente despeja la condición; transición **resuelta**. |
| 300 | 35% | Confirmación reciente adicional con un tiempo de origen posterior, sigue inactiva. |

La medición del 15% coincide exactamente con el umbral, por lo que termina la condición de alerta. Si en su lugar faltase la muestra o estuviese caducada, el estado seguiría siendo desconocido: que desaparezca una alerta no demostraría la recuperación. Son valores y tiempos relativos del caso de prueba, no mediciones de un equipo.

| Pregunta | Actuación correcta |
| --- | --- |
| ¿Qué pasó? | Registrar una observación fechada, la fuente, el alcance y la alerta; separar hechos de hipótesis. |
| ¿Se recuperó? | Exigir una medición válida y reciente, y corroboración. La telemetría ausente o antigua indica un estado desconocido, no cero ni normalidad. |
| ¿Puedo enseñarlo en una entrevista? | Demostrar un flujo de trabajo de analista claramente etiquetado como sintético y explicar la comprobación operativa pendiente. No afirmar un incidente real. |
| ¿Puedo cerrar FS-001? | No con este paquete. Utilizar una recopilación real autorizada y una conclusión revisada por una persona según los criterios del ejercicio original. |

## Ejecutar la comprobación de evidencia sin conexión

Abre una terminal en la raíz del repositorio (la carpeta que contiene `tests`). Esta comprobación utiliza la biblioteca estándar de Python; no necesita Docker, Promtool, credenciales, privilegios de administrador ni conexión a la red. Primero confirma que esté instalado Python 3.10 o posterior (se recomienda 3.12 o posterior). Si el comando de versión falla, utiliza las [descargas oficiales de Python](https://www.python.org/downloads/) o el gestor de paquetes de tu distribución Linux y vuelve a abrir la terminal. El [código del validador](../../tests/validate_fs001_evidence.py) lee los archivos ficticios incluidos sin modificarlos.

**Windows 11 · PowerShell o CMD**

```powershell
py -3 --version
py -3 tests/validate_fs001_evidence.py tests/fixtures/fs001-evidence
```

**Linux · también Ubuntu WSL2 y Raspberry Pi con Linux de 64 bits**

```sh
python3 --version
python3 tests/validate_fs001_evidence.py tests/fixtures/fs001-evidence
```

Si Python está instalado en Windows pero no está disponible el lanzador `py`, comprueba `python --version` y utiliza `python` en su lugar. No copies evidencia real al ejemplo incluido: este validador solo admite evidencia sintética.

Ejemplo de tres campos del resultado JSON esperado (el resultado real incluye más campos):

```json
{
  "status": "PASS_SYNTHETIC_EVIDENCE_ONLY",
  "live_verified": false,
  "fs001_closed": false
}
```

| Código de salida / estado | Interpretación |
| --- | --- |
| `0` · `PASS_SYNTHETIC_EVIDENCE_ONLY` | El paquete ficticio cumple las reglas acotadas de coherencia y recuperación. Validación operativa pendiente. |
| `2` · `INCOMPLETE_SYNTHETIC_EVIDENCE` | Faltan observaciones simuladas, están caducadas o la secuencia de recuperación sintética es incompleta; no se acredita un cierre. |
| `1` · `REJECTED_SYNTHETIC_EVIDENCE` | Entrada no válida o incoherente, discrepancia de huella o archivo inseguro; no afirmar que ha pasado. |

El 31 de diciembre de 2026 el ejemplo incluido devolvió el código de salida 0 en Linux amd64 con Python 3.12.16: coincidieron las huellas de tres archivos, seis evaluaciones, una activación y una transición resuelta, cero evaluaciones desconocidas. Los seis indicadores de afirmaciones operativas permanecieron en falso. Una segunda lectura con la huella esperada del manifiesto del ejemplo coincidió; las huellas de los cuatro archivos permanecieron intactas. Es un resultado sintético local, no una prueba física de Windows/WSL2/Pi. Ningún código permite cerrar automáticamente el ejercicio 001 o FS-001.

## Probar cuatro decisiones en una demostración breve

Después de la comprobación positiva, ejecuta la [demostración ficticia](../../tests/demo_fs001_evidence.py) para comparar resultados esperados y reales de la herramienta de línea de comandos. Solo crea copias sintéticas temporales y nunca modifica el repositorio.

```sh
python3 -B tests/demo_fs001_evidence.py
```

En Windows: `py -3 -B tests/demo_fs001_evidence.py`. La ejecución local de la demostración obtuvo los cuatro resultados esperados (código global 0):

| Caso ficticio | Código del validador | Decisión |
| --- | ---: | --- |
| Recuperación reciente y muestra posterior | 0 | Comprobación sintética correcta |
| Falta la medición de recuperación | 2 | Incompleto, sin demostrar normalidad |
| Muestra en caché con recuperación falsificada | 1 | Rechazar decisión incoherente |
| Bytes alterados, manifiesto original | 1 | Rechazar discrepancia de huella |

El ejemplo original permaneció intacto y todos los indicadores operativos siguieron en falso. Esta demostración no es toda la batería de regresión; consulta las matrices finitas en Avanzado.

## Practicar de forma segura

1. Lee el [caso de analista sintético](../005-detection-rule-tuning/synthetic-capacity/analyst-case.es.md): sus pruebas independientes de Promtool distinguen un 15% medido de una telemetría caducada en el minuto simulado 4, aunque dejen de dispararse ambas alertas. El retorno separado del 35% válido no acredita una recuperación sostenida del equipo.
2. Reproduce las [pruebas de regla sin conexión](../005-detection-rule-tuning/synthetic-capacity/README.es.md#reproducir) únicamente si quieres comprobar la semántica de la regla. Es independiente de la comprobación del paquete de evidencia. Nunca montes los datos ficticios en una plataforma de monitorización operativa ni llenes un disco.
3. Para un laboratorio real autorizado, sigue la [guía del operador](operator-guide.es.md) y los [criterios de finalización del ejercicio 001 (EN)](README.md#completion-criteria). Registra dos observaciones separadas al menos cinco minutos y examina el sistema de archivos afectado, la actualidad de la recopilación, el impacto del servicio y las acciones realmente realizadas. Mantén cada plataforma (WSL2, Linux nativo, Raspberry Pi) por separado; el paquete de evidencia no requiere elevar privilegios ni modificar hardware.

<details>
<summary>Avanzado · Contrato, integridad y validación de 22.186 casos</summary>

## Qué conservar y qué compartir

Un informe de una observación real, una prueba del repositorio, un caso de prueba sintético y un resumen público anonimizado son tipos de evidencia distintos. Nunca copies un ejemplo ficticio a un registro de resultados reales. Conserva los originales fuera del repositorio; sigue la [lista de anonimización (EN)](../SANITISATION.md). Publica solo un resumen minimizado y revisado expresamente, no registros originales, capturas, rutas del entorno, nombres de equipo, direcciones, identidades ni credenciales. Incluso los valores numéricos permitidos pueden revelar capacidad o actividad privada.

Una huella SHA-256 detecta una discrepancia entre los bytes y una huella esperada de confianza; no firma un informe, autentica una fuente, establece una cadena de custodia ni acredita que un evento haya ocurrido. Consulta el [estándar de funciones hash seguras de NIST](https://csrc.nist.gov/pubs/fips/180-4/upd1/final). Quien pueda modificar tanto el contenido como la huella no firmada queda fuera de ese límite de integridad. Un validador puede comprobar la coherencia y las categorías de evidencia; una revisión humana debe establecer autorización, procedencia de las observaciones, impacto real y conclusión adecuada. Para la semántica de alertas, consulta las [reglas de alertas de Prometheus](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/).

### Contrato de datos y cronología ficticia

Los cuatro archivos del [paquete incluido](../../tests/fixtures/fs001-evidence/) contienen una marca explícita `synthetic:true`, un caso y un objetivo. El esquema del manifiesto es `homelab-fs001-manifest-v1`. Registra la ruta, longitud en bytes y huella SHA-256 de los tres archivos JSON exactos, no rutas privadas ni registros originales. Todas las observaciones utilizan `clock:"relative-seconds"`, no fechas UTC reales. Utiliza un directorio local con solo esos cuatro archivos regulares (máximo 16 KiB por archivo); se rechazan entradas adicionales, enlaces, rutas inseguras y contenido incoherente. Las comprobaciones no garantizan protección frente a un agente hostil que modifique el sistema de archivos simultáneamente.

| Archivo | Evidencia para la revisión |
| --- | --- |
| `manifest.json` | Vincula los nombres de tres archivos, sus bytes exactos y huellas con `FS-001-SYNTHETIC` / `synthetic-filesystem`. |
| `metrics.json` | Observaciones ordenadas con `t_seconds`, `observation` (`fresh`, `missing`, `stale`), `available_percent` y `sample_age_seconds`. Los valores ausentes son nulos, no cero. |
| `alerts.json` | Evaluaciones ordenadas de `SyntheticDiskCapacityLowFreshSample`: `inactive`, `pending`, `firing`, `unknown` y transiciones `none`, `firing`, `resolved`. |
| `decision.json` | Política fija de simulación, tiempos de reconocimiento y recuperación, clasificación, conclusión y códigos de motivo controlados. |

La política ficticia acotada utiliza capacidad disponible inferior al 15% durante 120 segundos, evalúa cada 60 segundos y considera una muestra reciente solo si su antigüedad no supera 60 segundos. Este requisito forma parte de la simulación del validador, no es un umbral de producción recomendado ni afirma que la regla de Promtool independiente utilice la misma política. Las muestras se numeran en intervalos relativos de 60 segundos (máximo 64), con tiempos de origen (`t_seconds - sample_age_seconds`) no negativos ni decrecientes dentro de esta ventana ficticia.

El paquete incluido declara `CAPACITY_WARNING`, `SYNTHETIC_RESOLVED` y seis motivos: `BEFORE_HEALTHY`, `SUSTAINED_LOW`, `FIRING_OBSERVED`, `ACKNOWLEDGED`, `FRESH_RECOVERY`, `POST_RECOVERY_CONFIRMED`. El validador no debe inferir una transición resuelta de una muestra ausente o antigua. Cualquier observación desconocida mantiene el paquete incompleto, aunque vuelva después un valor reciente. La recuperación completa exige que todas las evaluaciones posteriores, incluida la última, sean recientes e iguales o superiores al 15%. Una evaluación posterior del mismo tiempo de origen conservado en caché no acredita una nueva medición; al menos una muestra posterior a la recuperación debe tener un tiempo de origen realmente posterior. Los ciclos de activación repetidos quedan fuera de este esquema acotado de una sola alerta. Una secuencia sintética incompleta mantiene `INCOMPLETE_EVIDENCE` con los motivos aplicables `MISSING_METRIC` y/o `STALE_METRIC`. `CAPACITY_WARNING` indica que se observó una activación sintética; una secuencia sin activación es `INCONCLUSIVE`. Una alerta no acredita un ataque real ni impacto de servicio; no se establece una correspondencia ATT&CK.

Opcional: añade `--expected-manifest-sha256` y la huella esperada de `manifest.json`, de 64 caracteres hexadecimales en minúsculas, obtenida de una fuente de confianza independiente. Sin ella, `manifest_digest_match` es nulo; una ejecución aceptada con la huella proporcionada coincidente devuelve verdadero. Una discrepancia real de la huella esperada devuelve falso, mientras que un fallo anterior o un rechazo semántico posterior no acreditan una coincidencia. Los paquetes rechazados devuelven `artifact_hashes_verified: null`, no crédito parcial. La huella SHA-256 del manifiesto del ejemplo revisado es `6826ff82bfdba6f4501b792b82dfb6b51e94eb11343480ef7610bdc666c1c997`. Es una referencia del ejemplo, no una firma. No calcules una nueva huella de contenido sospechoso y la presentes como confianza independiente. Incluso una huella coincidente del manifiesto no acredita que el evento declarado haya ocurrido.

### Qué se comprobó

La candidata se comprobó en Linux frente a dos matrices finitas y deterministas de entradas **ficticias**. Las decisiones esperadas se calcularon de forma separada al validador. Cada resultado corresponde a una comprobación de coherencia de datos y decisiones, no a una evaluación del motor Prometheus, una alerta entregada ni un incidente físico.

| Matriz | Casos | Resultado esperado y observado |
| --- | ---: | --- |
| Cronología declarada fija, seis celdas de métricas sustituidas por valores de `{0, 14, 15, 35, missing}` y recálculo de la huella del manifiesto | 15.625 | 64 aceptados · 15.561 rechazados · 0 discrepancias |
| Trayectorias ficticias coherentes de ocho celdas, con estado y decisión declarados calculados por separado | 6.561 | 7 aceptadas · 6.538 incompletas · 16 trayectorias de varios ciclos no admitidas y rechazadas · 0 discrepancias |
| **Total** | **22.186** | **0 discrepancias** en estos casos finitos |

Dos contraejemplos de una revisión independiente también ayudaron a ajustar el validador definitivo: una evaluación posterior con el mismo tiempo de origen en caché no acredita una nueva medición de corroboración; un tiempo de origen negativo queda fuera de la ventana ficticia declarada. Ambos controles son independientes de la telemetría física. La matriz no enumera todos los ataques, condiciones de carrera del sistema de archivos, edades de las muestras o plataformas posibles. Las comprobaciones alojadas iniciales de Linux amd64/ARM64 pasaron, pero Windows con Python 3.12.10 rechazó un archivo sin cambios como `ARTIFACT_CHANGED`. Los metadatos de la ruta y de un descriptor de archivo abierto en Windows pueden atribuir significados distintos a `st_ctime_ns`: fecha de creación frente a fecha de modificación de metadatos. Consulta la [documentación de Python 3.12](https://docs.python.org/es/3.12/library/os.html#os.stat_result), la [incidencia #157671 de CPython](https://github.com/python/cpython/issues/157671) y el código exacto de 3.12.10 para [rutas](https://github.com/python/cpython/blob/v3.12.10/Modules/posixmodule.c#L2015-L2017) y [descriptores](https://github.com/python/cpython/blob/v3.12.10/Python/fileutils.c#L1036-L1041). El código original explica una causa plausible del fallo inicial; la comprobación diagnóstica posterior con un archivo normal obtuvo valores ctime iguales y no reprodujo directamente la discrepancia. La corrección separa esas vistas de los metadatos, manteniendo las comprobaciones de revisión dentro de cada vista y los descriptores de archivo abiertos. La [ejecución CI alojada 52950957574](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52950957574) verificó el commit corregido `9f6ba686`: Windows amd64 (Python 3.12.10), Linux amd64 y Linux ARM64 pasaron cada uno 26/26 métodos de prueba unitarios, 4/4 resultados de la demostración y comprobaciones positivas y negativas de la huella de referencia del manifiesto. El ejecutor Linux amd64 también pasó ambas matrices sintéticas exhaustivas. La validación del repositorio y las pruebas CI de capacidad sintética existentes también pasaron. Estos resultados alojados no acreditan una validación física en Windows/WSL2 o Raspberry Pi, que sigue pendiente.

Para reproducir ambas matrices sin conexión, ejecuta el [comprobador independiente](../../tests/check_fs001_exhaustive.py) desde la raíz del repositorio:

```sh
python3 -B tests/check_fs001_exhaustive.py
```

En Windows: `py -3 -B tests/check_fs001_exhaustive.py`. Solo utiliza copias ficticias temporales y devuelve el resultado agregado `PASS_SYNTHETIC_EVIDENCE_MATRICES` cuando coinciden todos los resultados esperados (código 0). La ejecución final en Linux devolvió exactamente 22.186 casos y cero discrepancias; no se recopiló telemetría ni se enviaron notificaciones.

</details>
