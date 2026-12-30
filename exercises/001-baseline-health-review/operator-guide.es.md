# Ejercicio 001 — guía para el operador

[English](operator-guide.md) · [Especificación del ejercicio (EN)](README.md) · [Registro de evidencia (EN)](evidence-summary.md)

**PREPARADO PARA REVISIÓN DEL OPERADOR · RESULTADO REAL SIN VERIFICAR.** Es una lista de comprobaciones, no un resultado ni una afirmación de que FS-001 esté cerrado. Trabaja únicamente en un laboratorio autorizado. No alteres tu equipo de uso diario ni llenes un disco real para provocar un hallazgo.

## 1. Elige una vía de ejecución

| Instalación existente | Nuevo laboratorio aislado |
| --- | --- |
| Identifica la revisión exacta y los archivos Compose activos sin modificar contenedores. Sigue las [comprobaciones manuales (EN)](queries-or-commands.md). Conserva cualquier configuración privada de WSL; detente si no puedes determinar la configuración efectiva. | Lee la [candidata guiada anclada (EN)](https://github.com/JimBLogic/defensive-homelab-blue-team/blob/d735e66d17cfcef6f7e0585fbca0e0da687e4697/docs/quickstart.md). Sigue sus requisitos y revisión exacta; inspecciona la configuración antes de aprobar el arranque. No está fusionada ni validada en ejecución. |

Prueba una plataforma cada vez: Windows 11 mediante Ubuntu WSL2 y Docker Desktop con motor Linux; Linux nativo de 64 bits; después, Raspberry Pi en hardware real. Informa de cada una por separado. No reutilices los mismos puertos para proyectos simultáneos. El ejercicio no exige cambiar firewall, controladores, firmware, privilegios, volúmenes existentes ni perfiles de servicios opcionales.

```mermaid
flowchart TD
    A["Elegir laboratorio autorizado y revisión exacta"] --> B["Requisitos y base LITE esperada"]
    B --> C{"¿Preparado y alcance correcto?"}
    C -- No --> D["Detenerse; registrar bloqueo"]
    C -- Sí --> E["Observación A: registrar evidencia"]
    E --> F["Al menos 5 minutos de funcionamiento normal"]
    F --> G["Observación B: comparar"]
    G --> H["Comprobaciones manuales privadas"]
    H --> I{"¿Evidencia obligatoria revisada?"}
    I -- No --> J["Incompleto; no declarar finalizado"]
    I -- Sí --> K["Revisión saneada y decisión documentada"]
```

## 2. Ejecuta las comprobaciones por orden

| Paso | Comprobación | Evidencia |
| --- | --- | --- |
| 01 | Confirma plataforma, revisión exacta, modo y herramientas necesarias; registra versiones localmente. | BH-01 |
| 02 | Confirma los cuatro contenedores esperados, su salud, interfaces exclusivamente locales y ausencia de servicios no previstos. | BH-02/03/04/14 |
| 03 | Recoge la observación A con el recolector manual correspondiente o el comando guiado `collect`. No reutilices el nombre del archivo. | BH-01–14 |
| 04 | Espera al menos cinco minutos de funcionamiento normal; recoge B en otro archivo. No reinicies ni provoques fallos durante esta revisión de base. | BH-09/10/11 |
| 05 | Revisa objetivos y series reales de Prometheus, origen de datos y panel real de Grafana, monitor autorizado e historial de Kuma. | BH-05/06/07/08 |
| 06 | Revisa en privado ubicación y capacidad del almacenamiento real, registros acotados, variación de reinicios, permisos efectivos y límites de red. | BH-09/10/11/12/13/14 |
| 07 | Registra hallazgos, límites, decisiones y traspaso simulado a segundo nivel; revisa la [lista de publicación (EN)](../SANITISATION.md). | BH-01–14 |

Las [consultas y comandos (EN)](queries-or-commands.md) son la referencia manual. Para la candidata sin fusionar usa únicamente sus instrucciones ancladas: los comandos no son intercambiables. Código de salida del recolector 0: comprobaciones registradas correctas; 1: alguna comprobación fallida; 2: comprobaciones incompletas/no disponibles/manuales. Ni el código 0 ni un contenedor en marcha acreditan por sí solos que el ejercicio se haya completado.

## 2.1. Recoge dos muestras privadas de LITE

**Windows 11.** En PowerShell comprueba que Ubuntu indica versión 2 y abre esa distribución. Si falta WSL2 o la integración de Docker Desktop, detente y registra el bloqueo. No instales otro motor. Usa el directorio personal de Linux, fuera de las unidades de Windows.

```powershell
wsl --list --verbose
wsl --status
wsl -d Ubuntu
```

**Ubuntu en WSL2 y Linux nativo.** En una sesión Bash interactiva normal, desde la raíz de la revisión usada para desplegar, anota estos resultados en privado. Comprueba Python 3.9 o posterior, Compose v2 y motor Linux local. Si hay cambios de configuración sin explicar, otro proyecto, perfiles opcionales o un archivo de montaje adicional que el recolector no contempla, detente. Conserva cualquier excepción local de WSL2 y sigue solo las consultas manuales compatibles. Las métricas de Docker Desktop describen su máquina virtual. La Raspberry Pi exige otra revisión en el dispositivo.

```bash
git rev-parse HEAD
git status --short
python3 --version
docker info --format '{{.OSType}}/{{.Architecture}}'
docker compose version
```

Confirma en privado la identidad del laboratorio y de los cuatro contenedores antes de A y después de B. Espera al menos cinco minutos de funcionamiento estable antes de A para que la consulta de CPU tenga muestras. Ejecuta los bloques por separado. El código 2 del recolector es habitual cuando falta revisión manual. Si no se creó el informe, detente. Si hay un fallo, conserva la evidencia y decide si es seguro seguir. No reinicies ni repares nada entre muestras.

### Vía A · LITE existente con los dos archivos Compose estándar

Usa esta vía únicamente si coinciden proyecto, `compose.yaml`, `compose.lite.yaml` y entorno privado. Crea un directorio nuevo. Si no aparece su ruta, detente.

```bash
umask 077
pair_dir="$(mktemp -d "$HOME/health-001.XXXXXXXX")"
test -n "$pair_dir" && test -d "$pair_dir" && printf '%s\n' "$pair_dir"
```

```bash
a="$pair_dir/A.json"
b="$pair_dir/B.json"
python3 deploy/scripts/baseline-health-review.py --mode lite --output "$a"
printf 'A exit = %s\n' "$?"
test -s "$a" && date -u
```

Si A existe y es seguro continuar, deja que transcurran cinco minutos antes de B.

```bash
sleep 300
python3 deploy/scripts/baseline-health-review.py --mode lite --output "$b"
printf 'B exit = %s\n' "$?"
test -s "$b" && date -u
```

### Vía B · Candidata guiada ya instalada

Desde la revisión guiada fijada arriba, comprueba los cuatro servicios. Si el estado no es el esperado, detente antes de recoger A. El lanzador crea un directorio privado distinto cada vez.

```bash
bash Run-Homelab.sh status
```

```bash
bash Run-Homelab.sh collect
printf 'A exit = %s\n' "$?"
```

Comprueba el primer archivo antes de continuar.

```bash
sleep 300
bash Run-Homelab.sh collect
printf 'B exit = %s\n' "$?"
```

Escribe las rutas absolutas locales de los dos archivos `health-review.json` cuando se soliciten, sin comillas. Los dos `run-context.json` sirven para cotejar versiones en privado. No son las observaciones.

```bash
read -r -p 'A (health-review.json) > ' a
read -r -p 'B (health-review.json) > ' b
```

### Ambas vías · Compara A y B sin conectarte a los servicios

En la misma terminal, sitúate en la raíz de la copia que contiene el [comparador](../../deploy/scripts/compare-health-reviews.py). Puede ser una copia aparte para conservar la instalación guiada. No cambies la revisión del laboratorio. El comparador solo lee los dos archivos y escribe un resumen local en pantalla.

```bash
python3 deploy/scripts/compare-health-reviews.py "$a" "$b"
printf 'A/B exit = %s\n' "$?"
```

| Salida | Qué hacer |
| --- | --- |
| 0 · `READY_FOR_REVIEW` | Revisar BH-01–14. El ejercicio sigue en curso. |
| 1 · `FINDINGS` | Revisar fallos, reinicios u OOM. Una subida no establece la causa. Comprobar también `incomplete`. |
| 2 · `INCOMPLETE` | Faltan datos o el contador disminuyó. Un valor nulo indica ausencia de evidencia. |
| 3 · `INVALID_PAIR` | Comprobar ficheros privados originales, orden UTC, intervalo mínimo de 300 segundos, revisión, huella y plataforma. Conservar los originales. |

La huella identifica el recolector. Dos contadores iguales no demuestran continuidad. Si el contenedor se recreó, cambió el equipo o se ajustó el reloj, documenta la interrupción. Los informes antiguos pueden representar contadores ausentes como cero. Confírmalos en privado. Un montaje traducido de Docker Desktop sigue requiriendo revisión.

### Contraste manual y límites

- **Prometheus.** En *Targets* revisa ambos trabajos, una instancia activa por trabajo, errores y antigüedad del último scrape. En *Query* contrasta estos valores y las [consultas de CPU, memoria y capacidad](queries-or-commands.md). Las tres primeras deben devolver una sola serie con valor 1. Compara los sistemas de archivos útiles en ambas muestras. Un recuento positivo por sí solo no identifica el disco de Docker ni resuelve FS-001.
- **Grafana.** En *Explore* elige el origen Prometheus, comprueba su salud y compara una métrica en un panel real con la consulta y ventana UTC equivalentes. Conserva las etiquetas en privado.
- **Kuma.** Inspecciona un monitor ya autorizado de disponibilidad de Prometheus, su intervalo, latidos y cortes entre A y B. La redirección local a la interfaz solo confirma acceso HTTP. Sin historial suficiente, registra SIN VERIFICAR.
- **Recursos y límites.** Revisa OOM, reinicios, CPU, porcentaje de memoria respecto al límite, volúmenes reales, retención, registros acotados, puertos, usuarios y permisos. Documenta tu decisión antes del traspaso simulado.

```promql
up{job="prometheus"}
up{job="node-exporter"}
node_scrape_collector_success{job="node-exporter",collector="filesystem"}
count(node_filesystem_size_bytes{job="node-exporter",fstype!~"tmpfs|overlay|squashfs"} > 0)
count(node_filesystem_avail_bytes{job="node-exporter",fstype!~"tmpfs|overlay|squashfs"} >= 0)
```

## 3. Decide qué significan las observaciones

| Observación | Decisión |
| --- | --- |
| Toda la evidencia necesaria está revisada y es útil | Una persona puede valorar si se cumplen los criterios de finalización. |
| Falla una comprobación, pero causa, impacto y decisión real están documentados | Registra el hallazgo; no marques la comprobación fallida como correcta. |
| Una observación obligatoria no está disponible o no puede revisarse adecuadamente por privacidad | SIN VERIFICAR; ejercicio incompleto. |
| Exposición inesperada, reinicios inexplicados, posible compromiso o exposición de secretos | Detente y evalúa en privado; no cambies la configuración solo para conseguir un resultado verde. |
| Existen métricas de almacenamiento en WSL2 | Evidencia de la vista del motor Linux, no del almacenamiento físico Windows ni del estado de Pi. FS-001 requiere revisión y decisión independientes. |

## 4. Hoja de trabajo privada (cópiala fuera de Git)

- Plataforma / función del entorno / revisión del código:
- Modo Compose y conjunto exacto de archivos efectivos (privado):
- Versiones y digests de herramientas e imágenes (privado):
- Observación A UTC / B UTC / minutos transcurridos:
- Servicios esperados / observados / salud:
- Objetivos requeridos y disponibilidad real de series:
- Origen de datos de Grafana + historial del monitor Kuma:
- Variación de reinicios / OOM / margen de almacenamiento / revisión de registros:
- BH-01–14: CORRECTO, FALLO, SIN VERIFICAR o NO APLICA justificado, con identificadores de evidencia:
- Hallazgo, impacto, confianza, decisión, acción realmente ejecutada, verificación:
- Traspaso simulado a segundo nivel (no enviado):
- Revisor del saneamiento / comprobaciones del repositorio / lagunas restantes:

Mantén ambos informes, registros sin filtrar, capturas y rutas en privado. Comparte únicamente un resumen minimizado tras revisarlo; sin secretos, identidades, IP, tokens, URL privadas ni etiquetas en bruto. Completa el [registro de evidencia (EN)](evidence-summary.md) solo con observaciones revisadas. No añadas resultados ficticios correctos a un registro real.

## 5. Siguiente hito — alerta controlada y recuperación (PLANIFICADO)

Tras la revisión de base, un ejercicio autorizado independiente puede usar **métricas sintéticas de prueba** para representar una alerta de capacidad de disco, sin modificar almacenamiento real. Registra transición esperada frente a observada, hora de alerta, triaje, recuperación y un caso negativo o de control. Una transición de umbral sintética comprueba una regla y un procedimiento; no demuestra un fallo de disco real, un ataque ni un sistema de notificación funcional salvo que se midan por separado. Se ha verificado un [caso sintético sin conexión](../005-detection-rule-tuning/synthetic-capacity/analyst-case.es.md); todavía no se ha ejecutado una prueba operativa en vivo de este hito ni se afirma ningún resultado operativo. No cambies las reglas de monitorización activas antes de revisar el alcance de ese ejercicio independiente.

**El éxito es evidencia defendible, no un panel perfecto.**
