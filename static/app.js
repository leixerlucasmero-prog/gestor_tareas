(() => {
  const $ = (id) => document.getElementById(id);
  const ETIQUETA_ESTADO = { pendiente: "Pendiente", en_progreso: "En progreso", completada: "Completada" };
  const ETIQUETA_PRIO = { alta: "Alta", media: "Media", baja: "Baja" };
  let tareas = [];

  async function api(url, opciones = {}) {
    const resp = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...opciones,
    });
    if (resp.status === 204) return null;
    const datos = await resp.json();
    if (!resp.ok) throw new Error(datos.error || "Error inesperado");
    return datos;
  }

  function el(tag, props = {}, ...hijos) {
    const nodo = document.createElement(tag);
    Object.assign(nodo, props);
    hijos.forEach((h) => nodo.append(h));
    return nodo;
  }

  function formatearFecha(iso) {
    const [a, m, d] = iso.split("-");
    return `${d}/${m}/${a}`;
  }

  async function cargarEstadisticas() {
    const s = await api("/api/estadisticas");
    const caja = $("stats");
    caja.replaceChildren();
    const stat = (valor, texto, extra = "") => {
      const d = el("div", { className: "stat " + extra }, el("b", { textContent: valor }), el("span", { textContent: texto }));
      return d;
    };
    caja.append(
      stat(s.total, "Total"),
      stat(s.por_estado.pendiente, "Pendientes"),
      stat(s.por_estado.en_progreso, "En progreso"),
      stat(s.por_estado.completada, "Completadas"),
      stat(s.vencidas, "Vencidas", s.vencidas ? "warn" : ""),
    );
    const progreso = stat(s.porcentaje_completado + "%", "Progreso");
    progreso.append(el("div", { className: "bar" }, el("i", { style: `width:${s.porcentaje_completado}%` })));
    caja.append(progreso);
  }

  async function cargarTareas() {
    const params = new URLSearchParams();
    if ($("f-q").value.trim()) params.set("q", $("f-q").value.trim());
    if ($("f-estado").value) params.set("estado", $("f-estado").value);
    if ($("f-prioridad").value) params.set("prioridad", $("f-prioridad").value);
    tareas = await api("/api/tareas?" + params.toString());
    pintar();
  }

  function pintar() {
    const lista = $("task-list");
    lista.replaceChildren();
    $("empty").hidden = tareas.length > 0;
    tareas.forEach((t) => {
      const check = el("input", { type: "checkbox", checked: t.estado === "completada", title: "Marcar como completada" });
      check.addEventListener("change", () =>
        actualizar(t.id, { estado: check.checked ? "completada" : "pendiente" }),
      );
      const meta = el("div", { className: "meta" },
        el("span", { className: "tag " + t.prioridad, textContent: "Prioridad " + ETIQUETA_PRIO[t.prioridad] }),
        el("span", { className: "tag", textContent: ETIQUETA_ESTADO[t.estado] }),
      );
      if (t.fecha_limite) meta.append(el("span", { className: "tag", textContent: "📅 " + formatearFecha(t.fecha_limite) }));
      if (t.vencida) meta.append(el("span", { className: "tag vencida", textContent: "Vencida" }));

      const cuerpo = el("div", { className: "body" }, el("h3", { textContent: t.titulo }));
      if (t.descripcion) cuerpo.append(el("p", { textContent: t.descripcion }));
      cuerpo.append(meta);

      const btnEditar = el("button", { className: "icon", type: "button", textContent: "Editar" });
      btnEditar.addEventListener("click", () => editar(t));
      const btnBorrar = el("button", { className: "icon del", type: "button", textContent: "Eliminar" });
      btnBorrar.addEventListener("click", () => borrar(t));

      lista.append(
        el("li", { className: "task " + t.prioridad + (t.estado === "completada" ? " completada" : "") },
          check, cuerpo, el("div", { className: "row-actions" }, btnEditar, btnBorrar)),
      );
    });
  }

  async function refrescar() {
    await Promise.all([cargarTareas(), cargarEstadisticas()]);
  }

  async function actualizar(id, cambios) {
    try {
      await api("/api/tareas/" + id, { method: "PUT", body: JSON.stringify(cambios) });
      await refrescar();
    } catch (e) {
      alert(e.message);
    }
  }

  async function borrar(t) {
    if (!confirm(`¿Eliminar la tarea "${t.titulo}"?`)) return;
    try {
      await api("/api/tareas/" + t.id, { method: "DELETE" });
      if ($("task-id").value === String(t.id)) resetForm();
      await refrescar();
    } catch (e) {
      alert(e.message);
    }
  }

  function editar(t) {
    $("task-id").value = t.id;
    $("titulo").value = t.titulo;
    $("descripcion").value = t.descripcion;
    $("prioridad").value = t.prioridad;
    $("estado").value = t.estado;
    $("fecha_limite").value = t.fecha_limite || "";
    $("form-title").textContent = "Editar tarea";
    $("submit-btn").textContent = "Guardar cambios";
    $("cancel-btn").hidden = false;
    $("titulo").focus();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function resetForm() {
    $("task-form").reset();
    $("task-id").value = "";
    $("form-title").textContent = "Nueva tarea";
    $("submit-btn").textContent = "Añadir tarea";
    $("cancel-btn").hidden = true;
    $("form-error").hidden = true;
  }

  $("task-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const cuerpo = {
      titulo: $("titulo").value,
      descripcion: $("descripcion").value,
      prioridad: $("prioridad").value,
      estado: $("estado").value,
      fecha_limite: $("fecha_limite").value || null,
    };
    const id = $("task-id").value;
    try {
      await api(id ? "/api/tareas/" + id : "/api/tareas", {
        method: id ? "PUT" : "POST",
        body: JSON.stringify(cuerpo),
      });
      resetForm();
      await refrescar();
    } catch (e) {
      $("form-error").textContent = e.message;
      $("form-error").hidden = false;
    }
  });

  $("cancel-btn").addEventListener("click", resetForm);
  let temporizador;
  $("f-q").addEventListener("input", () => {
    clearTimeout(temporizador);
    temporizador = setTimeout(cargarTareas, 250);
  });
  $("f-estado").addEventListener("change", cargarTareas);
  $("f-prioridad").addEventListener("change", cargarTareas);

  refrescar();
})();
