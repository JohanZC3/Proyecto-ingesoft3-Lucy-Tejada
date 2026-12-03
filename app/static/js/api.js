// Cliente único de la API (sección 12): todas las llamadas fetch pasan por aquí.
// La sesión viaja en cookies HttpOnly (credentials: "same-origin"); el JS nunca ve el token.

const PREFIJO = "/api/v1";
const CANAL_DASHBOARD =
  typeof BroadcastChannel === "undefined" ? null : new BroadcastChannel("lucy-dashboard");

CANAL_DASHBOARD?.addEventListener("message", ({ data }) => {
  if (data?.dominio === "academico" || data?.dominio === "biblioteca") {
    window.dispatchEvent(new CustomEvent("lucy:dashboard-actualizado", { detail: data }));
  }
});

export function escucharActualizacionesDashboard(dominio, callback) {
  const escuchar = (evento) => {
    if (evento.detail?.dominio === dominio) callback();
  };
  window.addEventListener("lucy:dashboard-actualizado", escuchar);
  return () => window.removeEventListener("lucy:dashboard-actualizado", escuchar);
}

function dominioDashboard(ruta) {
  if (/^\/(?:estudiantes|programas|periodos|grupos|matriculas)(?:\/|$)/.test(ruta)) {
    return "academico";
  }
  if (/^\/sesiones\/\d+\/asistencias$/.test(ruta)) return "academico";
  if (
    /^\/biblioteca\/(?:usuarios|prestamos|materiales|ejemplares|donaciones|actividades)(?:\/|$)/.test(
      ruta
    )
  ) {
    return "biblioteca";
  }
  return null;
}

function notificarDashboard(ruta, metodo) {
  if (!["POST", "PUT", "PATCH", "DELETE"].includes(metodo)) return;
  const dominio = dominioDashboard(ruta);
  if (!dominio) return;
  const actualizacion = { dominio };
  window.dispatchEvent(new CustomEvent("lucy:dashboard-actualizado", { detail: actualizacion }));
  CANAL_DASHBOARD?.postMessage(actualizacion);
}

export class ErrorApi extends Error {
  constructor(estadoHttp, codigo, mensaje, detalles) {
    super(mensaje);
    this.estadoHttp = estadoHttp;
    this.codigo = codigo;
    this.detalles = detalles;
  }
}

function irALogin() {
  const siguiente = encodeURIComponent(window.location.pathname);
  window.location.href = `/login?siguiente=${siguiente}`;
}

async function renovarSesion() {
  const r = await fetch(`${PREFIJO}/auth/refresh`, { method: "POST", credentials: "same-origin" });
  return r.ok;
}

export async function llamarApi(
  ruta,
  { metodo = "GET", cuerpo, parametros, reintento = true, signal } = {}
) {
  let url = PREFIJO + ruta;
  if (parametros) {
    const consulta = new URLSearchParams(
      Object.entries(parametros).filter(([, v]) => v !== undefined && v !== null && v !== "")
    );
    if ([...consulta].length) url += "?" + consulta;
  }
  const opciones = { method: metodo, credentials: "same-origin", headers: {} };
  if (signal) opciones.signal = signal;
  if (cuerpo !== undefined) {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(cuerpo);
  }

  const respuesta = await fetch(url, opciones);
  const datos = respuesta.status === 204 ? null : await respuesta.json().catch(() => null);

  if (!respuesta.ok) {
    const error = datos?.error ?? {};
    const esAuth = ruta.startsWith("/auth/");
    // Token de acceso vencido (15 min): se renueva con el refresh token y se reintenta una vez.
    if (respuesta.status === 401 && !esAuth) {
      if (reintento && (await renovarSesion())) {
        return llamarApi(ruta, { metodo, cuerpo, parametros, reintento: false, signal });
      }
      irALogin();
    }
    if (error.codigo === "debe_cambiar_clave") {
      window.location.href = "/cambiar-clave";
    }
    throw new ErrorApi(
      respuesta.status,
      error.codigo ?? "error_desconocido",
      error.mensaje ?? "Ocurrió un error inesperado.",
      error.detalles
    );
  }
  notificarDashboard(ruta, metodo);
  return datos;
}

const get = (ruta, parametros) => llamarApi(ruta, { parametros });
const post = (ruta, cuerpo) => llamarApi(ruta, { metodo: "POST", cuerpo });
const put = (ruta, cuerpo) => llamarApi(ruta, { metodo: "PUT", cuerpo });
const patch = (ruta, cuerpo) => llamarApi(ruta, { metodo: "PATCH", cuerpo });
const borrar = (ruta) => llamarApi(ruta, { metodo: "DELETE" });

// ----- Sistema
export const consultarSalud = () => get("/salud");

// ----- Autenticación [CAR-03, CAR-09]
export const iniciarSesion = (email, clave) => post("/auth/login", { email, clave });
export const cerrarSesion = () => post("/auth/logout");
export const cambiarClave = (clave_actual, clave_nueva) =>
  post("/auth/cambiar-clave", { clave_actual, clave_nueva });
export const intentarRenovarSesion = renovarSesion;

// ----- Cuentas
export const listarUsuarios = (p) => get("/usuarios", p);
export const crearUsuario = (d) => post("/usuarios", d);
export const restablecerClave = (id) => post(`/usuarios/${id}/restablecer-clave`);

