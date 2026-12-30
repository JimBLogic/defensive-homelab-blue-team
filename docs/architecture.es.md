# Arquitectura

[English](architecture.md) · [Español](architecture.es.md) · [Inicio](../README.es.md)

**Base defensiva preparada para despliegue · validación operativa en curso**

Esta página documenta las decisiones de preparación y diseño. No existe evidencia de funcionamiento real hasta que se ejecuta y revisa un ejercicio.

Este documento describe el laboratorio Defensive Homelab Blue Team sin revelar la red doméstica real. Los nombres, las direcciones, las rutas, los puertos y los valores de configuración se representan mediante marcadores.

## Diagrama de arquitectura saneado

```text
                         Internet
                            |
                    [Router / Cortafuegos]
                            |
                  sin paneles públicos
                            |
                       <LAN_SUBNET>
                  _________|_________
                 |                   |
      <ADMIN_WORKSTATION>       clientes aprobados
                 |
        <LOCAL_ONLY> o <VPN_ONLY>
                 |
          +-- <HOMELAB_HOST> ----------------------+
          |       Linux + Docker Engine            |
          |                                         |
          |  Red de monitorización                   |
          |  + Comprobaciones de disponibilidad     |
          |  + Métricas Prometheus                  |
          |  + Paneles Grafana                      |
          |                                         |
          |  Fuentes de visibilidad                 |
          |  + Métricas Node Exporter               |
          |  + métricas y reinicios de contenedores |
          |  + registros del equipo, SSH, Docker y  |
          |    copias de seguridad                  |
          |                                         |
          |  Servicios defensivos                   |
          |  + Seguridad DNS                        |
          |  + detección por registros si se valida |
          +-------------------|---------------------+
                              |
                 copias programadas y verificadas
                              |
                       <BACKUP_TARGET>
```

El diagrama es un diseño lógico, no una copia de las rutas, las redes Docker ni las reglas del cortafuegos en ejecución. De arriba abajo, representa Internet, el router/cortafuegos, la red local, los clientes aprobados y el puesto de administración, el equipo del laboratorio y el destino separado de copias de seguridad. Dentro del equipo Linux se distinguen la red de monitorización, las fuentes de visibilidad y los servicios defensivos opcionales.

## Componentes principales

| Componente | Función | Acceso esperado | Consideración defensiva |
| --- | --- | --- | --- |
| `<HOMELAB_HOST>` | Plataforma Linux y Docker | Administración `<LOCAL_ONLY>` o `<VPN_ONLY>` | Actualizar el equipo y exponer únicamente servicios revisados. |
| `<ADMIN_WORKSTATION>` | Sistema de mantenimiento y revisión aprobado | Solo vía administrativa | Proteger las credenciales y verificar el destino antes de conectar. |
| Monitorización de disponibilidad | Registra disponibilidad y fallos de comprobaciones | Panel `<LOCAL_ONLY>` | Definir cuándo un fallo se convierte en incidente. |
| Prometheus y exportadores | Recopilan métricas del equipo y de contenedores | Puntos de acceso de métricas no públicos | Limitar objetivos, etiquetas y conservación. |
| Grafana | Presenta paneles operativos | `<LOCAL_ONLY>` o `<VPN_ONLY>` | Sanear etiquetas y futuras capturas. |
| Seguridad DNS | Filtra y resume actividad DNS | Interfaz administrativa `<LOCAL_ONLY>` | Minimizar conservación y ocultar detalles de clientes y consultas. |
| Fuentes de registros | Aportan evidencia de SSH, equipo, Docker, detección y copias | Solo administradores | Proteger los registros y recopilar solo lo que tenga una finalidad. |
| `<BACKUP_TARGET>` | Guarda copias de recuperación separadas | Proceso de copia y administradores autorizados | Verificar integridad y probar restauraciones aisladas. |

## Límites de confianza

1. **De Internet al router/cortafuegos:** el tráfico de Internet no es de confianza. Ningún panel ni interfaz de administración debe cruzar directamente este límite.
2. **De la red de clientes a los servicios de monitorización:** estar en la red local no otorga confianza administrativa. Los paneles y puntos de acceso de métricas permanecen restringidos.
3. **Acceso administrativo:** `<ADMIN_WORKSTATION>` utiliza acceso `<LOCAL_ONLY>` o una vía autenticada `<VPN_ONLY>`.
4. **Del equipo a los contenedores:** los contenedores son cargas de trabajo no confiables con montajes, capacidades, puertos y acceso de red limitados.
5. **Plano de control de Docker:** el socket o la API de Docker puede conceder control sobre el equipo y no debe exponerse a la ligera a los contenedores de monitorización.
6. **Del almacenamiento primario a `<BACKUP_TARGET>`:** un límite separado de recuperación reduce el impacto de fallos de disco, borrados o compromisos de seguridad.

## Categorías de exposición

| Categoría | Uso previsto | Ejemplos |
| --- | --- | --- |
| `<LOCAL_ONLY>` | Acceso aprobado desde `<LAN_SUBNET>` | Interfaces de disponibilidad, Grafana, administración DNS y revisión. |
| `<VPN_ONLY>` | Administración remota tras autenticación VPN | SSH y paneles seleccionados si la revisión remota está justificada. |
| Sin exposición pública | Sin accesibilidad intencionada desde Internet | Socket/API Docker, puntos de acceso de exportadores, API Prometheus, registros internos y almacenamiento de copias. |

## Decisiones de diseño defensivo

- Seleccionar y documentar herramientas antes de instalarlas; no desplegar toda la lista de candidatas a la vez.
- Empezar por comprobaciones ligeras de disponibilidad y añadir métricas y paneles en fases medidas.
- Mantener todos los paneles administrativos solo en local o mediante VPN.
- Evitar el acceso al socket Docker siempre que sea posible; si una herramienta lo requiere, documentar el riesgo y utilizar el enfoque de solo lectura más restringido disponible.
- Sanear registros DNS, etiquetas de métricas, alertas e imágenes de paneles antes de publicar.
- Mantener los secretos, la configuración real y la evidencia de producción fuera del control de versiones.
- Considerar las comprobaciones de copias y las pruebas de restauración como resultados de monitorización.

## Supuestos de seguridad

- El router/cortafuegos se mantiene actualizado y su interfaz administrativa no está expuesta a Internet.
- El laboratorio es un entorno de aprendizaje con recursos limitados de Raspberry Pi, no una plataforma SOC de alta disponibilidad.
- Los clientes locales no son automáticamente de confianza y el acceso administrativo permanece restringido.
- La monitorización genera datos operativos sensibles que requieren control de acceso y límites de conservación.
- Las configuraciones reales se excluyen deliberadamente de este repositorio.

## Mejoras futuras

- [ ] Validar la arquitectura en un despliegue de primera fase cada vez.
- [ ] Documentar objetivos de recopilación saneados, responsabilidades de comprobación y decisiones de conservación de datos.
- [ ] Comprobar que los paneles y puntos de acceso de métricas no son accesibles desde redes no confiables.
- [ ] Añadir un diagrama saneado en `assets/diagrams/` una vez validado el diseño lógico.
- [ ] Reevaluar herramientas IDS o SIEM avanzadas en un laboratorio externo más adecuado.
