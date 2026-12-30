# Práctica de entrevista · Cinco decisiones de analista

[English](analyst-practice.md) · [Caso de analista](analyst-case.es.md) · [Experimento y comprobaciones](README.es.md)

**Autoevaluación exclusivamente sintética.** Practica cómo explicar qué demuestra la evidencia ficticia verificada y qué sigue sin conocerse en una entrevista para un puesto SOC júnior. No se afirma que haya habido un incidente real, operaciones en discos, recuperación operativa ni experiencia laboral SOC. Dedica entre 5 y 10 minutos; responde antes de abrir las soluciones. Utiliza la misma estructura en cada respuesta: **evidencia → decisión → límite**.

1. Ambas alertas ficticias se activan en el minuto 3. En el minuto 4 el ciclo normal mide exactamente un 15 %. La regla avisa por debajo del 15 % durante dos minutos. ¿Qué cambia? ¿Qué no demuestra?
2. Compara `stale` (obsolescencia explícita) con `_` (muestras omitidas). ¿Qué significa `absent(...) = 1`? ¿Por qué las muestras simplemente omitidas pueden comportarse de otra forma?
3. En dos casos de prueba separados, en el minuto 4 se registra un 110 % o un −5 % y ninguna alerta está activa. ¿Puedes afirmar que el almacenamiento está en buen estado? ¿Qué evidencia respaldaría un cambio de decisión?
4. En el minuto 3 el caso con muestras omitidas sigue activando la alerta: la consulta devuelve un 14 % y la muestra tiene 120 segundos de antigüedad. En el minuto 5 devuelve un 35 % con antigüedad 0. ¿Qué ha cambiado en la evidencia y qué sigue sin conocerse?
5. En otro escenario, la alerta deja de estar activa porque la señal queda obsoleta. Redacta dos frases para un traspaso simulado a segundo nivel: tu decisión en el minuto 4, la evidencia y una pregunta concreta que deba investigarse. Explica qué justificaría un eventual cierre operativo.

<details>
<summary>Soluciones y autoevaluación (abrir después de responder)</summary>

1. La muestra del ciclo normal es del 15 %, fuera de la condición estricta `<15`; la alerta no está activa. Se ha medido la salida del umbral, pero no se ha demostrado una recuperación sostenida, el estado de los servicios ni una remediación real.
2. La marca explícita `stale` hace que la serie esté ausente en el caso probado (`absent = 1`). Las muestras omitidas pueden dejar visible una muestra anterior durante la ventana de búsqueda retrospectiva de la consulta. Sin datos, el estado es desconocido; el estado de alerta por sí solo no acredita una capacidad normal.
3. Ambos valores quedan fuera del rango posible de un porcentaje. La ausencia de una alerta no acredita normalidad. Ambos casos adicionales comprueban directamente un 35 % en el minuto 5, antigüedad 0; esto respalda una vuelta medida, no un cierre operativo.
4. El valor antiguo del 14 % puede seguir activando la alerta; sus 120 segundos de antigüedad indican que no es una muestra nueva. El valor posterior del 35 % se consulta directamente, con antigüedad 0. Esto respalda una nueva medición dentro de la normalidad de la serie ficticia; la causa, el impacto y el almacenamiento real siguen sin verificarse.
5. Ejemplo: «En el minuto 4 la alerta se desactivó pero la serie quedó explícitamente obsoleta (`absent = 1`); la capacidad queda sin conclusión y el caso simulado permanece abierto. ¿Puede segundo nivel confirmar si el sistema de archivos afectado y la ruta de medición siguieron siendo válidos, y establecer el impacto sobre el servicio durante la interrupción?». Un cierre operativo exigiría mediciones recientes coherentes, continuidad de las capturas, impacto y decisión documentados, y verificación de cualquier acción correctiva autorizada. No se envió ningún traspaso real.

### Puntúate (15 puntos)

Por **cada** respuesta, suma 1 punto por cada apartado: (a) evidencia precisa o resultado de prueba citado, (b) decisión justificada, (c) límite o incógnita explícitos. Total /15; no implica certificación ni nota de aprobado. Si una respuesta equipara ausencia con normalidad o afirma que hubo recuperación real, revísala antes de usar este ejemplo en una entrevista. Vuelve al [caso de analista](analyst-case.es.md) y a la [evidencia de las pruebas](README.es.md#evidencia--30-de-diciembre-de-2026).

</details>
