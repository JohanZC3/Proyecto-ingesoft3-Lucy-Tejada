// CAR-07: reportes filtrables, en pantalla y exportables a Excel, PDF y CSV con los mismos filtros.
import * as api from "../api.js";
import { $, $$, crudo, fechaTexto, html, mostrarMensaje, pintarPaginador, textoError } from "../ui.js";

const mensaje = $("#mensaje");
const FILTROS = ["periodo_id", "programa_id", "grupo_id", "educador_id", "estado"];
let catalogo = {};
let pagina = 1;

const ETIQUETAS_RESUMEN = {
  matriculas: "Matrículas",
  registros_asistencia: "Registros de asistencia",
  porcentaje_global: "Porcentaje global",
  total_evaluaciones: "Evaluaciones",
  cupos: "Cupos",
  inscritos: "Inscritos",
  retiradas: "Retiradas",
  tasa_global: "Deserción global",
};

function celda(valor, tipo) {
  if (valor === null || valor === undefined) return "—";
  if (tipo === "porcentaje") return `${Number(valor).toLocaleString("es-CO", { maximumFractionDigits: 1 })} %`;
  if (tipo === "fecha") return fechaTexto(String(valor));
  if (tipo === "numero") return Number(valor).toLocaleString("es-CO");
  return String(valor).replaceAll("_", " ");
}

function filtrosActuales() {
  const tipo = $("#f-tipo").value;
  const admitidos = catalogo[tipo].filtros_admitidos;
  return Object.fromEntries(FILTROS.filter((f) => admitidos.includes(f)).map((f) => [f, $(`#f-${f}`).value]));
}

function ajustarFiltros() {
  const r = catalogo[$("#f-tipo").value];
  for (const bloque of $$("[data-filtro]")) bloque.hidden = !r.filtros_admitidos.includes(bloque.dataset.filtro);
  $("#etiqueta-estado").textContent = $("#f-tipo").value === "evaluaciones" ? "Nivel" : "Estado";
  $("#f-estado").innerHTML =
    `<option value="">Todos</option>` + r.estados.map((e) => html`<option value="${e}">${e.replaceAll("_", " ")}</option>`).join("");
}

function actualizarEnlaces() {
  const tipo = $("#f-tipo").value;
  for (const formato of ["xlsx", "pdf", "csv"]) {
    $(`#exportar-${formato}`).href = api.urlExportarReporte(tipo, filtrosActuales(), formato);
  }
}

async function consultar() {
  const tipo = $("#f-tipo").value;
  const r = await api.consultarReporte(tipo, { ...filtrosActuales(), pagina, limite: 25 });
  $("#titulo-reporte").textContent = r.titulo;
  $("#caption-reporte").textContent = r.titulo;
  $("#descripcion-reporte").textContent = r.descripcion;
  $("#encabezado").innerHTML = html`<tr>${crudo(
    r.columnas.map((c) => html`<th scope="col" class="${c.tipo === "texto" || c.tipo === "fecha" ? "" : "text-end"}">${c.titulo}</th>`).join("")
  )}</tr>`;
  $("#cuerpo").innerHTML = r.datos.length
    ? r.datos
        .map(
          (fila) => html`<tr>${crudo(
            r.columnas
              .map((c) => html`<td class="${c.tipo === "texto" || c.tipo === "fecha" ? "" : "text-end"}">${celda(fila[c.clave], c.tipo)}</td>`)
              .join("")
          )}</tr>`
        )
        .join("")
    : html`<tr><td colspan="${r.columnas.length}">No hay registros con estos filtros.</td></tr>`;
  $("#resumen").innerHTML = r.resumen
    ? Object.entries(r.resumen)
        .map(([k, v]) => {
          const nombre = ETIQUETAS_RESUMEN[k] ?? k.replace("nivel_", "Nivel ").replaceAll("_", " ");
          const valor = k.includes("porcentaje") || k.includes("tasa") ? celda(v, "porcentaje") : celda(v, "numero");
          return html`<span class="badge text-bg-light border me-1">${nombre}: <strong>${valor}</strong></span>`;
        })
        .join("")
    : "";
  pintarPaginador($("#paginador"), r, (p) => {
    pagina = p;
    consultar().catch((e) => mostrarMensaje(mensaje, "error", textoError(e)));
  });
  actualizarEnlaces();
}

async function iniciar() {
  const [cat, periodos, programas, grupos, educadores] = await Promise.all([
    api.catalogoReportes(),
    api.listarPeriodos({ limite: 100 }),
    api.listarProgramas({ limite: 100 }),
    api.listarGrupos({ limite: 100 }),
    api.listarEducadores({ limite: 100 }),
  ]);
  catalogo = cat;
  $("#f-tipo").innerHTML = Object.entries(cat).map(([k, r]) => html`<option value="${k}">${r.titulo}</option>`).join("");
  const opciones = (lista, texto) => lista.map((x) => html`<option value="${x.id}">${texto(x)}</option>`).join("");
  $("#f-periodo_id").insertAdjacentHTML("beforeend", opciones(periodos.datos, (p) => p.nombre));
  $("#f-programa_id").insertAdjacentHTML("beforeend", opciones(programas.datos, (p) => p.nombre));
  $("#f-grupo_id").insertAdjacentHTML("beforeend", opciones(grupos.datos, (g) => `${g.nombre} (${g.periodo})`));
  $("#f-educador_id").insertAdjacentHTML("beforeend", opciones(educadores.datos, (e) => `${e.nombres} ${e.apellidos}`));
  const activo = periodos.datos.find((p) => p.activo);
  if (activo) $("#f-periodo_id").value = activo.id;

  $("#f-tipo").addEventListener("change", () => {
    ajustarFiltros();
    pagina = 1;
    consultar().catch((e) => mostrarMensaje(mensaje, "error", textoError(e)));
  });
  $("#filtros").addEventListener("submit", (evento) => {
    evento.preventDefault();
    pagina = 1;
    consultar().catch((e) => mostrarMensaje(mensaje, "error", textoError(e)));
  });
  $("#filtros").addEventListener("change", actualizarEnlaces);
  ajustarFiltros();
  await consultar();
}

iniciar().catch((error) => mostrarMensaje(mensaje, "error", textoError(error)));
