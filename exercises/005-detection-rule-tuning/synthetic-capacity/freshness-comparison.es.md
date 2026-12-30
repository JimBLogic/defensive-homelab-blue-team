# Avanzado · ¿Mejora una alerta al exigir muestras recientes?

[English](freshness-comparison.md) · [Experimento original](README.es.md) · [Caso de analista](analyst-case.es.md)

**Comparación sin conexión verificada de dos reglas ficticias únicamente.** Sin despliegue, sistemas de archivos reales, notificaciones ni cambios medidos en la calidad de detección operativa.

## La pregunta en 30 segundos

La regla sintética original puede seguir evaluando un valor retenido aunque no llegue una nueva medición. ¿Qué ocurre si, además, exigimos que los valores bajos sean recientes? Conservamos la original y probamos una alternativa **experimental** con las mismas series ficticias. Su antigüedad máxima admisible es de 60 segundos, inclusive; mantiene los dos minutos de duración y el umbral por debajo del 15 %. Son parámetros ilustrativos, no una política recomendada para sistemas de archivos.

![Tres casos sintéticos distintos comparan la alerta original con una condición de antigüedad de 60 segundos; la ausencia de alerta no acredita normalidad](../../../media/synthetic-capacity-freshness.es.svg)

## Qué comprobó el motor real sin conexión

Promtool 3.13.1 en Linux amd64 evaluó [la regla original](../../../tests/fixtures/synthetic-capacity/alert.rules.yml) junto a la [regla experimental separada](../../../tests/fixtures/synthetic-capacity-freshness/freshness.rules.yml). Un [archivo de comparación](../../../tests/fixtures/synthetic-capacity-freshness/freshness.test.yml) proporciona a ambas reglas las mismas entradas ficticias. Contiene cinco grupos distintos; sus minutos relativos no forman un incidente continuo.

| Caso y minuto simulado | Referencia | Experimental ≤60 s | Decisión de analista |
| --- | --- | --- | --- |
| A · 14 % reciente, minuto 3 | Activa | Activa | Alerta esperada; evidencia reciente de capacidad baja, no impacto real. |
| A · exactamente 15 %, minuto 4 (antigüedad 0) | No activa | No activa | Salida del umbral medida, no recuperación sostenida. |
| B · 14 % retenido, minuto 2 (antigüedad 60 s) | No activa | Pendiente | Admisible para el requisito de duración; sin nueva observación en ese minuto. |
| B · 14 % retenido, minuto 3 (antigüedad 120 s) | Activa | No activa | Capacidad actual desconocida. La alternativa pierde esta alerta. |
| B · vuelve un 14 % reciente en el minuto 4 | Activa | Pendiente en 4 y 5; activa en 6 | Llega evidencia reciente, pero se reinicia la duración experimental. |
| C · 14 % retenido, antigüedad exactamente 60 s en el minuto 3 | Activa | Activa | El margen de antigüedad incluye los 60 segundos. |
| D · 15 %, −5 %, 110 % o etiqueta ajena | No activa | No activa | Límite, valor inválido o fuera de alcance; inválido no significa normal. |
| E · marca `stale` explícita en 4; muestra omitida en 5 (ausente en ambos) | No activa | No activa | Telemetría ausente; no concluir que hay capacidad adecuada. |
| E · vuelve un valor bajo reciente en 6 y persiste | Activa en 8 | Activa en 8 | Ambas alertas exigen una nueva duración tras obsolescencia explícita. |

Los cinco grupos contienen **42 comprobaciones de alertas activas y 27 de consultas (69 declaradas)**. El analizador de ambas reglas devolvió SUCCESS (una regla por archivo); el archivo de comparación devolvió SUCCESS agregado. Los archivos ya publicados se conservan: estas comprobaciones se añaden a las 43 declaradas anteriores, no las sustituyen.

**Control negativo independiente:** únicamente en una copia temporal se modificó el límite experimental de 60 a 59 segundos. Promtool devolvió código 1: el estado pendiente esperado en el minuto 2 del caso B y la alerta activa esperada en el minuto 3 del caso C no coincidieron. Después, la comparación y los dos archivos originales sin modificar devolvieron SUCCESS; los cinco hashes originales permanecieron iguales. Esto comprueba que los datos de prueba detectan el cambio de límite ilustrado.

## La contrapartida

La regla experimental no se activa con el valor bajo de 120 segundos de antigüedad probado. Esto **no** demuestra que la alerta que se pierde sea un falso positivo en un equipo real. Una recopilación con retrasos o irregularidades podría interrumpir la condición de dos minutos y retrasar o impedir una alerta legítima. El caso separado con obsolescencia explícita demuestra que ambas reglas ya pierden continuidad en esa situación.

Para monitorizar de verdad, determina la frecuencia esperada de recopilación y evaluación y la fiabilidad de la medición, conserva evidencia independiente de la salud de la recopilación, distingue claramente el estado desconocido y evalúa la cobertura de positivos previstos con datos reales autorizados. Este experimento no ofrece una tasa de falsos positivos operativos, una estimación de sensibilidad ni una configuración de producción preferida. El proyecto conserva su regla original; la alternativa sigue siendo solo un archivo de formación.

La expresión de antigüedad compara el tiempo de evaluación con la marca temporal de la muestra; consulta la [referencia oficial de funciones](https://prometheus.io/docs/prometheus/3.13/querying/functions/) y la [semántica de reglas de alerta](https://prometheus.io/docs/prometheus/3.13/configuration/alerting_rules/).

**Investigación adicional opcional:** [matriz de 25 celdas sobre la antigüedad de las muestras](freshness-sensitivity.es.md) explora cuatro límites ilustrativos y entre cero y cuatro omisiones. Cuantifica la contrapartida en un diseño ficticio fijo; no recomienda un límite operativo.

## Reproducir la comparación

Desde la raíz del repositorio, utiliza Python 3.9 o posterior (preferiblemente una versión mantenida; [descargas de Python](https://www.python.org/downloads/)). El lanzador separado usa los mismos hashes oficiales fijados de Promtool que el caso original. No instala ni inicia servicios. Una modificación de los archivos o una versión incorrecta detienen la prueba.

**Windows PowerShell**

```powershell
py -3 --version
py -3 tests/run_synthetic_freshness.py --fetch-official
```

**Linux / WSL2 / Raspberry Pi con Linux de 64 bits**

```sh
python3 --version
python3 tests/run_synthetic_freshness.py --fetch-official
```

El parámetro opcional descarga y verifica el archivo oficial en almacenamiento temporal. El modo por defecto funciona sin conexión: utiliza Promtool 3.13.1 de confianza en PATH o facilita su ruta mediante `--promtool`. Consulta la [guía rápida original](README.es.md#reproducir) para conocer las plataformas y los requisitos previos. No montes los archivos de prueba en una pila en funcionamiento.

<details>
<summary>Hashes exactos de la evidencia (avanzado)</summary>

| Archivo | SHA-256 |
| --- | --- |
| Regla original (sin cambios) | `2d2e280b8965c284c6b94230d9602c09cdc76de4ab48eb635d9b03c06974e4f9` |
| Regla experimental | `60a520b877d42eb5309dff515d63386e168c5892e150541d0267cb7781691268` |
| Archivo de comparación | `d5d45a9216c8b376822d461be3b5634a76647b91d1ac5e40809d310bca5a7038` |

El lanzador comprueba estas entradas antes y después de evaluarlas. El SUCCESS agregado es un resultado observado; los totales son comprobaciones declaradas. No se dispone de telemetría real individual ni evidencia de dispositivos físicos.

</details>
