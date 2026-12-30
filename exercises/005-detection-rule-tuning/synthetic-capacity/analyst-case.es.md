# Caso de analista · Que desaparezca una alerta no significa recuperación

[English](analyst-case.md) · [Experimento y reproducción](README.es.md) · [Ejercicio 005](../README.es.md) · [Ejercicio 001 (EN)](../../001-baseline-health-review/README.md) · [Practica cinco decisiones de analista](analyst-practice.es.md)

**CASO SINTÉTICO SIN CONEXIÓN — NO ES EVIDENCIA OPERATIVA.** Este caso ensaya decisiones de analista con porcentajes ficticios de almacenamiento. El ejercicio 001, el ejercicio operativo 005 y FS-001 siguen abiertos. No ha habido alertas reales, operaciones en discos, notificaciones entregadas, incidentes reales ni impacto medido en equipos.

## Decisión en 30 segundos

En el minuto simulado 3 se activó la alerta en ambos escenarios tras dos minutos por debajo del 15 %. En el minuto 4 ambas alertas dejaron de estar activas, pero la evidencia era distinta: el ciclo normal midió exactamente un 15 %, fuera de la condición de alerta; en el otro escenario la muestra quedó obsoleta. El primero acredita que el valor medido ha salido del umbral de alerta; en el segundo **se desconoce el estado; no se ha demostrado que sea normal**. En el minuto 5, una nueva muestra ficticia del 35 % acredita una vuelta medida a la normalidad en el segundo escenario. Ninguno demuestra una recuperación operativa sostenida.

![Cronologías sintéticas: misma alerta en el minuto 3; 15 % medido frente a muestra obsoleta en el minuto 4; valor válido de entrada en el minuto 5](../../../media/synthetic-capacity-timeline.es.svg)

## Evidencia y cronología

Alcance: evaluación aislada con Promtool de [la regla](../../../tests/fixtures/synthetic-capacity/alert.rules.yml), [los datos originales de prueba](../../../tests/fixtures/synthetic-capacity/alert.test.yml) y [los contraejemplos adicionales](../../../tests/fixtures/synthetic-capacity/triage-counterexamples.test.yml), no de un exportador en funcionamiento. La ventana corresponde al **tiempo relativo de las pruebas, no a horas UTC ni reales**. La regla evalúa una vez por minuto, aplica `lab="synthetic"` y exige un valor consultado no negativo inferior al 15 % durante dos minutos. No acredita la frescura de la muestra. La severidad `warning` procede de la regla, no de la evaluación de un incidente real. El umbral es didáctico.

| Minuto relativo | ID de evidencia | Ciclo normal (vuelta medida) | Activación y pérdida de muestra | Decisión simulada |
| --- | --- | --- | --- | --- |
| 0 | Datos de prueba | 35 %, sin alerta activa | 35 %, dato de entrada | Registrar solo el valor de referencia |
| 1–2 | Comprobación pendiente del ciclo normal en 1m | 14 %; estado pendiente confirmado en 1m; sin alerta activa en 1m ni en 2m | 14 %, dato de entrada | Vigilar duración; impacto desconocido |
| 3 | `lifecycle-m3` / `firing-then-missing-m3` | 14 %, alerta activa | 14 %, alerta activa | Registrar alerta; verificar alcance y frescura |
| 4 | `lifecycle-m4` / `firing-then-missing-m4` | 15 %; límite medido y sin alerta activa | Muestra obsoleta; `absent(...) = 1`, sin alerta activa | Salida del umbral medida frente a mantener abierto por falta de telemetría |
| 5 | `lifecycle-m5` / `firing-then-missing-m5` | 35 % como entrada; sin alerta activa | Se consultó el 35 %; sin alerta activa y sin muestras en la consulta de ausencia | Registrar vuelta medida; verificar continuidad antes del cierre operativo |

