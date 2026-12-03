// Gráficas de barras con Chart.js (cargado como global `Chart` desde static/vendor).
// Especificación (guía de visualización): barras delgadas con extremo redondeado de 4 px
// anclado a la línea base, separación de 2 px entre segmentos, ejes y rejilla discretos,
// tooltip por barra, leyenda solo con 2+ series, texto en tinta de texto (no del color de la serie),
// y una tabla equivalente para cada gráfica (accesibilidad).
import { crudo, html } from "./ui.js";

// Paleta categórica de referencia (validada): el orden de los colores es fijo, nunca se cicla.
export const SERIES = ["#257de0", "#f47230"];
const TEXTO_SECUNDARIO = "#595959";
const REJILLA = "#e6e6e6";
const SUPERFICIE = "#ffffff";

const graficas = new Map();

const formato = (valor, porcentaje) =>
  porcentaje ? `${valor.toLocaleString("es-CO", { maximumFractionDigits: 1 })} %` : valor.toLocaleString("es-CO");

function pintarTabla(id, etiquetas, series, descripcion, porcentaje) {
  document.getElementById(`tabla-${id}`).innerHTML = html`<table class="table table-sm mb-0">
    <caption class="visually-hidden">${descripcion}</caption>
    <thead><tr><th scope="col">Categoría</th>${crudo(series.map((s) => html`<th scope="col" class="text-end">${s.nombre}</th>`).join(""))}</tr></thead>
    <tbody>${crudo(
      etiquetas
        .map(
          (e, i) => html`<tr><th scope="row" class="fw-normal">${e}</th>${crudo(
            series.map((s) => html`<td class="text-end">${formato(s.datos[i], porcentaje)}</td>`).join("")
          )}</tr>`
        )
        .join("")
    )}</tbody></table>`;
}

/**
 * Pinta (o repinta) una gráfica de barras.
 * @param {string} id  sufijo de los elementos g-{id}, c-{id}, tabla-{id}
 * @param {{etiquetas: string[], series: {nombre: string, datos: number[]}[], horizontal?: boolean,
 *          porcentaje?: boolean, apilada?: boolean, maximo?: number, descripcion: string}} opciones
 */
function crearBarras(id, opciones, duracionAnimacion) {
  const { etiquetas, series, horizontal = true, porcentaje = false, apilada = false, maximo, descripcion } = opciones;
  const lienzo = document.getElementById(`g-${id}`);
  const contenedor = document.getElementById(`c-${id}`);
  graficas.get(id)?.destroy();
  graficas.delete(id);

  // Altura según el número de categorías (barras horizontales legibles en móvil).
  contenedor.style.height = horizontal ? `${Math.max(140, etiquetas.length * 30 + 50)}px` : "240px";
  lienzo.setAttribute("aria-label", descripcion);

  const ejeValor = {
    beginAtZero: true,
    max: maximo,
    stacked: apilada,
    grid: { color: REJILLA, drawTicks: false },
    border: { display: false },
    ticks: { color: TEXTO_SECUNDARIO, padding: 6, callback: (v) => formato(v, porcentaje), precision: 0 },
  };
  const ejeCategoria = {
    stacked: apilada,
    grid: { display: false },
    border: { color: "#bdbdbd" },
    ticks: {
      color: TEXTO_SECUNDARIO,
      autoSkip: false,
      // En pantallas angostas se abrevian los nombres largos; el completo está en el tooltip y la tabla.
      callback(valor) {
        const etiqueta = this.getLabelForValue(valor);
        const maximo = window.innerWidth < 576 ? 16 : 30;
        return etiqueta.length > maximo ? `${etiqueta.slice(0, maximo - 1)}…` : etiqueta;
      },
    },
  };

  if (!etiquetas.length) {
    contenedor.style.height = "auto";
    lienzo.hidden = true;
    document.getElementById(`tabla-${id}`).innerHTML = `<p class="small mb-0">Sin datos para estos filtros.</p>`;
    contenedor.querySelector(".sin-datos")?.remove();
    contenedor.insertAdjacentHTML("beforeend", `<p class="text-body-secondary small sin-datos">Sin datos para estos filtros.</p>`);
    return;
  }
  lienzo.hidden = false;
  contenedor.querySelector(".sin-datos")?.remove();

  const grafica = new Chart(lienzo, {
    type: "bar",
    data: {
      labels: etiquetas,
      datasets: series.map((s, i) => ({
        label: s.nombre,
        data: s.datos,
        backgroundColor: SERIES[i],
        hoverBackgroundColor: SERIES[i],
        borderColor: SUPERFICIE,
        borderWidth: apilada ? { right: horizontal ? 2 : 0, top: horizontal ? 0 : 2 } : 0,
        // Extremo redondeado solo en el final de la barra (o del último segmento apilado).
        borderRadius: apilada && i < series.length - 1 ? 0 : 4,
        borderSkipped: "start",
        maxBarThickness: 22,
        categoryPercentage: 0.8,
        barPercentage: 0.9,
      })),
    },
    options: {
      indexAxis: horizontal ? "y" : "x",
      maintainAspectRatio: false,
      animation: { duration: duracionAnimacion },
      interaction: { mode: "index", intersect: false, axis: horizontal ? "y" : "x" },
      scales: horizontal ? { x: ejeValor, y: ejeCategoria } : { x: ejeCategoria, y: ejeValor },
      plugins: {
        legend: {
          display: series.length > 1,
          position: "top",
          align: "start",
          labels: { color: "#191919", boxWidth: 12, boxHeight: 12, useBorderRadius: true, borderRadius: 2 },
        },
        tooltip: {
          backgroundColor: "#191919",
          padding: 8,
          callbacks: {
            title: (items) =>
              graficas.get(id)?.data.labels[items[0].dataIndex] ?? etiquetas[items[0].dataIndex],
            label: (c) => ` ${c.dataset.label}: ${formato(c.parsed[horizontal ? "x" : "y"], porcentaje)}`,
          },
        },
      },
    },
  });
  graficas.set(id, grafica);

  pintarTabla(id, etiquetas, series, descripcion, porcentaje);
}

export function pintarBarras(id, opciones) {
  crearBarras(id, opciones, 250);
}

export function actualizarBarras(id, opciones) {
  const { etiquetas, series, horizontal = true, porcentaje = false, descripcion } = opciones;
  const grafica = graficas.get(id);
  if (!etiquetas.length) {
    crearBarras(id, opciones, 0);
    return;
  }
  if (!grafica || grafica.data.datasets.length !== series.length) {
    crearBarras(id, opciones, 180);
    return;
  }

  grafica.data.labels = etiquetas;
  grafica.data.datasets = series.map((serie, indice) => ({
    ...grafica.data.datasets[indice],
    label: serie.nombre,
    data: serie.datos,
  }));
  grafica.options.animation.duration = 180;
  const lienzo = document.getElementById(`g-${id}`);
  const contenedor = document.getElementById(`c-${id}`);
  contenedor.style.height = horizontal ? `${Math.max(140, etiquetas.length * 30 + 50)}px` : "240px";
  lienzo.setAttribute("aria-label", descripcion);
  grafica.update();
  pintarTabla(id, etiquetas, series, descripcion, porcentaje);
}
