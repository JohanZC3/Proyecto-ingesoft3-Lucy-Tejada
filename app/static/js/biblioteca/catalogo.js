// CAR-14: catálogo público (sin login). RN-16: muestra disponibilidad, nunca datos de lectores.
import { buscarCatalogo, categoriasCatalogo, detalleCatalogo } from "../api_biblioteca.js";
import { $, $$, crudo, html, mostrarMensaje, pintarPaginador } from "../ui.js";

let pagina = 1;
let ultimaBusqueda = 0; // descarta respuestas que lleguen tarde (búsquedas más viejas)

function disponibilidad(m) {
  return m.disponibles > 0
    ? html`<span class="badge text-bg-success">${m.disponibles} de ${m.ejemplares} disponible${m.disponibles === 1 ? "" : "s"}</span>`
    : html`<span class="badge text-bg-secondary">Prestado (${m.ejemplares} ejemplar${m.ejemplares === 1 ? "" : "es"})</span>`;
}

async function buscar() {
  const esta = ++ultimaBusqueda;
  const datos = await buscarCatalogo({
    q: $("#q").value,
    categoria: $("#categoria").value,
    solo_disponibles: $("#disponibles").checked || undefined,
    pagina,
    limite: 15,
  });
  if (esta !== ultimaBusqueda) return; // llegó una búsqueda más reciente
  $("#resumen").textContent = `${datos.total} resultado${datos.total === 1 ? "" : "s"}.`;
  $("#resultados").innerHTML = datos.datos
    .map(
      (m) => html`<li class="card mb-2"><div class="card-body d-flex flex-wrap justify-content-between gap-2">
        <div>
          <h2 class="h6 mb-1"><button type="button" class="btn btn-link p-0 text-start fw-semibold" data-id="${m.id}">${m.titulo}</button></h2>
          <p class="mb-1 small">${m.autor ?? "Autor no registrado"}${m.anio ? ` · ${m.anio}` : ""}${m.editorial ? ` · ${m.editorial}` : ""}</p>
          <p class="mb-0 small text-body-secondary">${m.categoria}${m.clasificacion ? ` · Clasificación ${m.clasificacion}` : ""}${m.isbn ? ` · ISBN ${m.isbn}` : ""}</p>
        </div>
        <div>${crudo(disponibilidad(m))}</div>
      </div></li>`
    )
    .join("");
  $$("button[data-id]").forEach((b) => b.addEventListener("click", () => verDetalle(b.dataset.id)));
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    buscar();
  });
}

async function verDetalle(id) {
  const m = await detalleCatalogo(id);
  $("#detalle-contenido").innerHTML = html`<h2 class="h5" id="detalle-titulo">${m.titulo}</h2>
    <p class="mb-1">${m.autor ?? ""}</p>
    ${crudo(m.descripcion ? html`<p class="small">${m.descripcion}</p>` : "")}
    <p>${crudo(disponibilidad(m))}</p>
    <table class="table table-sm"><caption class="visually-hidden">Ejemplares</caption>
      <thead><tr><th scope="col">Código</th><th scope="col">Ubicación</th><th scope="col">Estado</th></tr></thead>
      <tbody>${crudo(
        m.ejemplares_detalle
          .map((e) => html`<tr><td>${e.codigo_inventario}</td><td>${e.ubicacion ?? "—"}</td><td>${e.disponible ? "Disponible" : "No disponible"}</td></tr>`)
          .join("")
      )}</tbody></table>
    <p class="small text-body-secondary mb-0">Para préstamos, acérquese a la biblioteca con su documento.</p>`;
  $("#detalle").showModal();
}

async function iniciar() {
  const categorias = await categoriasCatalogo();
  $("#categoria").insertAdjacentHTML("beforeend", categorias.map((c) => html`<option>${c}</option>`).join(""));
  $("#buscador").addEventListener("submit", (e) => {
    e.preventDefault();
    pagina = 1;
    buscar();
  });
  await buscar();
}

iniciar().catch((error) => mostrarMensaje($("#resumen"), "error", error.message));