Los identificadores anteriores relacionan la narrativa con la [reproducción declarativa](../../../tests/replay_synthetic_case.py), no con incidentes reales. Los datos de entrada y las comprobaciones exactas son distintos: un valor de una serie no equivale a una consulta registrada si el caso de prueba no lo comprueba. La [verificación original del 30 de diciembre de 2026](README.es.md#evidencia--30-de-diciembre-de-2026) acredita Promtool 3.13.1 en Linux amd64, cuatro grupos con 11 comprobaciones de activación y 9 de PromQL. Los datos adicionales añaden 4 grupos y 23 comprobaciones declaradas; en conjunto, 8 grupos y 43 comprobaciones declaradas verificadas en agregado. El programa de reproducción interpreta evidencias declaradas seleccionadas de los datos **originales**; no ejecuta PromQL, sustituye a Promtool, mide un equipo de forma independiente ni acredita su funcionamiento real. El resultado SUCCESS agregado no equivale a 43 alertas entregadas. La ejecución nativa de estos datos de prueba en el equipo Windows/WSL2 y Raspberry Pi del usuario sigue sin verificarse.

## Contraejemplos a decidir solo con el estado de alerta

![Casos ficticios adicionales: valor bajo retenido de 120 segundos, evidencia ausente o inválida, y 35 % medido reciente](../../../media/synthetic-capacity-quality.es.svg)

| Caso de prueba adicional | Observación verificada | Decisión |
| --- | --- | --- |
| Muestras omitidas | En el minuto 3 se conserva el 14 % por la ventana de búsqueda retrospectiva; antigüedad de 120 segundos, alerta activa. En el minuto 4, la marca `stale` explícita hace que la serie esté ausente; en el minuto 5, nuevo 35 %, antigüedad 0. | Una alerta activa no garantiza frescura. Una muestra omitida (`_`) no es lo mismo que una marca `stale` explícita. Mantener la incertidumbre hasta que vuelva una medición reciente y válida. |
| Valor alto inválido | 110 % en el minuto 4; sin alerta activa. 35 % medido en el minuto 5, antigüedad 0. | Que no haya alerta no convierte una muestra inválida en evidencia de normalidad. |
| Valor bajo inválido | −5 % en el minuto 4; sin alerta activa. 35 % medido en el minuto 5, antigüedad 0. | Rechazar evidencia inválida y exigir una vuelta medida. |
| Réplica separada del ciclo normal | Estado pendiente comprobado explícitamente en el minuto 2; 15 % de entrada en el minuto 4, antigüedad 0 consultada directamente; 35 % consultado directamente en el minuto 5. | Confirmar la semántica sin inventar comprobaciones en el caso original. |

Son grupos de prueba separados, no sucesos consecutivos de un dispositivo. Consulta [fundamentos de consulta de Prometheus (EN)](https://prometheus.io/docs/prometheus/3.13/querying/basics/) y [pruebas unitarias de reglas (EN)](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/).

## Triaje y decisión

- Hipótesis inicial: la alerta ficticia representa un valor bajo persistente. Explicación alternativa tras desaparecer: falta de telemetría o telemetría obsoleta, en vez de una salida del umbral medida. El valor medido y la consulta de ausencia distinguen los dos casos en el minuto 4.
- Clasificación: positivo benigno sintético en ambas activaciones esperadas del minuto 3. En el minuto 4 el ciclo normal presenta una salida del umbral medida; la capacidad en el escenario obsoleto queda **sin conclusión** hasta que vuelve una muestra utilizable. No clasificar la ausencia de telemetría como falso positivo, capacidad normal ni prueba de compromiso.
- Impacto: ninguno medido en un equipo real. Se desconocen capacidad, carga, disponibilidad de servicios, causa e impacto real en los usuarios. No hubo contención ni remediación. MITRE ATT&CK: sin correspondencia; no hay comportamiento de adversarios.
- Escalado (simulado): mantener sin resolver el segundo escenario en el minuto 4. Pedir al responsable de la plataforma que confirme el sistema de archivos afectado, la actualidad de las mediciones, el estado del exportador y el impacto sobre el servicio mediante evidencia autorizada de solo lectura. Escalar si un impacto verificado o una pérdida significativa e inexplicada de telemetría lo justifican; de otro modo, continuar una observación acotada según el procedimiento local. En un caso real, registrar tanto los cambios como los tiempos reales de recopilación.
- Condición para el cierre operativo: identificar el sistema de archivos y el alcance de la métrica; obtener una medición reciente y válida y una observación posterior coherente; establecer la continuidad de las capturas, el impacto sobre servicios y una decisión documentada; verificar cualquier acción correctiva real y anotar sus límites. Para el ejercicio 001 también hay que cumplir sus requisitos de dos observaciones y comprobación manual. Los datos ficticios solo prueban la semántica de la regla y no pueden cerrar FS-001.

## Traspaso simulado a segundo nivel (no enviado)

Alerta sintética esperada en el minuto 3 para ambos casos. En el minuto 4 el ciclo normal alcanzó el umbral del 15 % (`lifecycle-m4`); la otra serie quedó obsoleta (`firing-then-missing-m4`, ausencia confirmada). En el minuto 5 esta última registró un 35 % (`firing-then-missing-m5`). La confianza es alta respecto a la semántica de las pruebas, no a un equipo o incidente real. No se adoptó ninguna medida operativa. Si fuera un caso real, ¿puede segundo nivel establecer si la ruta de medición y la identidad del sistema de archivos siguieron siendo válidas durante la interrupción, y si hubo impacto en los servicios? Mantener los estados desconocidos explícitos hasta corroborarlos.

## Lección y siguiente paso

Una gráfica sana o una regla sin alertas no basta si no hay evidencia utilizable. Distinguir estado de alerta, disponibilidad, frescura y validez de la medición y salida del umbral medida; no sustituir silenciosamente los valores ausentes por cero ni por valores normales. En este caso no se comparó ningún ajuste de regla antes y después. Cualquier ajuste posterior debe conservar controles positivos previstos y documentar cómo revertirlo. Reproducir [la prueba sin conexión](README.es.md#reproducir) sin desplegarla; después, utilizar los [criterios de cierre del ejercicio operativo](../../001-baseline-health-review/README.md#completion-criteria) únicamente en un laboratorio autorizado.
