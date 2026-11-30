# Curso de Arquitectura de Software

#### Universidad Tecnológica de Pereira

## Plataforma de Gestión—Centro Cultural Lucy Tejada

### Módulo secundario: Biblioteca

### Documento de Visión y Alcance

### Johan Camilo Zuluaga

### Juan José Ruiz Mellizo

### Dayana Ríos Cortes

Versión 1.0 Documento de Visión y Alcance—V1.0 Centro Cultural Lucy Tejada—Módulo de Biblioteca2

1. Introducción

El presente documento describe la visión y el alcance de la Plataforma de Gestión del Centro Cultural Lucy Tejada. Permite establecer un acuerdo inicial con los involucrados acerca del desarrollo que se va a realizar, cubriendo tanto la funcionalidad principal de la plataforma (gestión de estudiantes, programas formativos, educadores y área administrativa) como el módulo secundario asignado a este grupo: la Biblioteca Pública Ramón Correa Mejía.

El contenido del documento es el siguiente: ●1. Introducción ●2. Contexto de negocio: 2.1 Antecedentes, 2.2 Frase del problema, 2.3 Objetivos de negocio ●3. Visión de la solución: 3.1 Frase de visión, 3.2 Características del sistema ●4. Alcance y limitaciones: 4.1 Alcance ●5. Contexto del sistema: 5.1 Resumen de involucrados, 5.2 Diagrama de contexto, 5.3 Entorno de operación ●6. Información adicional

2. Contexto de negocio

2.1 Antecedentes El Centro Cultural Lucy Tejada es la principal sede administrativa encargada de promover y gestionar la actividad cultural en Pereira, Colombia, fomentando el acceso a la formación artística en áreas como danza, música, teatro y artes plásticas. Dentro desu estructura opera la Biblioteca Pública Ramón Correa Mejía, cuya labor consiste en facilitar el acceso libre e inclusivo al conocimiento, la información y la recreación lectoescritora a través de un centro de recursos de aprendizaje, atendiendo además apoblación en condición de discapacidad mediante la sala Conectando Sentidos.

Actualmente, tanto la gestión académica general del Centro como los procesos de la Biblioteca (atención de usuarios, préstamo de material, promoción de lectura, actividades culturales y conservación del patrimonio bibliográfico) se apoyan en registros dispersos, formatos físicos y en la plataforma de la Alcaldía de Pereira para la inscripción de estudiantes, lo que limita la autonomía del Centro y dificulta el seguimiento unificado de la información.

2.2 Frase del problema El Centro Cultural Lucy Tejada no cuenta con una plataforma propia para la gestión académica, administrativa y bibliotecaria. Esto genera dependencia de sistemas externos, dificulta la trazabilidad de la información, impide la generación oportuna de reportes y estadísticas, y obliga a la Biblioteca a documentar sus procedimientos (atención, préstamo, promoción de lectura, gestión documental) de forma manual, limitando la calidad del servicio y el aprovechamiento de los datos para la toma de decisiones.

2.3 Objetivos de negocio IDDescripción del objetivo de negocio ON-1 Contar con una plataforma propia de gestión académica y administrativa que reduzca la dependencia de la plataforma de la Alcaldía de Pereira.

Documento de Visión y Alcance—V1.0 Centro Cultural Lucy Tejada—Módulo de Biblioteca3 IDDescripción del objetivo de negocio ON-2 Centralizar y automatizar el registro, seguimiento y evaluación de estudiantes, educadores y programas formativos.

ON-3Facilitar el acceso a la información en tiempo real mediante reportes filtrables y dashboards interactivos. ON-4 Digitalizar y estandarizar los procesos administrativos de la Biblioteca Pública Ramón Correa Mejía (atención de usuarios, préstamo de material, promoción de lectura y escritura, actividades culturales y conservación del patrimonio bibliográfico), conformeal manual de procedimientos vigente.

ON-5 Cumplir con la normatividad colombiana vigente de protección de datos personales y con los estándares de accesibilidad web.

3. Visión de la solución

3.1 Frase de visión La Plataforma de Gestión del Centro Cultural Lucy Tejada será un sistema web integral que permitirá administrar de forma centralizada a estudiantes, educadores y programas formativos, ofreciendo reportes y dashboardsen tiempo real al personal administrativo. Como parte de su alcance, incorporará un módulo de Biblioteca que digitalizará los procesos de atención al usuario, préstamo de material bibliográfico, promoción de lectura y escritura, y gestión del patrimonio documental de la Biblioteca Pública Ramón Correa Mejía, unificando la experiencia bajo una misma plataforma.

3.2 Características del sistema Funcionalidad principal (gestión académica y administrativa):

IDDescripciónObjetivo asociado CAR-01 El sistema debe permitir el registro y actualización de datos personales de estudiantes.

ON-2 CAR-02 El sistema debe permitir la inscripción en línea a programas formativos, validando la disponibilidad de cupos.

ON-2 CAR-03 El sistema debe generar credenciales de acceso y solicitar el cambio de clave temporal en el primer ingreso.

ON-2 CAR-04 El sistema debe permitir a los estudiantes consultar matrícula, docente, grupo, salón, horario y progreso académico.

ON-2 CAR-05 El sistema debe permitir a los educadores registrar y gestionar la asistencia de sus estudiantes.

