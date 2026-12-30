# Conjunto reproducible de archivos Compose

[English](README.md) · [Español](README.es.md) · [Inicio](../README.es.md)

**Base defensiva preparada para despliegue · validación operativa en curso**

Esta guía describe el comportamiento configurado. No se ha verificado ningún despliegue en ejecución mediante los ejercicios publicados.

Este despliegue utiliza el siguiente conjunto de archivos Compose v2 en lugar del anterior archivo único `docker-compose.yml`:

- `compose.yaml` contiene los servicios compartidos, redes, volúmenes, enlaces privados, registros, comprobaciones de salud y perfiles opcionales.
- `compose.lite.yaml` establece límites conservadores de recursos para LITE.
- `compose.full.yaml` establece límites de recursos para FULL; los servicios opcionales siguen requiriendo perfiles explícitos.

Se conservan los volúmenes con nombre existentes: `uptime_kuma_data`, `prometheus_data`, `grafana_data`, `adguard_work`, `adguard_conf`, `crowdsec_data` y `crowdsec_config`.

## Comando LITE

```bash
cd deploy
cp .env.example .env
$EDITOR .env
./scripts/validate-repository.sh
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml config --quiet
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml up -d
```

## Comando FULL

```bash
cd deploy
cp .env.example .env
$EDITOR .env
./scripts/validate-repository.sh
docker compose --env-file .env -f compose.yaml -f compose.full.yaml config --quiet
docker compose --env-file .env -f compose.yaml -f compose.full.yaml up -d
```

No utilices `docker compose down -v` a la ligera, ya que elimina los volúmenes persistentes con nombre. Para volver al despliegue anterior, recupera el commit anterior de Git y genera la configuración antes de reiniciar.

---

# Base Docker Blue Team para Raspberry Pi 4

## 1. Propósito

Este directorio proporciona la primera base Docker comprobable del laboratorio Defensive Homelab Blue Team. Está diseñada para aprender en un entorno controlado con Raspberry Pi 4 y solo inicia cuatro servicios por defecto:

- Uptime Kuma, para comprobar disponibilidad.
- Prometheus, para recopilar métricas.
- Node Exporter, para obtener métricas del equipo Linux.
- Grafana OSS, para visualizar paneles.

cAdvisor y AdGuard Home requieren los perfiles explícitos `containers` y `dns`. CrowdSec solo está definido en FULL, tras el perfil desactivado `detection`; la adquisición de registros y la gestión de alertas siguen sin validar. No se necesita ningún servicio opcional para el ejercicio 001.

## 2. Requisitos de hardware previstos

- Raspberry Pi 4 con 8 GB de RAM.
- Sistema operativo Linux de 64 bits compatible con Docker.
- SSD de 1 TB montado y comprobado por el operador.
- Alimentación estable y conexión de red por cable cuando sea factible.

El despliegue no presupone un nombre de dispositivo SSD, sistema de archivos ni ruta de montaje concretos. Utiliza un marcador como `<SSD_MOUNT_POINT>` en las notas y adapta las decisiones de almacenamiento al equipo real. Nada de este repositorio formatea ni vuelve a particionar el almacenamiento.

## 3. Modelo de seguridad

- Uptime Kuma, Prometheus y Grafana se enlazan a `127.0.0.1` por defecto.
- Se accede a los paneles desde `<ADMIN_WORKSTATION>` mediante reenvío de puertos por SSH.
- Node Exporter y cAdvisor no publican puertos en el equipo; Prometheus los alcanza mediante la red interna `metrics`.
- cAdvisor está desactivado por defecto porque requiere montajes sensibles de solo lectura y acceso privilegiado.
- AdGuard Home está desactivado por defecto y enlaza sus puertos de DNS de prueba y de administración a localhost.
- CrowdSec sigue desactivado tras el perfil `detection`, sin un componente de remediación (bouncer) ni adquisición de registros validada.
- Las credenciales, direcciones, nombres de equipo, registros y valores de entorno reales se mantienen fuera de Git.

## 4. Requisitos previos

