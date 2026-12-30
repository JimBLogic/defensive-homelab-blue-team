# 005 — Ajuste de reglas de detección

[English](README.md)

**Estado operativo: PLANIFICADO — no ejecutado.**

Experimento previo sin conexión: [caso de analista y traspaso simulado a segundo nivel](synthetic-capacity/analyst-case.es.md) · [English](synthetic-capacity/analyst-case.md) · [Reproducir la prueba](synthetic-capacity/README.es.md#reproducir). Verifica únicamente una regla ficticia de Prometheus y ensaya el razonamiento del analista; los requisitos de este ejercicio operativo no cambian. El resto de esta página se refiere exclusivamente al ajuste operativo planificado, no al caso sintético.

Requisitos previos: completar el ejercicio 001 y los criterios correspondientes de la [hoja de ruta de telemetría (EN)](../../docs/siem-telemetry-roadmap.md). Utilizar la [plantilla común de investigación (EN)](../_investigation-template.md) para el informe real.

## Detección

Desencadenante previsto: una regla con ruido o incompleta, documentada en un caso previo completado, y una cuestión de ajuste medible. No se ha generado ni revisado ningún evento o alerta para este caso operativo.

## Evidencia

Fuentes previstas: versión original de la regla o consulta, conjuntos de datos de control positivo y benigno aprobados y resultados reales de alertas/eventos de Wazuh antes y después. No se ha recogido evidencia operativa.

## Hipótesis inicial

Sin probar: un cambio acotado puede reducir alertas irrelevantes y conservar la cobertura del comportamiento previsto.

## Análisis

Procedimiento previsto: definir la condición esperada, medir antes y después sobre el mismo conjunto de datos y ventana acotados, conservar un control positivo independiente y explicar puntos ciegos. No suprimir una cuenta, ejecutable o dominio entero solo para obtener menos alertas. No se afirma ningún hallazgo operativo.

## Cronología

Sin registrar; no se ha efectuado investigación operativa. Utilizar horas UTC reales o tiempos relativos transformados de forma coherente tras ejecutar la prueba.

## MITRE ATT&CK

Todavía sin correspondencia. Heredar únicamente correspondencias justificadas por la investigación de origen y volver a validar la cobertura tras el ajuste. Los nombres de reglas o metadatos de productos no bastan como evidencia.

Cada correspondencia futura debe indicar comportamiento observado, identificador o fuente de evidencia, técnica o subtécnica y confianza con limitaciones.

## Consulta

Registrar versión/hash de la regla o filtro original y modificado, consultas realmente ejecutadas, fuente/ventana y recuentos. No se ha realizado ningún cambio de regla ni comparación de rendimiento.

## Clasificación

Sin evaluar — PLANIFICADO. Tras ejecutar la prueba, elegir positivo verdadero, positivo benigno, falso positivo o sin conclusión basándose en evidencia. Una prueba inocua autorizada puede ser un positivo benigno; un plan sin ejecutar no es un evento clasificado.

## Impacto

Sin evaluar. Las pruebas aprobadas deben tener impacto mínimo y acotado en el laboratorio; registrar el impacto observado tras su ejecución.

## Contención / actuación

Ninguna ejecutada. No se prevé bloqueo automático, suspensión de cuentas ni aislamiento. Conservar evidencia privada y solicitar la decisión del operador si una actividad imprevista justifica un cambio en el equipo.

## Decisión de escalado

No tomada. Cualquier ejecución inexplicada, exposición de secretos o actividad de mayor alcance requiere una decisión de escalado basada en evidencia.

## Traspaso a segundo nivel

Sin redactar para el caso operativo. Elaborar un traspaso simulado a partir de hallazgos reales: resumen, cronología, identificadores de evidencia, consultas/resultados, acciones, impacto, confianza, lagunas y una pregunta concreta para segundo nivel. No se afirma contacto ni escalado real.

## Lecciones aprendidas

Ninguna obtenida de ejecución real. Registrar lecciones efectivas tras completar el caso.

## Ajuste de detección

Ninguno realizado. Registrar cambios medidos únicamente cuando se hayan probado; preservar la cobertura del control positivo y la reversión.

## Saneamiento

No se ha publicado evidencia real. Seguir la [lista de comprobación (EN)](../SANITISATION.md); mantener privados los eventos sin filtrar, nombres, direcciones, comandos con valores sensibles, historiales DNS y capturas.

## Criterios de finalización

- [ ] Un caso previo completado aporta comportamiento real ruidoso o no detectado.
- [ ] Versionar regla original y propuesta con justificación y procedimiento de reversión.
- [ ] Ejecutar comprobaciones equivalentes antes/después con controles positivos y benignos.
- [ ] Registrar recuentos y cobertura conservada, clasificar resultados y documentar límites.
- [ ] Completar todas las secciones de la plantilla común con evidencia o un NO APLICA justificado.
- [ ] Incluir nota de incidente, decisión de escalado y traspaso simulado a segundo nivel.
- [ ] Superar revisión humana del saneamiento y validación del repositorio.
- [ ] Solo entonces marcar COMPLETADO y enlazarlo en Evidencia operativa.
