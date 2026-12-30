# Competencias y evidencia

[English](skills-and-evidence.md) · [Vista general del laboratorio](../README.es.md) · [Registro de verificación](synthetic-soc-validation-2026-12-30.es.md)

Guía rápida para quienes evalúan el proyecto o quieren aprender: cinco competencias defensivas vinculadas a evidencia o a procedimientos reproducibles, no a una afirmación de experiencia laboral SOC.

| Competencia | Qué revisar |
| --- | --- |
| Interpretar la arquitectura de monitorización y los límites de confianza | [Arquitectura](architecture.es.md) y [excepciones de ejecución (EN)](../security/runtime-exceptions.md): distinguir recopilación, visualización, disponibilidad, aislamiento configurado y verificado. |
| Validar lógica de detección sin conexión | [Caso de capacidad](../exercises/005-detection-rule-tuning/synthetic-capacity/README.es.md): 8 grupos y 43 comprobaciones declaradas verificadas en agregado; [comparación separada de antigüedad](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-comparison.es.md): 5 grupos y 69 comprobaciones declaradas, verificadas en agregado. |
| Evaluar la calidad de la evidencia, no solo las alertas | [Caso de analista](../exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.es.md): salida medida del umbral frente a valores ausentes, antiguos retenidos o inválidos; mantener explícita la incertidumbre; [estudio opcional de 25 celdas](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-sensitivity.es.md) compara contrapartidas, no una política óptima. |
| Preparar pruebas reproducibles | [Lanzador multiplataforma](../tests/run_synthetic_capacity.py), [lectura del informe](../tests/verify_synthetic_report.py) y [CI multiplataforma alojada](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52825748152): hashes fijados del archivo y las pruebas, procedencia explícita, evaluación sin conexión ni pila activa. |
| Justificar una decisión y un traspaso | [Traspaso simulado a segundo nivel](../exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.es.md#traspaso-simulado-a-segundo-nivel-no-enviado) y [práctica de entrevista](../exercises/005-detection-rule-tuning/synthetic-capacity/analyst-practice.es.md): evidencia, decisión, incógnitas y una pregunta concreta de investigación. |

**Límite de la evidencia:** los casos ficticios y las comprobaciones del repositorio demuestran semántica de reglas y razonamiento analítico. El [piloto histórico WSL2](validation-wsl2-2026-11-04.es.md) está documentado por separado. Siguen pendientes el ejercicio operativo 001 completo, el ajuste real de detección del ejercicio 005, FS-001 y la validación física en Raspberry Pi. No se afirma que haya habido incidentes, notificaciones, remediación real ni experiencia laboral SOC. [Requisitos del ejercicio operativo (EN)](../exercises/001-baseline-health-review/README.md#completion-criteria).
