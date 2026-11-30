// CAR-19: informe de gestión (exportable) e indicadores de la biblioteca (CAR-08).
import { dashboardBiblioteca, informeGestion, urlExportarInforme } from "../api_biblioteca.js";
import { pintarBarras } from "../graficas.js";
import { $, crudo, fechaTexto, html, mostrarMensaje, textoError } from "../ui.js";

const mensaje = $("#mensaje");
const numero = (v) => Number(v).toLocaleString("es-CO");

async function cargarTablero() {
  const d = await dashboardBiblioteca();
  $("#kpi-activos").textContent = numero(d.prestamos_activos);
  $("#kpi-vencidos").textContent = `${numero(d.prestamos_vencidos)} vencido(s)`;
  $("#kpi-disponibles").textContent = numero(d.ejemplares_disponibles);
  $("#kpi-ejemplares").textContent = `de ${numero(d.ejemplares)} ejemplares en inventario`;
  $("#kpi-lectores").textContent = numero(d.lectores_activos);
  $("#kpi-atenciones").textContent = numero(d.atenciones_por_tipo.reduce((s, x) => s + x.valor, 0));

  const serie = (lista, nombre) => ({
    etiquetas: lista.map((x) => x.etiqueta),
    series: [{ nombre, datos: lista.map((x) => x.valor) }],
  });
  $("#s-mes").textContent = "Últimos 6 meses.";
  pintarBarras("mes", { ...serie(d.prestamos_por_mes, "Préstamos"), horizontal: false, descripcion: "Préstamos por mes" });
  pintarBarras("categoria", { ...serie(d.prestamos_por_categoria, "Préstamos"), descripcion: "Préstamos por categoría de material" });
  pintarBarras("actividades", { ...serie(d.asistentes_por_tipo, "Asistentes"), descripcion: "Asistentes por tipo de actividad" });
  pintarBarras("atenciones", { ...serie(d.atenciones_por_tipo, "Atenciones"), descripcion: "Atenciones en sala por tipo" });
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
  generarInforme().catch((error) => mostrarMensaje(mensaje, "error", textoError(error)));
});

Promise.all([cargarTablero(), generarInforme()]).catch((error) => mostrarMensaje(mensaje, "error", textoError(error)));
