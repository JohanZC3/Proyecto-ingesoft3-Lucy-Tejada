// CAR-08: dashboard interactivo (matrícula, geografía, asistencia, evaluaciones, programas, deserción).
import * as api from "../api.js";
import { escucharActualizacionesDashboard } from "../api.js";
import { actualizarBarras } from "../graficas.js";
import { $, html, mostrarMensaje, textoError } from "../ui.js";

const mensajeInicio = $("#mensaje");
const mensaje = $("#mensaje-dashboard");
const cargaInicial = $("#carga-inicial");
const numero = (v) => v.toLocaleString("es-CO");
const pct = (v) => `${v.toLocaleString("es-CO", { maximumFractionDigits: 1 })} %`;
const INTERVALO_ACTUALIZACION = 5000;
const firmas = new Map();
let actualizando = false;
let actualizacionPendiente = false;
let versionActualizacion = 0;
let temporizador = null;
let controladorActualizacion = null;
let ultimoError = null;
let cargaInicialPendiente = true;

function filtros() {
  return { periodo_id: $("#f-periodo").value, programa_id: $("#f-programa").value };
}

function texto(id, valor) {
  const elemento = $(`#${id}`);
  if (elemento.textContent !== valor) elemento.textContent = valor;
}

function normalizar(valor) {
  if (Array.isArray(valor)) return valor.map(normalizar);
  if (valor && typeof valor === "object") {
    return Object.fromEntries(Object.keys(valor).sort().map((clave) => [clave, normalizar(valor[clave])]));
  }
  return valor;
}

function actualizarSiCambio(clave, datos, pintar) {
  const firma = JSON.stringify(normalizar(datos));
  if (firmas.get(clave) === firma) return;
  pintar();
  firmas.set(clave, firma);
}

function filasGrafica(filas, campos = ["valor"]) {
  return filas.map((fila) => ({
    etiqueta: fila.etiqueta,
    ...Object.fromEntries(campos.map((campo) => [campo, fila[campo]])),
  }));
}

function mostrarErrorDashboard(textoErrorActual) {
  mensaje.hidden = false;
  mensaje.className = "alert alert-warning mb-3";
  mensaje.setAttribute("role", "status");
  mensaje.textContent = textoErrorActual;
}

function limpiarErrorDashboard() {
  mensaje.hidden = true;
  mensaje.textContent = "";
}

function finalizarCargaInicial() {
  if (!cargaInicialPendiente) return;
  cargaInicial.hidden = true;
  cargaInicialPendiente = false;
}

function pintarTablero(datos, nivel) {
  const { matricula, asistencia, evaluaciones, programas, desercion, geografico } = datos;

  actualizarSiCambio("matricula-indicadores", {
    total: matricula.total,
    programas: matricula.por_programa.length,
  }, () => {
    texto("kpi-matricula", numero(matricula.total));
    texto("kpi-matricula-nota", `en ${matricula.por_programa.length} programas`);
    texto("s-matricula", "Matrículas vigentes (activas y finalizadas).");
  });
  actualizarSiCambio("matricula-grafica", filasGrafica(matricula.por_programa), () => {
    actualizarBarras("matricula", {
      etiquetas: matricula.por_programa.map((d) => d.etiqueta),
      series: [{ nombre: "Matrículas", datos: matricula.por_programa.map((d) => d.valor) }],
      descripcion: "Matrículas vigentes por programa",
    });
  });
  actualizarSiCambio("periodos-grafica", filasGrafica(matricula.por_periodo), () => {
    actualizarBarras("periodos", {
      etiquetas: matricula.por_periodo.map((d) => d.etiqueta),
      series: [{ nombre: "Matrículas", datos: matricula.por_periodo.map((d) => d.valor) }],
      horizontal: false,
      descripcion: "Matrículas vigentes por período",
    });
  });
  actualizarSiCambio("asistencia-indicadores", {
    global: asistencia.global,
    registros: asistencia.registros,
  }, () => {
    texto("kpi-asistencia", pct(asistencia.global));
    texto("kpi-asistencia-nota", `${numero(asistencia.registros)} registros de asistencia`);
    texto("s-asistencia", "Porcentaje de registros marcados como presente.");
  });
  actualizarSiCambio("asistencia-grafica", filasGrafica(asistencia.datos), () => {
    actualizarBarras("asistencia", {
      etiquetas: asistencia.datos.map((d) => d.etiqueta),
      series: [{ nombre: "Asistencia", datos: asistencia.datos.map((d) => d.valor) }],
      porcentaje: true,
      maximo: 100,
      descripcion: "Porcentaje de asistencia por programa",
    });
  });
  actualizarSiCambio("ocupacion-indicadores", {
    global: programas.global,
    inscritos: programas.inscritos,
    cupos: programas.cupos,
  }, () => {
    texto("kpi-ocupacion", pct(programas.global));
    texto("kpi-ocupacion-nota", `${numero(programas.inscritos)} de ${numero(programas.cupos)} cupos`);
    texto("s-ocupacion", "Inscritos activos frente a cupos libres en los grupos.");
  });
  actualizarSiCambio("ocupacion-grafica", filasGrafica(programas.datos, ["inscritos", "disponibles"]), () => {
    actualizarBarras("ocupacion", {
      etiquetas: programas.datos.map((d) => d.etiqueta),
      series: [
        { nombre: "Inscritos", datos: programas.datos.map((d) => d.inscritos) },
        { nombre: "Cupos disponibles", datos: programas.datos.map((d) => d.disponibles) },
      ],
      apilada: true,
      descripcion: "Ocupación de cupos por programa: inscritos y cupos disponibles",
    });
  });
  actualizarSiCambio("desercion-indicadores", {
    global: desercion.global,
    retiradas: desercion.retiradas,
    matriculas: desercion.matriculas,
  }, () => {
    texto("kpi-desercion", pct(desercion.global));
    texto("kpi-desercion-nota", `${numero(desercion.retiradas)} retiros de ${numero(desercion.matriculas)} matrículas`);
    texto("s-desercion", "Matrículas retiradas sobre el total de matrículas (RN-08).");
  });
  actualizarSiCambio("desercion-grafica", filasGrafica(desercion.datos), () => {
    actualizarBarras("desercion", {
      etiquetas: desercion.datos.map((d) => d.etiqueta),
      series: [{ nombre: "Deserción", datos: desercion.datos.map((d) => d.valor) }],
      porcentaje: true,
      descripcion: "Tasa de deserción por programa",
    });
  });
  actualizarSiCambio("evaluaciones-indicadores", evaluaciones.total, () => {
    texto("s-evaluaciones", `${numero(evaluaciones.total)} evaluaciones registradas.`);
  });
  actualizarSiCambio("evaluaciones-grafica", filasGrafica(evaluaciones.datos), () => {
    actualizarBarras("evaluaciones", {
      etiquetas: evaluaciones.datos.map((d) => d.etiqueta),
      series: [{ nombre: "Evaluaciones", datos: evaluaciones.datos.map((d) => d.valor) }],
      descripcion: "Número de evaluaciones por nivel de desempeño",
    });
  });
  actualizarSiCambio("geografico-indicadores", { total: geografico.total, nivel }, () => {
    texto("s-geografico", `${numero(geografico.total)} estudiantes con matrícula vigente, por ${nivel}.`);
  });
  actualizarSiCambio("geografico-grafica", {
    nivel,
    datos: filasGrafica(geografico.datos),
  }, () => {
    actualizarBarras("geografico", {
      etiquetas: geografico.datos.map((d) => d.etiqueta),
      series: [{ nombre: "Estudiantes", datos: geografico.datos.map((d) => d.valor) }],
      descripcion: `Estudiantes por ${nivel}`,
    });
  });
}

