// Llamadas a la API del módulo Biblioteca (Release 3.0). Usa el cliente único de api.js.
import { llamarApi } from "./api.js";

const BIB = "/biblioteca";
const get = (ruta, parametros) => llamarApi(BIB + ruta, { parametros });
const post = (ruta, cuerpo) => llamarApi(BIB + ruta, { metodo: "POST", cuerpo });
const put = (ruta, cuerpo) => llamarApi(BIB + ruta, { metodo: "PUT", cuerpo });
const patch = (ruta, cuerpo) => llamarApi(BIB + ruta, { metodo: "PATCH", cuerpo });
const borrar = (ruta) => llamarApi(BIB + ruta, { metodo: "DELETE" });

// CAR-13 lectores y sala Conectando Sentidos
export const listarLectores = (p) => get("/usuarios", p);
export const crearLector = (d) => post("/usuarios", d);
export const actualizarLector = (id, d) => put(`/usuarios/${id}`, d);
export const desactivarLector = (id) => borrar(`/usuarios/${id}`);
export const atencionesSala = (id) => get(`/usuarios/${id}/atenciones-sala`);
export const registrarAtencion = (id, d) => post(`/usuarios/${id}/atenciones-sala`, d);

// CAR-14 catálogo (público) y servicio de referencia
export const buscarCatalogo = (p) => get("/catalogo", p);
export const detalleCatalogo = (id) => get(`/catalogo/${id}`);
export const categoriasCatalogo = () => get("/catalogo/categorias");
export const listarReferencia = (p) => get("/referencia", p);
export const registrarReferencia = (d) => post("/referencia", d);

// CAR-15 préstamos y devoluciones
export const listarPrestamos = (p) => get("/prestamos", p);
export const prestar = (d) => post("/prestamos", d);
export const devolver = (id) => patch(`/prestamos/${id}/devolucion`);

// CAR-18 inventario y donaciones
export const listarMateriales = (p) => get("/materiales", p);
export const crearMaterial = (d) => post("/materiales", d);
export const detalleMaterial = (id) => get(`/materiales/${id}`);
export const actualizarMaterial = (id, d) => put(`/materiales/${id}`, d);
export const retirarMaterial = (id) => borrar(`/materiales/${id}`);
export const agregarEjemplares = (id, d) => post(`/materiales/${id}/ejemplares`, d);
export const cambiarEstadoEjemplar = (id, estado) => patch(`/ejemplares/${id}/estado`, { estado });
export const descartarEjemplar = (id, motivo) => post(`/ejemplares/${id}/descarte`, { motivo });
export const listarDonaciones = (p) => get("/donaciones", p);
export const registrarDonacion = (d) => post("/donaciones", d);

// CAR-16 / CAR-17 actividades
export const listarActividades = (p) => get("/actividades", p);
export const crearActividad = (d) => post("/actividades", d);
export const obtenerActividad = (id) => get(`/actividades/${id}`);
export const actualizarActividad = (id, d) => put(`/actividades/${id}`, d);
export const cancelarActividad = (id) => borrar(`/actividades/${id}`);
export const inscritosActividad = (id) => get(`/actividades/${id}/inscripciones`);
export const inscribirEnActividad = (id, bib_usuario_id) => post(`/actividades/${id}/inscripciones`, { bib_usuario_id });
export const cancelarInscripcion = (id, lectorId) => borrar(`/actividades/${id}/inscripciones/${lectorId}`);
export const asistenciasActividad = (id) => get(`/actividades/${id}/asistencias`);
export const registrarAsistenciaActividad = (id, d) => post(`/actividades/${id}/asistencias`, d);

// CAR-19 encuestas, informe de gestión y dashboard
export const listarEncuestas = (p) => get("/encuestas", p);
export const crearEncuesta = (d) => post("/encuestas", d);
export const formularioEncuesta = (id) => get(`/encuestas/${id}`);
export const estadoEncuesta = (id, activa) => patch(`/encuestas/${id}/estado`, { activa });
export const responderEncuesta = (id, d) => post(`/encuestas/${id}/respuestas`, d);
export const resultadosEncuesta = (id) => get(`/encuestas/${id}/resultados`);
export const informeGestion = (p) => get("/informes/gestion", p);
export function urlExportarInforme(formato, desde, hasta) {
  const p = new URLSearchParams({ formato });
  if (desde) p.set("desde", desde);
  if (hasta) p.set("hasta", hasta);
  return `/api/v1${BIB}/informes/gestion/exportar?${p}`;
}
export const dashboardBiblioteca = (signal) =>
  llamarApi(BIB + "/dashboard", { signal });

// Textos para mostrar
export const ESTADOS_EJEMPLAR = {
  disponible: "Disponible",
  prestado: "Prestado",
  en_reparacion: "En reparación",
  descartado: "Descartado",
};
export const TIPOS_ACTIVIDAD = {
  taller: "Taller",
  promocion_lectura: "Promoción de lectura",
  sala_infantil: "Sala infantil",
  extension: "Extensión",
};
export const TIPOS_ATENCION = {
  lectura_asistida: "Lectura asistida",
  audiolibro: "Audiolibro",
  braille: "Braille",
  tecnologia_adaptada: "Tecnología adaptada",
  orientacion: "Orientación",
  otra: "Otra",
};
