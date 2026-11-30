// CAR-08: dashboard interactivo (matrícula, geografía, asistencia, evaluaciones, programas, deserción).
import * as api from "../api.js";
import { pintarBarras } from "../graficas.js";
import { $, html, mostrarMensaje } from "../ui.js";

const mensaje = $("#mensaje");
const numero = (v) => v.toLocaleString("es-CO");
const pct = (v) => `${v.toLocaleString("es-CO", { maximumFractionDigits: 1 })} %`;

function filtros() {
  return { periodo_id: $("#f-periodo").value, programa_id: $("#f-programa").value };
}

function texto(id, valor) {
  $(`#${id}`).textContent = valor;
}

async function cargarGeografico() {
  const nivel = $("#f-nivel").value;
  const geo = await api.dashboard("geografico", { ...filtros(), nivel });
  texto("s-geografico", `${numero(geo.total)} estudiantes con matrícula vigente, por ${nivel}.`);
  pintarBarras("geografico", {
    etiquetas: geo.datos.map((d) => d.etiqueta),
    series: [{ nombre: "Estudiantes", datos: geo.datos.map((d) => d.valor) }],
    descripcion: `Estudiantes por ${nivel}`,
  });
}

async function cargar() {
  const f = filtros();
  const [matricula, asistencia, evaluaciones, programas, desercion] = await Promise.all(
    ["matricula", "asistencia", "evaluaciones", "programas", "desercion"].map((n) => api.dashboard(n, f))
  );

  // Indicadores principales
  texto("kpi-matricula", numero(matricula.total));
  texto("kpi-matricula-nota", `en ${matricula.por_programa.length} programas`);
  texto("kpi-asistencia", pct(asistencia.global));
  texto("kpi-asistencia-nota", `${numero(asistencia.registros)} registros de asistencia`);
  texto("kpi-ocupacion", pct(programas.global));
  texto("kpi-ocupacion-nota", `${numero(programas.inscritos)} de ${numero(programas.cupos)} cupos`);
  texto("kpi-desercion", pct(desercion.global));
  texto("kpi-desercion-nota", `${numero(desercion.retiradas)} retiros de ${numero(desercion.matriculas)} matrículas`);

  texto("s-matricula", "Matrículas vigentes (activas y finalizadas).");
  pintarBarras("matricula", {
    etiquetas: matricula.por_programa.map((d) => d.etiqueta),
    series: [{ nombre: "Matrículas", datos: matricula.por_programa.map((d) => d.valor) }],
    descripcion: "Matrículas vigentes por programa",
  });

  texto("s-ocupacion", "Inscritos activos frente a cupos libres en los grupos.");
  pintarBarras("ocupacion", {
    etiquetas: programas.datos.map((d) => d.etiqueta),
    series: [
      { nombre: "Inscritos", datos: programas.datos.map((d) => d.inscritos) },
      { nombre: "Cupos disponibles", datos: programas.datos.map((d) => d.disponibles) },
    ],
    apilada: true,
    descripcion: "Ocupación de cupos por programa: inscritos y cupos disponibles",
  });

  texto("s-asistencia", "Porcentaje de registros marcados como presente.");
  pintarBarras("asistencia", {
    etiquetas: asistencia.datos.map((d) => d.etiqueta),
    series: [{ nombre: "Asistencia", datos: asistencia.datos.map((d) => d.valor) }],
    porcentaje: true,
    maximo: 100,
    descripcion: "Porcentaje de asistencia por programa",
  });

  texto("s-desercion", "Matrículas retiradas sobre el total de matrículas (RN-08).");
  pintarBarras("desercion", {
    etiquetas: desercion.datos.map((d) => d.etiqueta),
    series: [{ nombre: "Deserción", datos: desercion.datos.map((d) => d.valor) }],
    porcentaje: true,
    descripcion: "Tasa de deserción por programa",
  });

  texto("s-evaluaciones", `${numero(evaluaciones.total)} evaluaciones registradas.`);
  pintarBarras("evaluaciones", {
    etiquetas: evaluaciones.datos.map((d) => d.etiqueta),
    series: [{ nombre: "Evaluaciones", datos: evaluaciones.datos.map((d) => d.valor) }],
    descripcion: "Número de evaluaciones por nivel de desempeño",
  });

  texto("s-periodos", "Todos los períodos (no depende del filtro de período).");
  pintarBarras("periodos", {
    etiquetas: matricula.por_periodo.map((d) => d.etiqueta),
    series: [{ nombre: "Matrículas", datos: matricula.por_periodo.map((d) => d.valor) }],
    horizontal: false,
    descripcion: "Matrículas vigentes por período",
  });

  await cargarGeografico();
}

async function iniciar() {
  const [periodos, programas] = await Promise.all([
    api.listarPeriodos({ limite: 100 }),
    api.listarProgramas({ limite: 100 }),
  ]);
  $("#f-periodo").insertAdjacentHTML(
    "beforeend",
    periodos.datos.map((p) => html`<option value="${p.id}">${p.nombre}${p.activo ? " (activo)" : ""}</option>`).join("")
  );
  $("#f-programa").insertAdjacentHTML(
    "beforeend",
    programas.datos.map((p) => html`<option value="${p.id}">${p.nombre}</option>`).join("")
  );
  const activo = periodos.datos.find((p) => p.activo);
  if (activo) $("#f-periodo").value = activo.id;

  const recargar = () => cargar().catch((e) => mostrarMensaje(mensaje, "error", e.message));
  $("#f-periodo").addEventListener("change", recargar);
  $("#f-programa").addEventListener("change", recargar);
  $("#f-nivel").addEventListener("change", () => cargarGeografico().catch((e) => mostrarMensaje(mensaje, "error", e.message)));
  await cargar();
}

iniciar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