// ----- Estudiantes [CAR-01]
export const listarEstudiantes = (p) => get("/estudiantes", p);
export const crearEstudiante = (d) => post("/estudiantes", d);
export const actualizarEstudiante = (id, d) => put(`/estudiantes/${id}`, d);
export const desactivarEstudiante = (id) => borrar(`/estudiantes/${id}`);
export const misDatos = () => get("/estudiantes/me");
export const actualizarMisDatos = (d) => put("/estudiantes/me", d);

// ----- Educadores
export const listarEducadores = (p) => get("/educadores", p);
export const crearEducador = (d) => post("/educadores", d);
export const actualizarEducador = (id, d) => put(`/educadores/${id}`, d);
export const desactivarEducador = (id) => borrar(`/educadores/${id}`);
export const misGrupos = () => get("/educadores/me/grupos");

// ----- Programas, períodos, grupos y horarios
export const listarProgramas = (p) => get("/programas", p);
export const crearPrograma = (d) => post("/programas", d);
export const actualizarPrograma = (id, d) => put(`/programas/${id}`, d);
export const desactivarPrograma = (id) => borrar(`/programas/${id}`);
export const listarPeriodos = (p) => get("/periodos", p);
export const crearPeriodo = (d) => post("/periodos", d);
export const actualizarPeriodo = (id, d) => put(`/periodos/${id}`, d);
export const listarGrupos = (p) => get("/grupos", p);
export const obtenerGrupo = (id) => get(`/grupos/${id}`);
export const crearGrupo = (d) => post("/grupos", d);
export const actualizarGrupo = (id, d) => put(`/grupos/${id}`, d);
export const desactivarGrupo = (id) => borrar(`/grupos/${id}`);
export const agregarHorario = (id, d) => post(`/grupos/${id}/horarios`, d);
export const quitarHorario = (id, horarioId) => borrar(`/grupos/${id}/horarios/${horarioId}`);

// ----- Matrículas y portal del estudiante [CAR-02, CAR-04]
export const inscribir = (grupo_id, estudiante_id) => post("/matriculas", { grupo_id, estudiante_id });
export const retirarMatricula = (id, motivo) => patch(`/matriculas/${id}/retiro`, { motivo });
export const misMatriculas = () => get("/matriculas/me");
export const miHorario = () => get("/estudiantes/me/horario");
export const miProgreso = () => get("/estudiantes/me/progreso");
export const estudiantesDelGrupo = (id, incluir_retirados = false) =>
  get(`/grupos/${id}/estudiantes`, { incluir_retirados });

// ----- Asistencia [CAR-05]
export const crearSesionClase = (grupoId, d) => post(`/grupos/${grupoId}/sesiones`, d);
export const registrarAsistencias = (sesionId, registros) =>
  put(`/sesiones/${sesionId}/asistencias`, { registros });
export const historialAsistencia = (grupoId) => get(`/grupos/${grupoId}/asistencias`);

// ----- Evaluaciones [CAR-06]
export const listarEvaluaciones = (matriculaId) => get(`/matriculas/${matriculaId}/evaluaciones`);
export const crearEvaluacion = (matriculaId, d) => post(`/matriculas/${matriculaId}/evaluaciones`, d);
export const corregirEvaluacion = (matriculaId, d) => put(`/matriculas/${matriculaId}/evaluaciones`, d);

// ----- Reportes [CAR-07] y dashboards [CAR-08]
export const catalogoReportes = () => get("/reportes");
export const consultarReporte = (tipo, p) => get(`/reportes/${tipo}`, p);
/** URL de descarga (GET con la cookie de sesión). */
export function urlExportarReporte(tipo, filtros, formato) {
  const consulta = new URLSearchParams(
    Object.entries({ ...filtros, formato }).filter(([, v]) => v !== undefined && v !== null && v !== "")
  );
  return `${PREFIJO}/reportes/${tipo}/exportar?${consulta}`;
}
export const dashboard = (nombre, p, signal) =>
  llamarApi(`/dashboards/${nombre}`, { parametros: p, signal });

// ----- Auditoría [CAR-10]
export const consultarAuditoria = (p) => get("/auditoria", p);
export const entidadesAuditadas = () => get("/auditoria/entidades");

// ----- Integración Alcaldía [ON-1]
export async function importarInscritos(archivo, simular) {
  const datos = new FormData();
  datos.append("archivo", archivo);
  const respuesta = await fetch(`${PREFIJO}/integracion-alcaldia/importar?simular=${simular}`, {
    method: "POST",
    body: datos,
    credentials: "same-origin",
  });
  const cuerpo = await respuesta.json().catch(() => null);
  if (!respuesta.ok) {
    if (respuesta.status === 401) irALogin();
    const e = cuerpo?.error ?? {};
    throw new ErrorApi(respuesta.status, e.codigo, e.mensaje ?? "No fue posible importar el archivo.", e.detalles);
  }
  if (!simular && cuerpo?.creados?.length) notificarDashboard("/estudiantes", "POST");
  return cuerpo;
}
export const URL_EXPORTAR_ESTUDIANTES = `${PREFIJO}/integracion-alcaldia/exportar`;
export const URL_PLANTILLA_ALCALDIA = `${PREFIJO}/integracion-alcaldia/plantilla`;