async function obtenerTablero(signal) {
  const f = filtros();
  const nivel = $("#f-nivel").value;
  const [matricula, asistencia, evaluaciones, programas, desercion, geografico] = await Promise.all(
    [
      api.dashboard("matricula", f, signal),
      api.dashboard("asistencia", f, signal),
      api.dashboard("evaluaciones", f, signal),
      api.dashboard("programas", f, signal),
      api.dashboard("desercion", f, signal),
      api.dashboard("geografico", { ...f, nivel }, signal),
    ]
  );
  return { datos: { matricula, asistencia, evaluaciones, programas, desercion, geografico }, nivel };
}

function programarActualizacion() {
  if (!document.hidden && temporizador === null) {
    temporizador = window.setTimeout(() => {
      temporizador = null;
      void cargar();
    }, INTERVALO_ACTUALIZACION);
  }
}

async function cargar() {
  if (document.hidden) return;
  if (actualizando) {
    actualizacionPendiente = true;
    return;
  }
  actualizando = true;
  const version = versionActualizacion;
  const controlador = new AbortController();
  controladorActualizacion = controlador;
  const timeout = window.setTimeout(() => controlador.abort(), 15000);
  programarActualizacion();
  try {
    const { datos, nivel } = await obtenerTablero(controlador.signal);
    if (version === versionActualizacion && !document.hidden) {
      pintarTablero(datos, nivel);
      finalizarCargaInicial();
      if (ultimoError !== null) limpiarErrorDashboard();
      ultimoError = null;
    } else {
      actualizacionPendiente = !document.hidden;
    }
  } catch (error) {
    controlador.abort();
    if (version === versionActualizacion && !document.hidden) {
      const mensajeError = error.name === "AbortError"
        ? "La actualización excedió el límite de 15 segundos."
        : textoError(error);
      if (ultimoError !== mensajeError) {
        mostrarErrorDashboard(mensajeError);
        ultimoError = mensajeError;
      }
      finalizarCargaInicial();
    }
  } finally {
    window.clearTimeout(timeout);
    controladorActualizacion = null;
    actualizando = false;
    if (document.hidden) return;
    if (actualizacionPendiente) {
      actualizacionPendiente = false;
      void cargar();
    }
  }
}

function solicitarActualizacion() {
  versionActualizacion += 1;
  if (temporizador !== null) {
    window.clearTimeout(temporizador);
    temporizador = null;
  }
  if (!document.hidden) void cargar();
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

  $("#f-periodo").addEventListener("change", solicitarActualizacion);
  $("#f-programa").addEventListener("change", solicitarActualizacion);
  $("#f-nivel").addEventListener("change", solicitarActualizacion);
  escucharActualizacionesDashboard("academico", solicitarActualizacion);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      versionActualizacion += 1;
      actualizacionPendiente = false;
      controladorActualizacion?.abort();
      if (temporizador !== null) {
        window.clearTimeout(temporizador);
        temporizador = null;
      }
    } else {
      solicitarActualizacion();
    }
  });
  await cargar();
}

iniciar().catch((error) => {
  finalizarCargaInicial();
  mostrarMensaje(mensajeInicio, "error", textoError(error));
});
