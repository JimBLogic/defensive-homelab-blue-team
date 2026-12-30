# Defensive Homelab - Validación operativa WSL2 LITE

[English](validation-wsl2-2026-11-04.md)

**Fecha de observación:** 2026-11-04 (UTC)<br>
**Resultado:** DEGRADED (degradado) - en funcionamiento con carencias de telemetría conocidas y revisión manual incompleta<br>
**Entorno:** Ubuntu WSL2 / Docker Desktop; perfil LITE<br>
**Revisión del código fuente examinada:** `b3658b8`<br>
**Publicación:** piloto histórico con datos sensibles eliminados, publicado mediante la [PR #13 fusionada](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/13); el ejercicio 001 continúa incompleto

## Alcance y configuración

Se trata de un **piloto local en WSL2**, no de un despliegue en Raspberry Pi ni de un ejercicio 001 completado. Se iniciaron cuatro servicios principales: Uptime Kuma, Prometheus, Node Exporter y Grafana. Fue necesario utilizar un archivo de configuración complementario de Compose temporal, específico de WSL2 y no incorporado al control de versiones, para la propagación del montaje raíz de Node Exporter; no se modificó la configuración de Raspberry Pi registrada en el repositorio. La representación de los sistemas de archivos y montajes de Docker Desktop no equivale al almacenamiento físico de una Raspberry Pi.

## Recopilación de evidencia y trazabilidad

Se conservaron dos informes del recopilador de solo lectura **de forma privada, fuera del repositorio**. Esta página contiene únicamente hallazgos seleccionados y revisados manualmente; no se publican las salidas sin filtrar de Docker, las credenciales, las rutas del equipo ni los registros.

| ID de evidencia | Hora de recopilación (UTC) | Resultado automatizado |
| --- | --- | --- |
| WSL2-OBS-01 | 2026-11-04 13:10:41 | 56 PASS / 1 FAIL / 4 NOT_VERIFIED / 18 REVIEW_REQUIRED |
| WSL2-OBS-02 | 2026-11-04 13:35:58 | 56 PASS / 1 FAIL / 4 NOT_VERIFIED / 18 REVIEW_REQUIRED |

**Intervalo entre observaciones:** 25 minutos y 17 segundos. Ningún estado automatizado se convirtió manualmente en PASS.

Métodos: `verify-stack.sh lite`, `baseline-health-review.py`, inspección privada del estado de Docker y de un conjunto acotado de registros, comprobaciones de la fuente de datos de Grafana y consultas PromQL, comprobación de los objetivos de Prometheus, inspección de monitores de Uptime Kuma y revisión de los servicios locales a la escucha. Las comprobaciones humanas aportan evidencia complementaria; no modifican los resultados del recopilador.

## Observaciones locales verificadas

- Los cuatro contenedores principales estaban en funcionamiento. Las tres comprobaciones de salud configuradas mostraban un estado correcto; Node Exporter no tiene comprobación de salud de Docker y se evaluó mediante una recopilación de métricas correcta desde Prometheus.
- Prometheus indicó que sus dos objetivos esperados estaban **UP**, incluido Node Exporter; las métricas de CPU y memoria estaban disponibles. El recopilador de métricas del **sistema de archivos** de Node Exporter fallaba por separado.
- La conexión con la fuente de datos de Grafana fue correcta y las consultas PromQL de CPU y memoria devolvieron datos.
- Un monitor de Uptime Kuma configurado para Prometheus indicó **UP**, con un intervalo de comprobación de 60 segundos.
- Entre ambas observaciones: **cero reinicios de contenedores observados** y **cero terminaciones por falta de memoria (OOM)**.
- El uso de memoria se mantuvo por debajo del límite configurado para cada contenedor en ambas muestras; esto **no** constituye evidencia de estabilidad a largo plazo ni una prueba de carga.
- Los servicios locales de Windows a la escucha para los tres paneles estaban vinculados a `127.0.0.1`; **no** se efectuó una inspección externa de la red local ni del cortafuegos.
- Ningún servicio principal se ejecutaba con el modo `Privileged` de Docker; se revisaron `no-new-privileges`, determinados montajes de solo lectura y la rotación de registros JSON. El acceso de Node Exporter al espacio de nombres PID del equipo y a su sistema de archivos raíz continúa siendo una excepción documentada.

### Muestras de recursos de los contenedores

Los porcentajes de CPU y memoria siguientes son observaciones puntuales, no previsiones de capacidad. La memoria se expresa como porcentaje del límite configurado para el contenedor.

| Servicio | CPU: primera / segunda | Límite de memoria: primera / segunda |
| --- | --- | --- |
| Uptime Kuma | 0.00% / 0.26% | 26.40% / 31.66% |
| Prometheus | 0.13% / 0.15% | 6.41% / 6.22% |
| Node Exporter | 0.00% / 0.00% | 5.67% / 6.55% |
| Grafana | 0.56% / 0.46% | 32.34% / 30.49% |

## Hallazgos y controles sin resolver

| ID | Estado | Evidencia, impacto y decisión |
| --- | --- | --- |
| FS-001 | **FAIL - confirmado** | El recopilador `filesystem` de Node Exporter informa de un fallo al interpretar `mountinfo`. De las 322 entradas de montaje inspeccionadas, cuatro entradas `9p` contenían un campo adicional inesperado después del separador; las métricas de los sistemas de archivos no estaban disponibles. No se inspeccionó el contenido exacto del campo. La causa raíz está estrechamente relacionada con el formato de los montajes de WSL2, pero el campo malformado exacto sigue sin verificarse. No se ampliaron privilegios ni se desactivó ningún recopilador para ocultar el fallo. |
| GRAF-001 | **FAIL en la revisión automatizada de referencia** | El origen del montaje de enlace (bind mount) de Grafana difería de la ruta WSL que esperaba el recopilador bajo Docker Desktop. Se comprobaron manualmente el modo de solo lectura y la suma de verificación del archivo; la comprobación automatizada de la ruta continúa siendo un fallo. |
| KUMA-001 | **NOT_VERIFIED por el recopilador** | La ruta raíz de Kuma devolvió HTTP 302 hacia su panel; una solicitud posterior obtuvo HTTP 200. El recopilador no sigue redirecciones de forma deliberada. El monitor configurado se revisó por separado. |
| STORAGE-001 | **NOT_VERIFIED por el recopilador** | Se inspeccionaron las vistas de los sistemas de archivos de WSL/Docker mediante comprobaciones alternativas de solo lectura, pero estas no acreditaron el margen de capacidad del disco físico de Windows, el crecimiento del almacenamiento ni la suficiencia de la retención. |
| GRAF-LOG-001 | **REVIEW_REQUIRED** | Se identificaron cinco eventos históricos de Grafana con nivel de error. No se observó ninguno en una ventana posterior de 15 minutos; las causas siguen parcialmente sin clasificar y no se ha demostrado que estén resueltas. |
| BOUNDARY-001 | **NOT TESTED por completo** | No se verificaron de forma exhaustiva la accesibilidad desde la red local, la política del cortafuegos de Windows, el límite de acceso SSH remoto, todos los permisos efectivos ni la exposición física de Raspberry Pi. |

Las decisiones sobre los hallazgos combinan evidencia automatizada y manual, y no constituyen un desglose numérico conciliado con el contador agregado. Se conservan los informes y recuentos originales; no se volvieron a auditar los informes privados sin filtrar para esta corrección del estado de publicación.

Otros elementos automatizados con estado `REVIEW_REQUIRED` permanecen en los informes privados y no deben considerarse cerrados por este resumen.

## Evidencia de pruebas y limitaciones

La validación del repositorio (incluida la generación de las configuraciones LITE/FULL de Compose) y **29/29 pruebas unitarias de Python** se superaron localmente. GitHub Actions de esta PR documental constituye una **comprobación independiente del repositorio y de integración continua**; ni la validación estática ni un resultado satisfactorio de integración continua acreditan el estado de salud de servicios en funcionamiento.

Este piloto demuestra funcionamiento local real de los servicios y una investigación de fallo reproducible. **No** acredita un despliegue listo para producción, una investigación o traspaso completados, compatibilidad con Raspberry Pi ni la finalización del [ejercicio 001 (EN)](../exercises/001-baseline-health-review/README.md).

**Decisión de revisión:** piloto histórico público; cierre operativo NOT VERIFIED. No marcar el ejercicio 001 como COMPLETED basándose en este piloto WSL2.
