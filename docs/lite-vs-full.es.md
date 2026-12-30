# LITE frente a FULL

[English](lite-vs-full.md) · [Español](lite-vs-full.es.md) · [Inicio](../README.es.md)

| Modo | Equipo previsto | Comando Compose | Servicios |
| --- | --- | --- | --- |
| LITE | Raspberry Pi 4 con unos 4 GB de RAM | `docker compose --env-file .env -f compose.yaml -f compose.lite.yaml up -d` | Uptime Kuma, Prometheus, Node Exporter, Grafana OSS |
| FULL | Raspberry Pi 4 con unos 8 GB de RAM y SSD | `docker compose --env-file .env -f compose.yaml -f compose.full.yaml up -d` | Los mismos cuatro servicios principales con límites superiores; perfiles opcionales aún desactivados |

Los límites de recursos son medidas de protección conservadoras, no garantías de rendimiento. LITE mantiene desactivada la telemetría opcional de contenedores y DNS. Los perfiles FULL opcionales incrementan la carga de E/S y de memoria, por lo que conviene medir el uso real con `docker stats`, `free -h`, `df -h` y las herramientas de temperatura de Raspberry Pi.

La conservación de Prometheus está configurada por defecto a `7d` en `.env.example`; aumentarla requiere más disco. Los registros JSON de Docker rotan a 10 MiB con tres archivos por servicio. Desactiva los añadidos FULL si el equipo muestra uso sostenido de memoria de intercambio (swap), temperatura alta, presión de almacenamiento o reinicios repetidos de contenedores.

Activa `--profile containers` o `--profile dns` únicamente después de la revisión específica de [excepciones de ejecución (EN)](../security/runtime-exceptions.md) y de la [guía de despliegue](../deploy/README.es.md). cAdvisor no es necesario para el ejercicio 001. Los cambios de código o perfil no prueban que se hayan detenido contenedores antiguos. Ninguno de los modos dispone aún de evidencia de validación en ejecución.
