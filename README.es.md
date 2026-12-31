# Defensive Homelab Blue Team

<picture>
  <source media="(max-width: 979px)" srcset="media/banner.compact.es.svg">
  <img src="media/banner.es.svg" alt="Defensive Homelab Blue Team · laboratorio defensivo, validación operativa pendiente">
</picture>

[Español](README.es.md) · [English](README.md) · [Portfolio de JimBLogic](https://jimblogic.github.io/)

**Base defensiva documentada · validación operativa en curso**

Laboratorio Docker reproducible, pensado para Raspberry Pi 4 y para aprender en Linux y Windows mediante WSL2. Sirve para observar la salud de los servicios, investigar fallos, documentar límites de seguridad y recopilar evidencia. El despliegue en Pi y el ejercicio 001 siguen sin verificarse.

**Primera revisión:** [Caso de analista en 30 segundos](exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.es.md#decisión-en-30-segundos) · [Cinco competencias y evidencia](docs/skills-and-evidence.es.md)

## Empieza aquí

| Quiero… | Dónde empezar |
| --- | --- |
| Entender el laboratorio en 90 segundos | [Arquitectura y estado](#el-laboratorio-de-un-vistazo) · [Competencias y evidencia](docs/skills-and-evidence.es.md) |
| Consultar evidencia real | [Piloto WSL2 y recuperación FS-001](#cronología-de-evidencia) |
| Reproducir la rama principal | [Guía de despliegue](deploy/README.es.md) · [Comprobaciones](#reproducir-y-validar) |
| Revisar la candidata guiada para Windows/Linux | [Guía anclada (EN)](https://github.com/JimBLogic/defensive-homelab-blue-team/blob/d735e66d17cfcef6f7e0585fbca0e0da687e4697/docs/quickstart.md) (sin fusionar ni validar en ejecución) |
| Practicar cómo documentar una decisión SOC sin modificar el equipo | [Paquete de evidencia FS-001: práctica sin conexión](exercises/001-baseline-health-review/fs001-evidence-pack.es.md) (solo sintético; resultado operativo sin verificar) |
| Ejecutar el siguiente ejercicio SOC | [Guía del operador (ES/EN)](exercises/001-baseline-health-review/operator-guide.es.md) · [Cola de ejercicios](#cola-de-ejercicios) |
| **Consultar un caso SOC sintético reproducible** | [Caso de analista: que desaparezca una alerta no significa recuperación](exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.es.md) · [Ejecutar las pruebas sin conexión](exercises/005-detection-rule-tuning/synthetic-capacity/README.es.md#reproducir) (solo sintético) |

## El laboratorio de un vistazo

<picture>
  <source media="(max-width: 979px)" srcset="media/architecture.compact.es.svg">
  <img src="media/architecture.es.svg" alt="Node Exporter entrega métricas a Prometheus y Grafana; Uptime Kuma comprueba disponibilidad por separado; el operador contrasta evidencias.">
</picture>

[Ver diagrama completo](media/architecture.es.svg)

La configuración Compose LITE incluye cuatro servicios por defecto. Este diagrama Mermaid del repositorio representa el diseño del proyecto; no es un gráfico de un fabricante, una captura ni una reconstrucción de la red física doméstica.

<details>
<summary>Ver arquitectura detallada y límites de gestión (Mermaid)</summary>

```mermaid
flowchart LR
    H["Equipo Linux / WSL2 autorizado"] --> E["Node Exporter: métricas del equipo"]
    E --> P["Prometheus: recopilar y guardar"]
    P --> G["Grafana: visualizar e investigar"]
    U["Uptime Kuma: comprobar disponibilidad"] --> A["Operador: evaluar evidencia"]
    G --> A
    B["Interfaces de administración locales"] --- G
    B --- P
    B --- U
```

</details>

**Cómo leerlo:** [Node Exporter](https://prometheus.io/docs/guides/node-exporter/) aporta métricas de la vista del motor/equipo Linux a [Prometheus](https://prometheus.io/docs/introduction/overview/) y [Grafana consulta Prometheus](https://grafana.com/docs/grafana/latest/datasources/prometheus/). [Uptime Kuma](https://github.com/louislam/uptime-kuma) registra disponibilidad por separado. Las tres interfaces de gestión se limitan a loopback por defecto; Node Exporter no publica puertos en el equipo y usa una red interna de métricas. Es el diseño configurado, no una prueba del aislamiento físico o del firewall.

[Arquitectura y límites de confianza](docs/architecture.es.md) · [LITE frente a FULL](docs/lite-vs-full.es.md).

## Cronología de evidencia

| Fecha / entorno | Evidencia | Conclusión |
| --- | --- | --- |
| 4 nov 2026 · WSL2 / Docker Desktop | [Cuatro servicios en marcha y dos observaciones fechadas](docs/validation-wsl2-2026-11-04.es.md) | Piloto histórico degradado por telemetría de almacenamiento FS-001. |
| 5 nov 2026 · recuperación WSL2 | [PR #18, últimas comprobaciones funcionales (EN)](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/18) | 9 series de tamaño positivo, 9 de capacidad disponible no negativa, 4 de tamaño no temporal; 0 errores coincidentes en 58 líneas de registro acotadas. Recuperación funcional verificada en ese momento. |
| 29 dic 2026 · candidata offline Linux | [Registro de validación anclado (EN)](https://github.com/JimBLogic/defensive-homelab-blue-team/blob/d735e66d17cfcef6f7e0585fbca0e0da687e4697/docs/guided-validation-2026-12-29.md) | 43/43 pruebas unitarias y renderizado real de Compose registrados; sin motor Docker ni ejecución en plataformas objetivo. |
| 30 dic 2026 · evaluación de regla sintética | [Caso de almacenamiento y contraejemplos](exercises/005-detection-rule-tuning/synthetic-capacity/README.es.md) | 8 grupos, 43 comprobaciones declaradas; 20 originales + 23 adicionales. Sin disco real ni alertas operativas. |
| 30 dic 2026 · comparación separada de antigüedad | [Contrapartida entre alerta y antigüedad](exercises/005-detection-rule-tuning/synthetic-capacity/freshness-comparison.es.md) | 5 grupos, 69 comprobaciones declaradas, SUCCESS agregado sin conexión en tres plataformas alojadas. Sin ajuste operativo. |
| 30 dic 2026 · estudio sintético acotado de sensibilidad | [Comparación de 25 celdas](exercises/005-detection-rule-tuning/synthetic-capacity/freshness-sensitivity.es.md) | 5 grupos, 209 comprobaciones declaradas; SUCCESS agregado local y alojado en tres plataformas. [Registro de verificación](docs/synthetic-soc-validation-2026-12-30.es.md). Sin inferir tasas reales ni un umbral óptimo. |

**FS-001:** el informe original del 4 de noviembre conserva su valor como observación histórica degradada. La PR #18 sigue en borrador, sin fusionar. La recuperación del día 5 no acredita estabilidad sostenida, almacenamiento físico de Windows, salud de Raspberry Pi ni finalización del ejercicio 001.

## Evidencia operativa

**Todavía no hay ningún ejercicio operativo completado publicado.** Raspberry Pi: NO PROBADO. Solo cuentan los informes revisados por una persona y marcados como completados en `exercises/`; las pruebas estáticas y el piloto no cierran el ejercicio 001. La etiqueta de estado **Base defensiva documentada · validación operativa en curso** describe el diseño de despliegue documentado, no una validación operativa nativa.

## Cola de ejercicios

| Ejercicio | Estado | Entregable |
| --- | --- | --- |
| [001 — Revisión de salud de servicios (EN)](exercises/001-baseline-health-review/README.md) | EN CURSO / SIN VERIFICAR | Recogida de solo lectura, revisión, conclusiones y límites de confianza. |
| [002 — Triaje de autenticación (EN)](exercises/002-authentication-triage/README.md) | PLANIFICADO | Correlacionar eventos de autenticación con actividad de prueba autorizada. |
| [003 — Investigación de procesos / PowerShell (EN)](exercises/003-process-or-powershell-investigation/README.md) | PLANIFICADO | Reconstruir árbol de procesos y justificar clasificación. |
| [004 — Investigación de red / DNS (EN)](exercises/004-network-dns-investigation/README.md) | PLANIFICADO | Correlacionar evidencia de red controlada con un proceso. |
| [005 — Ajuste de reglas de detección](exercises/005-detection-rule-tuning/README.es.md) | CASO SINTÉTICO VERIFICADO / OPERATIVO PENDIENTE | [Caso de analista sintético](exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.es.md); comparación real antes/después pendiente. |

Se usa la [misma plantilla de investigación (EN)](exercises/_investigation-template.md). Las correspondencias ATT&CK requieren comportamiento observado, telemetría y confianza declarada; una revisión de salud no suele requerir una correspondencia ATT&CK.

## Decisiones de seguridad y privacidad

- LITE incluye cuatro servicios con límites conservadores. FULL eleva límites; los perfiles opcionales cAdvisor (`containers`), AdGuard Home (`dns`) y CrowdSec (`detection`) requieren revisión separada.
- Las interfaces de administración se enlazan a `127.0.0.1`; Node Exporter y cAdvisor no publican puertos en el equipo. La vía de administración documentada es SSH con reenvío de puertos. Falta validar en ejecución el equipo y firewall.
- Se configuran `no-new-privileges`, etiquetas de imagen candidatas y rotación de registros. Las etiquetas por sí solas no prueban digests inmutables ni compatibilidad ARM64.
- El espacio de PID y el montaje de raíz de solo lectura de Node Exporter son excepciones explícitas. El modo privilegiado de cAdvisor y sus montajes tienen mayor riesgo (incluso un montaje de solo lectura de `/var/run` puede exponer el socket Docker) y permanecen desactivados para el ejercicio 001. Consulta [excepciones y condiciones de parada (EN)](security/runtime-exceptions.md).
- Las credenciales reales, configuraciones, registros sin filtrar, historiales DNS, capturas de tráfico y pantallas específicas del equipo permanecen privados. Publica únicamente resúmenes revisados y minimizados.

## Reproducir y validar

La rama `main` actual es la base manual. Empieza por la [guía de despliegue y requisitos](deploy/README.es.md). En un equipo Linux de laboratorio autorizado, una vez configurado el entorno correspondiente, este es el punto de entrada existente para revisar en solo lectura:

```bash
cd deploy
./scripts/preflight-check.sh lite
./scripts/verify-stack.sh lite
python3 scripts/baseline-health-review.py --mode lite --output /tmp/baseline-health-review.json
```

El recolector no instala, inicia, detiene ni reconfigura servicios. Proyecta campos conocidos en un informe saneado, impide guardarlo dentro del repositorio y no completa ejercicios automáticamente. Código de salida 2: comprobaciones incompletas/manuales; 1: comprobación fallida. Revisa el informe de forma privada antes de terminar el [ejercicio 001 (EN)](exercises/001-baseline-health-review/README.md).

Para validar el código desde la raíz del repositorio:

```bash
./deploy/scripts/validate-repository.sh
python3 -m unittest discover -s tests -v
```

El renderizado Compose exige Docker Compose; usa `REQUIRE_COMPOSE=1` para fallar si no está disponible. Consulta [validación histórica (EN)](docs/validation-2026-10-08.md). Para la candidata guiada independiente de Windows/WSL2 y Linux nativo, usa la guía anclada anterior. Validar offline no equivale a desplegar en hardware físico.

## Biblioteca de referencia

[Hoja de ruta (EN)](docs/roadmap.md) · [SIEM y telemetría (EN)](docs/siem-telemetry-roadmap.md) · [Matriz de imágenes (EN)](docs/version-matrix.md) · [Lecciones aprendidas (EN)](docs/lessons-learned.md)

[Hardening (EN)](security/hardening-checklist.md) · [Registros y monitorización (EN)](security/logging-and-monitoring.md) · [Copias y restauración (EN)](security/backup-strategy.md) · [Selección de herramientas (EN)](blue-team-tools/tool-selection.md) · [Lecciones de privacidad Bitcoin/Lightning (EN)](bitcoin-security/opsec-notes.md)

[Saneamiento de evidencia (EN)](exercises/SANITISATION.md) · [Comunicación de problemas de seguridad (EN)](SECURITY.md)

**Construir menos. Operar más. Evidencia por encima de las afirmaciones.**
