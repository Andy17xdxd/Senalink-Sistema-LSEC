# Señalink - Sistema Web de Comunicación Bidireccional en LSEC

**Universidad Central del Ecuador (UCE)** · Beneficiario: Hospital del Día - UCE · Metodología: Scrum (Semestre Oct 2026 – Feb 2027)

---

## Descripción del Proyecto

**Señalink** es un sistema web diseñado para mejorar la accesibilidad y eliminar las barreras de comunicación en los procesos de atención médica entre personas con discapacidad auditiva usuarias de la **Lengua de Señas Ecuatoriana (LSEC)** y el personal médico/administrativo del **Hospital del Día de la Universidad Central del Ecuador**.

| | |
| :--- | :--- |
| **Universidad** | Universidad Central del Ecuador (UCE) |
| **Beneficiario** | Hospital del Día - UCE |
| **Metodología de Desarrollo** | Scrum (Semestre Oct 2026 – Feb 2027) |

## Características Principales

- **Traducción LSEC a Texto/Voz:** Reconocimiento visual en tiempo real de señas médicas en LSEC mediante visión artificial y presentación en texto/voz para el personal de salud.
- **Traducción Voz a Presentación Visual:** Procesamiento de voz (*Speech-to-Text*) del médico convertido a texto claro, pictogramas y apoyo visual para el paciente.
- **Gestión de Consultas:** Frases médicas frecuentes para agilizar procesos de triaje, admisión y atención general.

## Estructura del Repositorio

```text
Senalink-Sistema-LSEC/
├── docs/          # Documentación oficial (SRS, Diagramas UML, Actas Scrum)
├── frontend/      # Interfaz web accesible y captura de video/audio
├── backend/       # Servidor de aplicaciones, APIs REST y modelos de IA (LSEC/Voz)
└── database/      # Scripts SQL, modelo entidad-relación y diccionarios de datos
```

## Equipo de Desarrollo (Roles y Módulos)

| Integrante | Rol / Módulo Principal | Rama de Trabajo |
| :--- | :--- | :--- |
| **Andres** | Backend, APIs, Servidor de Aplicaciones y Modelos IA | `backend` |
| **Daniela** | Frontend, Diseño UI/UX Accesible y Captura Multimedia | `frontend` |
| **Jonathan** | Arquitectura de Base de Datos y Gestión de Datos | `database` |

## Planificación Scrum (Cronograma)

El proyecto se gestiona mediante **8 Sprints de 2 semanas**:

| Sprint | Periodo | Objetivo | Estado |
| :---: | :--- | :--- | :--- |
| **1** | 12 Oct – 25 Oct 2026 | Levantamiento de requisitos y documento SRS | Completado |
| **2** | 26 Oct – 08 Nov 2026 | Diagramas de Casos de Uso y Diagrama Funcional | Completado |
| **3** | 09 Nov – 22 Nov 2026 | Diagramas de Secuencia y arquitectura base | En curso |
| **4** | 23 Nov – 06 Dic 2026 | Desarrollo núcleo (BD, APIs base y vistas principales) | Pendiente |
| **5** | 07 Dic – 20 Dic 2026 | Módulo de reconocimiento de señas (LSEC → Texto) | Pendiente |
| **6** | 21 Dic – 03 Ene 2027 | Procesamiento de voz y respuesta visual (Voz → Visual) | Pendiente |
| **7** | 04 Ene – 17 Ene 2027 | Integración bidireccional en tiempo real y flujo médico | Pendiente |
| **8** | 18 Ene – 31 Ene 2027 | Pruebas de usabilidad, precisión y despliegue final | Pendiente |
