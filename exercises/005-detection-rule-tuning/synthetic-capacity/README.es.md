# Alerta sintética de capacidad de almacenamiento · experimento sin conexión

[English](README.md) · [Caso de analista: cronología y traspaso](analyst-case.es.md) · [Ejercicio 005](../README.es.md) · [Ejercicio 001 (EN)](../../001-baseline-health-review/README.md) · [Practica cinco decisiones de analista](analyst-practice.es.md)

**Datos de prueba sintéticos verificados, no un caso SOC operativo.** El ejercicio 001, el ejercicio operativo 005, FS-001 y la PR #20 siguen pendientes. No se ha llenado ningún disco, recogido ninguna métrica real, enviado ninguna alerta ni modificado una pila de monitorización en funcionamiento.

## Qué ocurre

![Dos alertas ficticias en el minuto 3; en el minuto 4 el 15 % medido sale del umbral mientras la otra serie está ausente](../../../media/synthetic-capacity-timeline.es.svg)

La regla aislada evalúa la métrica ficticia `homelab_synthetic_filesystem_available_percent{lab="synthetic"}` una vez por minuto. Un valor consultado no negativo inferior al 15 % durante dos minutos activa un aviso; exactamente el 15 % queda fuera de esa condición. Los valores negativos, superiores al 100 % y las etiquetas ajenas al experimento no se tratan como alertas válidas de baja capacidad. **La regla no comprueba la frescura de la muestra.** El umbral es un ejemplo educativo, no una recomendación para cualquier sistema de archivos real.

En el minuto 4 ambos avisos dejan de estar activos. El 15 % medido respalda la salida del umbral en un escenario; la obsolescencia explícita significa que falta una medición utilizable en el otro. El analista mantiene este último sin resolver hasta obtener una nueva muestra válida. En el minuto 5 se comprueba directamente un 35 % para el escenario de ausencia; el dato de entrada del ciclo original también es 35 % y la réplica separada lo comprueba explícitamente.

## Más que el estado de una alerta

![Un dato antiguo retenido puede activar el aviso; ausencia explícita, valores inválidos y 35 % reciente requieren decisiones diferentes](../../../media/synthetic-capacity-quality.es.svg)

