# SeñaLink - Frontend

SeñaLink es una propuesta de sistema de comunicación inclusiva orientada a facilitar la interacción entre personas con discapacidad auditiva y el personal de atención del Hospital del Día de la Universidad Central del Ecuador (UCE), mediante el apoyo de la Lengua de Señas Ecuatoriana (LSEC).

Este repositorio contiene el desarrollo de la interfaz frontend del sistema.

## Tecnologías utilizadas

- React 19
- Vite
- JavaScript
- HTML5
- CSS3

## Funcionalidades implementadas

Actualmente, la interfaz cuenta con:

- Pantalla de bienvenida e inicio de sesión demostrativo.
- Interfaz de atención para el personal de recepción.
- Activación de cámara desde el navegador.
- Frases de atención rápida.
- Envío de mensajes personalizados.
- Visualización de mensajes para el paciente.
- Ventana independiente para mostrar los mensajes al paciente.
- Sincronización de mensajes entre las ventanas.
- Reproducción de mensajes mediante voz sintética.

## Requisitos

Para ejecutar el proyecto se necesita:

- Node.js.
- npm.
- Un navegador web actualizado.

## Instalación

1. Clonar el repositorio:

   ```bash
   git clone https://github.com/Andy17xdxd/Senalink-Sistema-LSEC.git
   ```

2. Ingresar a la carpeta del frontend:

   ```bash
   cd Senalink-Sistema-LSEC/frontend
   ```

3. Instalar las dependencias:

   ```bash
   npm install
   ```

## Ejecución en desarrollo

Iniciar el servidor local:

```bash
npm run dev
```

Vite mostrará la dirección local para abrir el sistema en el navegador.

## Otros comandos

Construir la versión de producción:

```bash
npm run build
```

Ejecutar la revisión de código:

```bash
npm run lint
```

Previsualizar la compilación:

```bash
npm run preview
```

## Estado actual del desarrollo

El frontend cuenta con una interfaz funcional y componentes de interacción demostrativos.

**Importante:** Algunas funcionalidades todavía no están conectadas con la lógica definitiva del sistema. El inicio de sesión es demostrativo, la cámara permite obtener vídeo pero no realiza reconocimiento automático de señas y las frases rápidas no generan traducciones reales a LSEC.

La integración con el procesamiento de lengua de señas y los servicios del backend queda pendiente de desarrollo.

## Proyecto académico

**Proyecto:** SeñaLink  
**Institución:** Universidad Central del Ecuador (UCE)  
**Área de aplicación:** Hospital del Día UCE  
**Módulo:** Frontend
