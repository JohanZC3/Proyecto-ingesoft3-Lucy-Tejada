// CAR-19: informe de gestión (exportable) e indicadores de la biblioteca (CAR-08).
import {
  dashboardBiblioteca,
  informeGestion,
  urlExportarInforme,
} from "../api_biblioteca.js";
import { escucharActualizacionesDashboard } from "../api.js";
import { actualizarBarras } from "../graficas.js";
import { $, crudo, fechaTexto, html, mostrarMensaje, textoError } from "../ui.js";

const mensajeDashboard = $("#mensaje-dashboard");
const mensajeInforme = $("#mensaje-informe");
const cargaInicial = $("#carga-inicial");
const numero = (v) => Number(v).toLocaleString("es-CO");
const INTERVALO_ACTUALIZACION = 5000;
const firmas = new Map();
let actualizando = false;
let actualizacionPendiente = false;
let versionActualizacion = 0;
let temporizador = null;
let controladorActualizacion = null;
let ultimoError = null;
let cargaInicialPendiente = true;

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

function filasGrafica(filas) {
  return filas.map(({ etiqueta, valor }) => ({ etiqueta, valor }));
}

function mostrarErrorDashboard(mensaje) {
  mensajeDashboard.hidden = false;
  mensajeDashboard.className = "alert alert-warning mb-3";
  mensajeDashboard.setAttribute("role", "status");
  mensajeDashboard.textContent = mensaje;
}

function limpiarErrorDashboard() {
  mensajeDashboard.hidden = true;
  mensajeDashboard.textContent = "";
}

function finalizarCargaInicial() {
  if (!cargaInicialPendiente) return;
  cargaInicial.hidden = true;
  cargaInicialPendiente = false;
}

function pintarTablero(d) {
  const atenciones = d.atenciones_por_tipo.reduce((s, x) => s + x.valor, 0);
  actualizarSiCambio("prestamos-indicadores", {
    activos: d.prestamos_activos,
    vencidos: d.prestamos_vencidos,
  }, () => {
    $("#kpi-activos").textContent = numero(d.prestamos_activos);
    $("#kpi-vencidos").textContent = `${numero(d.prestamos_vencidos)} vencido(s)`;
  });
  actualizarSiCambio("inventario-indicadores", {
    disponibles: d.ejemplares_disponibles,
    ejemplares: d.ejemplares,
  }, () => {
    $("#kpi-disponibles").textContent = numero(d.ejemplares_disponibles);
    $("#kpi-ejemplares").textContent = `de ${numero(d.ejemplares)} ejemplares en inventario`;
  });
  actualizarSiCambio("lectores-indicadores", d.lectores_activos, () => {
    $("#kpi-lectores").textContent = numero(d.lectores_activos);
  });
  actualizarSiCambio("atenciones-indicadores", atenciones, () => {
    $("#kpi-atenciones").textContent = numero(atenciones);
  });

  const serie = (lista, nombre) => ({
    etiquetas: lista.map((x) => x.etiqueta),
    series: [{ nombre, datos: lista.map((x) => x.valor) }],
  });
  actualizarSiCambio("prestamos-mes-grafica", filasGrafica(d.prestamos_por_mes), () => {
    $("#s-mes").textContent = "Últimos 6 meses.";
    actualizarBarras("mes", { ...serie(d.prestamos_por_mes, "Préstamos"), horizontal: false, descripcion: "Préstamos por mes" });
  });
  actualizarSiCambio("prestamos-categoria-grafica", filasGrafica(d.prestamos_por_categoria), () => {
    actualizarBarras("categoria", { ...serie(d.prestamos_por_categoria, "Préstamos"), descripcion: "Préstamos por categoría de material" });
  });
  actualizarSiCambio("actividades-grafica", filasGrafica(d.asistentes_por_tipo), () => {
    actualizarBarras("actividades", { ...serie(d.asistentes_por_tipo, "Asistentes"), descripcion: "Asistentes por tipo de actividad" });
  });
  actualizarSiCambio("atenciones-grafica", filasGrafica(d.atenciones_por_tipo), () => {
    actualizarBarras("atenciones", { ...serie(d.atenciones_por_tipo, "Atenciones"), descripcion: "Atenciones en sala por tipo" });
  });
}

function programarActualizacion() {
  if (!document.hidden && temporizador === null) {
    temporizador = window.setTimeout(() => {
      temporizador = null;
      void actualizarTablero();
    }, INTERVALO_ACTUALIZACION);
  }
}

async function actualizarTablero() {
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
    const datos = await dashboardBiblioteca(controlador.signal);
    if (version === versionActualizacion && !document.hidden) {
      pintarTablero(datos);
      finalizarCargaInicial();
      if (ultimoError !== null) limpiarErrorDashboard();
      ultimoError = null;
    } else {
      actualizacionPendiente = !document.hidden;
    }
  } catch (error) {
    controlador.abort();
    if (version === versionActualizacion && !document.hidden) {
      const mensajeError =
        error.name === "AbortError"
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
      void actualizarTablero();
    }
  }
}

function solicitarActualizacion() {
  versionActualizacion += 1;
  if (temporizador !== null) {
    window.clearTimeout(temporizador);
    temporizador = null;
  }
  if (!document.hidden) void actualizarTablero();
}

function celda(valor, tipo) {
  if (valor === null || valor === undefined) return "—";
  if (tipo === "fecha") return fechaTexto(String(valor));
  if (tipo === "numero") return numero(valor);
  return String(valor);
}

async function generarInforme() {
  const desde = $("#desde").value;
  const hasta = $("#hasta").value;
  const informe = await informeGestion({ desde, hasta });
  $("#desde").value = informe.desde;
  $("#hasta").value = informe.hasta;
  for (const formato of ["pdf", "xlsx", "csv"]) $(`#exp-${formato}`).href = urlExportarInforme(formato, informe.desde, informe.hasta);
  $("#informe").innerHTML = informe.secciones
    .map(
      (s) => html`<h3 class="h6 mt-3">${s.titulo}</h3>
      <div class="table-responsive"><table class="table table-sm">
        <caption class="visually-hidden">${s.titulo}</caption>
        <thead><tr>${crudo(s.columnas.map((c) => html`<th scope="col" class="${c.tipo === "numero" ? "text-end" : ""}">${c.titulo}</th>`).join(""))}</tr></thead>
        <tbody>${crudo(
          s.filas.length
            ? s.filas
                .map((f) => html`<tr>${crudo(s.columnas.map((c) => html`<td class="${c.tipo === "numero" ? "text-end" : ""}">${celda(f[c.clave], c.tipo)}</td>`).join(""))}</tr>`)
                .join("")
            : html`<tr><td colspan="${s.columnas.length}">Sin registros en el período.</td></tr>`
        )}</tbody></table></div>`
    )
    .join("");
}

$("#form-informe").addEventListener("submit", (evento) => {
  evento.preventDefault();
  generarInforme().catch((error) => mostrarMensaje(mensajeInforme, "error", textoError(error)));
});

escucharActualizacionesDashboard("biblioteca", solicitarActualizacion);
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
void actualizarTablero();
generarInforme().catch((error) => mostrarMensaje(mensajeInforme, "error", textoError(error)));