- Una instalación Linux de 64 bits mantenida para Raspberry Pi.
- Docker Engine instalado siguiendo documentación oficial y fiable: [instalación en Debian](https://docs.docker.com/engine/install/debian/) o [motor WSL 2 de Docker Desktop](https://docs.docker.com/desktop/features/wsl/) para el piloto independiente de Windows. Elige la vía compatible con el equipo, no ambas.
- Complemento Docker Compose v2.
- Git para obtener el repositorio.
- Acceso SSH desde `<ADMIN_WORKSTATION>` si los paneles se consultarán a distancia.
- Un montaje SSD autorizado por el operador con espacio suficiente para conservar métricas y copias de seguridad.

No utilices scripts externos de instalación sin revisar. Confirma los orígenes de los paquetes y las instrucciones de instalación para el sistema operativo elegido.

## 5. Preparación recomendada del equipo

Antes del despliegue:

1. Aplica las actualizaciones revisadas del sistema operativo y reinicia si es necesario.
2. Confirma la sincronización de la hora del sistema.
3. Confirma que el SSD está montado en el `<SSD_MOUNT_POINT>` previsto y que sigue montado después de un reinicio planificado.
4. Revisa el espacio libre, la salud del sistema de archivos, la memoria, la temperatura y la estabilidad de la alimentación.
5. Confirma que la cuenta administrativa puede ejecutar Docker sin exponer su API.
6. Decide dónde almacenar las copias de seguridad cifradas o con control de acceso, como `<BACKUP_TARGET>`.

Esta guía no formatea discos, modifica reglas del cortafuegos ni altera la configuración de SSH.

## 6. Verificación de Docker y Compose

Ejecuta estas comprobaciones de versión de solo lectura:

```bash
docker --version
docker compose version
```

Una vez preparados el repositorio y `.env`, el script de comprobación previa incluido verifica acceso a Docker, arquitectura, memoria, espacio de disco, archivos requeridos, marcadores y generación de la configuración Compose:

```bash
./scripts/preflight-check.sh
```

## 7. Preparación del repositorio

Clona el repositorio público mediante HTTPS o SSH utilizando los métodos estándar de GitHub:

```bash
git clone https://github.com/JimBLogic/defensive-homelab-blue-team.git
cd defensive-homelab-blue-team/deploy
```

El repositorio es público, pero el laboratorio en ejecución no lo es. No incluyas tokens, credenciales, URL remotas privadas, nombres reales de equipos, datos de LAN ni evidencia operativa en bruto o identificativa en commits, historial de comandos, incidencias o documentación.

Antes de publicar una rama, ejecuta:

```bash
./scripts/validate-repository.sh
```

El validador comprueba nombres de archivos versionados, patrones comunes de secretos, enlaces de Compose, etiquetas de imágenes, marcadores y sintaxis del repositorio. Es una medida de prevención, no una prueba de que el commit no contiene datos sensibles; revisa también todas las diferencias manualmente.

## 8. Preparación del archivo de entorno

Si `.env` no existe todavía, créalo a partir del ejemplo seguro:

```bash
cp .env.example .env
```

Edita `.env` localmente y sustituye todos los marcadores entre corchetes angulares, incluido `<CHANGE_ME_LONG_RANDOM_PASSWORD>`. El archivo real `.env` está excluido de Git y nunca se debe incluir en un commit. Restringe sus permisos según la política de seguridad del equipo.

Revisa la configuración generada antes de iniciar los contenedores:

```bash
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml config --quiet
```

El ejemplo utiliza etiquetas de imágenes candidatas explícitas de `.env.example`. Comprueba los manifiestos ARM64 en Raspberry Pi antes de afirmar compatibilidad en ejecución.

## 9. Iniciar el conjunto de servicios por defecto

Ejecuta la comprobación previa y después inicia únicamente los servicios por defecto:

```bash
./scripts/preflight-check.sh
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml up -d
```

Este comando no activa ningún perfil opcional.

## 10. Verificar los contenedores en ejecución

Revisa el estado de los servicios y los registros recientes:

```bash
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml ps
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml logs --tail=50
./scripts/verify-stack.sh
```

Los servicios esperados por defecto son `uptime-kuma`, `prometheus`, `node-exporter` y `grafana`. Considera los reinicios repetidos, los estados no saludables, las métricas ausentes o los errores inesperados como hallazgos que requieren investigación.

## 11. Acceder a los paneles de forma segura mediante túneles SSH

Desde `<ADMIN_WORKSTATION>`, crea un túnel por panel según sea necesario:

```bash
ssh -L 3001:127.0.0.1:3001 <USER>@<HOMELAB_HOST>
ssh -L 9090:127.0.0.1:9090 <USER>@<HOMELAB_HOST>
ssh -L 3000:127.0.0.1:3000 <USER>@<HOMELAB_HOST>
```

Mientras el túnel correspondiente esté abierto, utiliza:

- Uptime Kuma: `http://127.0.0.1:3001`
- Prometheus: `http://127.0.0.1:9090`
- Grafana: `http://127.0.0.1:3000`

Son direcciones de bucle local, no valores de infraestructura real. No cambies los enlaces de Compose para exponerlos a toda la LAN o a direcciones públicas sin una revisión específica de exposición.

## 12. Primera comprobación de Uptime Kuma

1. Abre Uptime Kuma mediante el túnel SSH.
2. Crea la cuenta inicial de administrador con una credencial local robusta almacenada fuera de Git.
3. Añade una comprobación HTTP interna de Docker para `http://prometheus:9090/-/ready`.
4. Utiliza un nombre visible saneado, como `<SERVICE_NAME>`.
5. Registra el estado esperado, el intervalo de comprobación y qué duración de fallo se consideraría un incidente.

No añadas objetivos públicos reales ni copies secretos de notificación en este repositorio.

## 13. Primera comprobación de Prometheus

Abre Prometheus mediante el túnel SSH y revisa la página Targets. La configuración por defecto debería mostrar:

- `prometheus:9090` para la automonitorización de Prometheus.
- `node-exporter:9100` para las métricas del equipo.

cAdvisor no debería aparecer hasta habilitar su archivo de destino revisado mediante el perfil `containers`. Registra cualquier fallo en la recopilación de métricas sin publicar etiquetas del equipo ni datos operativos en bruto.

## 14. Primera comprobación de Grafana

1. Abre Grafana mediante el túnel SSH.
2. Inicia sesión con las credenciales locales configuradas en `.env`.
3. Confirma que el origen de datos Prometheus preconfigurado funciona correctamente.
4. Crea un panel mínimo para investigar CPU, memoria, sistema de archivos y salud de servicios.
5. Mantén saneadas las etiquetas de los paneles y aún no publiques capturas.

## 15. Perfiles opcionales

La [referencia oficial de perfiles de Docker Compose](https://docs.docker.com/reference/compose-file/profiles/) explica cómo se seleccionan perfiles; la política de este laboratorio es más restrictiva que un ejemplo de despliegue general.

FULL por sí solo conserva todos los perfiles opcionales desactivados. Revisa las [excepciones de ejecución (EN)](../security/runtime-exceptions.md) antes de cualquier activación. Puede que sigan ejecutándose contenedores de una revisión FULL anterior; revísalos de forma privada y detén explícitamente los servicios no deseados sin eliminar volúmenes.

### Métricas de contenedores: `containers` — excepción de alto riesgo

No es necesario para el ejercicio 001. cAdvisor conserva el modo privilegiado y montajes amplios del equipo. `/var/run:ro` puede exponer el socket de Docker; solo lectura no restringe los permisos de la API del socket. No se ha verificado la necesidad del modo privilegiado en este equipo. Solo después de una revisión específica de privilegios, recursos y privacidad:

```bash
cp prometheus/cadvisor-target.example.yml prometheus/targets/cadvisor.yml
docker compose --env-file .env -f compose.yaml -f compose.full.yaml --profile containers up -d
```

Git ignora el archivo de destino. cAdvisor no publica ningún puerto en el equipo. Detén el servicio y retira su archivo de descubrimiento como se describe en EX-002 cuando ya no lo necesites; no afirmes que una red interna elimina el riesgo asociado a los privilegios.

### Seguridad DNS: `dns`

AdGuard Home se destina a pruebas de DNS y administración en localhost, no al DNS de la LAN. Solo después de una revisión específica de privacidad y capacidad:

```bash
docker compose --env-file .env -f compose.yaml -f compose.full.yaml --profile dns up -d
```

No dirijas clientes domésticos a este servicio, no recopiles historiales de navegación ni sustituyas la configuración DNS para este ejercicio.

### Detección: `detection` — planificada, desactivada

En FULL existe una definición de CrowdSec desactivada. Revisa `crowdsec/README.md` y `acquis.example.yaml` incluso antes de un despliegue de prueba. No hay un origen de adquisición aprobado ni un resultado de detección o remediación. No existe un componente bouncer; para las primeras investigaciones SOC se utiliza únicamente la vía Windows/Sysmon → Wazuh externo.

## 16. Detener el conjunto

Detén y elimina los contenedores Compose y las redes del proyecto conservando los volúmenes con nombre:

```bash
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml down
```

Utiliza en su lugar el conjunto de archivos FULL si ese es el modo que está en ejecución. No añadas `-v` a menos que los volúmenes con nombre se hayan respaldado y se haya autorizado su eliminación intencionada.

## 17. Flujo de actualización

1. Lee las notas de versión y los avisos de seguridad de origen.
2. Realiza una copia de seguridad de la configuración necesaria y de los datos de volúmenes con nombre.
3. Cambia una etiqueta de imagen o un grupo lógico de servicios cada vez.
4. Genera la configuración y revisa sus diferencias.
5. Descarga las imágenes revisadas, vuelve a crear los servicios y verifica su salud.
6. Registra las versiones validadas y la decisión sobre la reversión.

```bash
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml config --quiet
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml pull
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml up -d
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml ps
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml logs --tail=50
```

## 18. Notas sobre las copias de seguridad

El conjunto por defecto almacena los datos persistentes en volúmenes con nombre:

- `uptime_kuma_data`
- `prometheus_data`
- `grafana_data`

El perfil DNS opcional añade `adguard_work` y `adguard_conf`. Inspecciona los metadatos de los volúmenes con `docker volume inspect <VOLUME_NAME>` y diseña un método de copia que produzca una copia coherente en `<BACKUP_TARGET>`.

No incluyas en commits datos de volúmenes, contenido de bases de datos, archivos de copia, `.env`, credenciales de paneles ni registros en bruto. Una copia de seguridad no se considera válida hasta que se complete correctamente una prueba de restauración aislada.

## 19. Resolución de problemas

Empieza con comprobaciones de estado y configuración de solo lectura:

```bash
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml config --quiet
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml ps
docker compose --env-file .env -f compose.yaml -f compose.lite.yaml logs --tail=50 <SERVICE_NAME>
ss -lnt
df -h
free -h
```

Preguntas habituales de revisión:

- ¿Contiene todavía `.env` el marcador `<CHANGE_ME>`?
- ¿Utiliza otro proceso local el puerto de bucle local seleccionado?
- ¿Se reinicia el servicio repetidamente?
- ¿Puede Prometheus resolver el nombre del servicio Docker?
- ¿Tiene el SSD suficiente espacio libre?
- ¿Ha introducido el fallo un cambio reciente de imagen o configuración?

Mantén saneadas las notas de resolución de problemas y evita pegar registros en bruto en Git.

## 20. Ejercicio operativo 001 — Revisión de salud de servicios

**EN CURSO / SIN VERIFICAR.** El procedimiento de referencia, los criterios de finalización, el registro de evidencias y las lecciones se encuentran en [Ejercicio 001 (EN)](../exercises/001-baseline-health-review/README.md).

```bash
./scripts/verify-stack.sh lite
python3 scripts/baseline-health-review.py --mode lite --output /tmp/baseline-health-review.json
```

Usa `full` para el modo FULL realmente desplegado. El recolector es de solo lectura y mantiene pendientes las comprobaciones manuales. Realiza una segunda observación después de al menos cinco minutos, revisa de forma privada los registros, Kuma, SSH, cortafuegos, almacenamiento y privilegios efectivos, y redacta después un resultado saneado revisado por una persona. Una comprobación no disponible no equivale a una superada. Todavía no se ha completado ningún ejercicio operativo real en este repositorio.