ON-2 CAR-06 El sistema debe permitir a los educadores registrar una evaluación cualitativa del desempeño de cada estudiante.

ON-2 CAR-07 El sistema debe generar reportes filtrables y exportables en Excel y PDF para el personal administrativo.

ON-3 CAR-08 El sistema debe ofrecer dashboards interactivos (matrícula, distribución geográfica, asistencia, evaluaciones, programas y deserción).

ON-3 CAR-09 El sistema debe soportar autenticación segura basada en roles (estudiante, educador, administrador).

ON-5 CAR-10 El sistema debe registrar en auditoría los inicios de sesión y las modificaciones de información, con usuario, fecha y hora.

ON-5 CAR-11 El sistema debe soportar al menos 200 usuarios concurrentes con tiempos de respuesta inferiores a 4 segundos.

ON-1 CAR-12 El sistema debe tener diseño responsivo, compatible con los navegadores y dispositivos móviles más utilizados.

ON-1 Módulo secundario—Biblioteca:

Documento de Visión y Alcance—V1.0 Centro Cultural Lucy Tejada—Módulo de Biblioteca4 IDDescripciónObjetivo asociado CAR-13 El sistema debe permitir el registro y atención de usuarios de la biblioteca, incluyendo la atención especializada de la sala Conectando Sentidos para personas en condición de discapacidad.

ON-4 CAR-14 El sistema debe permitir la consulta en línea del catálogo bibliográfico y el servicio de referencia.

ON-4 CAR-15 El sistema debe permitir registrar el préstamo y la devolución de material bibliográfico, así como su disponibilidad.

ON-4 CAR-16 El sistema debe permitir la inscripción a talleres y actividades de promoción de lectura y escritura, y de la sala infantil.

ON-4 CAR-17 El sistema debe permitir registrar la asistencia a actividades culturales y de extensión bibliotecaria realizadas fuera de las instalaciones.

ON-4 CAR-18 El sistema debe permitir gestionar el inventario bibliográfico: ingreso, clasificación, descarte y registro de donaciones.

ON-4 CAR-19 El sistema debe permitir aplicar y tabular encuestas de satisfacción, y generar informes de gestión de la biblioteca.

ON-4, ON-3

4. Alcance y limitaciones

4.1 Alcance N.º de releaseTema principalID de características a incluir 1.0Núcleo de gestión académica y administrativaCAR-01 a CAR-06, CAR-09 2.0Reportes, dashboards, seguridad y desempeñoCAR-07, CAR-08, CAR-10, CAR-11, CAR-12 3.0Módulo de BibliotecaCAR-13 a CAR-19 Quedan fuera del alcance de este proyecto la migración automática de datos históricos de la plataforma de la Alcaldía de Pereira, el desarrollo de una aplicación móvil nativa (se contempla únicamente diseño web responsivo) y la implementación de un sistemade catalogación bibliográfica equivalente a soluciones especializadas como Koha; el módulo de Biblioteca cubre únicamente los procesos operativos descritos en las características CAR-13 a CAR-19.

5. Contexto del sistema

5.1 Resumen de involucrados Nombre / rolDescripciónResponsabilidades Dirección del Centro Cultural Lucy Tejada Autoridad administrativa del Centro Aprobar la visión, priorizar necesidades y aprobar las entregas del proyecto Jefe de la Biblioteca Pública Ramón Correa Mejía Responsable del módulo de Biblioteca Proporcionar y validar los requerimientos y procedimientos del módulo de biblioteca; validar prototipos Representante de educadores Personal docente del Centro Validar las funcionalidades de gestión de clases, asistencia y evaluación Representante de estudiantes Usuarios del portal académico Validar la experiencia de consulta de matrícula, horarios y progreso Personal administrativoEquipo de gestión y reportes Aportar los procesos actuales y validar reportes y dashboards Equipo de desarrollo Estudiantes del curso de Arquitectura de Software Analizar, diseñar y construir la plataforma y el módulo de biblioteca Documento de Visión y Alcance—V1.0 Centro Cultural Lucy Tejada—Módulo de Biblioteca5 5.2 Diagrama de contexto El diagrama siguiente muestra el contexto de la plataforma, las entidades externas y los flujos de información, incluyendo el módulo de biblioteca.

5.3 Entorno de operación El sistema será usado desde navegadores web y deberá soportar, como mínimo:

●Google Chrome, Mozilla Firefox, Microsoft Edge y Safari (versiones vigentes). ●Sistemas operativos: Windows, macOS, Linux, iOS y Android, mediante diseño web responsivo.

El sistema deberá permitir la exportación de reportes en formatos Excel (.xlsx), PDF y CSV. El hosting deberá contar con certificados SSL/TLS válidos y un entorno de pre-producción (staging) para pruebas previas a la puesta en producción.

6. Información adicional

Los criterios de aceptación del proyecto incluyen: ●Plataforma instalada y en funcionamiento en el Centro Cultural Lucy Tejada, incluyendo el módulo de Biblioteca.

●Protocolo de pruebas de aceptación aprobado al 100 %, con casos de prueba específicos para el módulo de biblioteca.

●Manual técnico, manual de usuario y manual de administración entregados. ●Código fuente entregado bajo control de versiones (Git).