Los [datos adicionales de prueba](../../../tests/fixtures/synthetic-capacity/triage-counterexamples.test.yml) verifican cuatro grupos: muestras omitidas con un dato retenido de 120 segundos que sigue activando la alerta; obsolescencia explícita; valores inválidos altos y bajos que detienen la alerta sin acreditar normalidad; y comprobaciones directas en una réplica del ciclo. En grupos separados, una nueva muestra del 35 % con antigüedad cero respalda únicamente la salida medida del umbral. Una serie ausente no equivale a cero ni a normalidad. Una muestra omitida (`_`) no es necesariamente obsoleta de forma explícita; consulta la [documentación de consultas de Prometheus (EN)](https://prometheus.io/docs/prometheus/3.13/querying/basics/).

Consulta el [caso completo de analista](analyst-case.es.md) para ver cronología, clasificación, incertidumbre, controles, escalado simulado y traspaso a segundo nivel.

**Comparación avanzada opcional:** [¿Qué ocurre si la alerta exige también muestras recientes?](freshness-comparison.es.md) Compara dos reglas ficticias sin modificar la original, incluida la alerta que la condición de antigüedad puede perder.

## Reproducir

Desde la raíz del repositorio, comprueba que Python 3.9 o posterior está instalado (preferiblemente una versión mantenida, como 3.11 o posterior; [descargas oficiales de Python](https://www.python.org/downloads/)). Si falla el comando de versión, instala Python desde la fuente oficial o tu distribución y vuelve a abrir la terminal antes de continuar. No se necesita Docker ni un servidor Prometheus activo. El lanzador multiplataforma comprueba los hashes exactos de las pruebas y la versión de Promtool; admite un ejecutable existente **de confianza** o descarga explícitamente una versión oficial fijada a un directorio temporal privado.

**¿Prefieres descargar en vez de clonar?** Para estos lanzadores sin conexión puedes utilizar **Code → Download ZIP** en GitHub, extraerlo y abrir la terminal en la raíz extraída del repositorio (la carpeta que contiene `tests`). Git no es necesario para los lanzadores de reglas sin conexión; el validador completo del repositorio utiliza Git y Compose. Se comprobó una exportación limpia del código en Linux, en una ruta con espacios y un carácter no ASCII; los tres experimentos y la lectura del informe superaron las pruebas.

**Windows PowerShell**

```powershell
py -3 --version
py -3 tests/run_synthetic_capacity.py --fetch-official
```

**Linux / WSL2 / Raspberry Pi con Linux de 64 bits**

```sh
python3 --version
python3 tests/run_synthetic_capacity.py --fetch-official
```

El parámetro opcional `--fetch-official` descarga un archivo oficial de [Prometheus 3.13.1](https://github.com/prometheus/prometheus/releases/tag/v3.13.1), verifica el SHA-256 fijado del manifiesto oficial y extrae únicamente Promtool en almacenamiento temporal. No instala servicios, cambia PATH ni requiere privilegios de administrador. Selección de archivos compatible: Linux amd64, Linux arm64 y Windows amd64. Otras arquitecturas se detienen con una explicación. Las pruebas CI en máquinas alojadas son independientes de la validación física WSL2/Pi o del despliegue en el dispositivo.

**¿Ya tienes Promtool 3.13.1?** Utiliza `python3 tests/run_synthetic_capacity.py` (Windows: `py -3 tests/run_synthetic_capacity.py`) si está en PATH o añade `--promtool /ruta/a/promtool` (Windows: ruta explícita a `promtool.exe`). Este modo por defecto no descarga nada y confía en la procedencia del ejecutable existente.

<details>
<summary>Avanzado · exportación de evidencia, comandos exactos y hoja de triaje declarativa</summary>

### Exportar un informe sanitizado (opcional)

El informe solo se escribe tras obtener SUCCESS agregado. Indica una **ruta absoluta nueva .json fuera del repositorio**, cuyo directorio superior ya exista. Estos ejemplos crean un directorio temporal nuevo para la evidencia:

```sh
out=$(mktemp -d)
python3 tests/run_synthetic_capacity.py --fetch-official --report "$out/synthetic-capacity.json"
```

```powershell
$out = Join-Path $env:TEMP ("homelab-evidence-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $out | Out-Null
py -3 tests/run_synthetic_capacity.py --fetch-official --report (Join-Path $out "synthetic-capacity.json")
```

El informe incluye hashes fijados de los datos de prueba, procedencia explícita, versión y plataforma declarada por la herramienta, totales declarados y resultados agregados observados. No incluye salidas originales de comandos, nombres de usuario, rutas del equipo ni telemetría real. Es un resumen sin firma generado por el lanzador, no evidencia independiente de cada comprobación ni del hardware físico. Revísalo antes de compartirlo. La CI alojada usa una lectura estricta e independiente del JSON antes de publicar los artefactos por plataforma (conservación de 30 días). Comprueba los campos exactos, la plataforma, los hashes fijados, los recuentos y todos los indicadores de alcance; no ejecuta de nuevo el motor ni convierte el informe sin firma en evidencia independiente. Puedes repetir esta comprobación desde la raíz, por ejemplo:

```sh
python3 tests/verify_synthetic_report.py "$out/synthetic-capacity.json" --platform linux-amd64
```

Usa `linux-arm64` para ARM64 o, en PowerShell, `py -3 tests/verify_synthetic_report.py (Join-Path $out "synthetic-capacity.json") --platform windows-amd64`. Añade explícitamente `--provenance existing` si el informe utilizó un ejecutable existente y no un archivo verificado durante esa ejecución. Una discrepancia detiene la comprobación sin declarar éxito.

### Comandos exactos

Si has verificado el ejecutable oficial de forma independiente, ejecuta desde la raíz del repositorio:

```sh
cd tests/fixtures/synthetic-capacity
promtool --version
promtool check rules alert.rules.yml
promtool test rules alert.test.yml triage-counterexamples.test.yml
```

Para la hoja opcional de analista determinista, comprueba desde la raíz que PyYAML está disponible:

```sh
python3 -c "import yaml; print(yaml.__version__)"
python3 tests/replay_synthetic_case.py
```

Si no está disponible, crea un entorno virtual aislado e instala PyYAML 6.0.3 ([paquete oficial](https://pypi.org/project/PyYAML/6.0.3/)). Esta es la versión usada en la validación local.

```sh
python3 -m venv .venv-case
.venv-case/bin/python -m pip install PyYAML==6.0.3
.venv-case/bin/python tests/replay_synthetic_case.py
```

Equivalentes en Windows PowerShell:

```powershell
py -3 -m venv .venv-case
.\.venv-case\Scripts\python.exe -m pip install PyYAML==6.0.3
.\.venv-case\Scripts\python.exe tests/replay_synthetic_case.py
```

La hoja genera seis filas de los datos **originales** revisados y las etiqueta como `DECLARED_FIXTURE_EXPECTATIONS_ONLY`; no es un segundo motor de reglas ni evidencia de valores observados independientemente. No montes estos archivos en Compose real ni envíes notificaciones.

</details>

## Evidencia — 30 de diciembre de 2026

| Comprobación | Resultado |
| --- | --- |
| Revisión de datos originales (conservada) | [f5b5db1](https://github.com/JimBLogic/defensive-homelab-blue-team/tree/f5b5db1e9ee340daa11516d4559f482f2212eeb2/tests/fixtures/synthetic-capacity) |
| Herramienta local verificada | Promtool 3.13.1, Linux amd64; SHA-256 del archivo oficial `962b812371aff838d152b6ff2d56fdb7a6396f5542f48ebf73421b9721f0d103` |
| Validación de regla | SUCCESS: 1 rules found |
| Datos originales | SUCCESS, 4 grupos: 11 comprobaciones de alertas activas + 9 de PromQL (20 comprobaciones declaradas) |
| Datos adicionales | SUCCESS, 4 grupos: 9 comprobaciones de alertas activas + 14 de PromQL (23 comprobaciones declaradas) |
| Total | 8 grupos, 20 comprobaciones de alerta + 23 de consulta = 43 comprobaciones declaradas; SUCCESS agregado de ambos archivos |
| Control negativo independiente (Linux amd64) | Solo copia temporal: antigüedad esperada de 119 s, calculada de 120 s; Promtool salió con código 1. Los originales volvieron a superar las pruebas (código 0; hashes sin cambios). |
| Ejecución multiplataforma alojada (candidata inicial) | [GitHub Actions 52823452015](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52823452015): Linux amd64, Linux arm64, Windows amd64 PASS; sin prueba física de Pi/WSL/equipo. |
| SHA-256 de regla | `2d2e280b8965c284c6b94230d9602c09cdc76de4ab48eb635d9b03c06974e4f9` |
| SHA-256 de datos originales | `42d7f06689ec4b3cba9fb18eb8dfc309d634d48bd1170b421c0e9bbb3de42bca` |
| SHA-256 de datos adicionales | `bfe72187a1d62fe8effb029b47d941f0e04a2093ece5562398524a8ef14a8628` |

Promtool registra un SUCCESS agregado, no un resultado numerado individual para cada comprobación. Son expectativas declaradas comprobadas por un motor de reglas sin conexión, no 43 alertas reales ni 43 equipos. Referencias: [pruebas unitarias de reglas Prometheus (EN)](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/) y [semántica de reglas de alerta (EN)](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/). El [caso de analista](analyst-case.es.md) documenta las decisiones y sus límites.
