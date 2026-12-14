"""TareaFlow - Gestor de tareas con persistencia en SQLite (Flask)."""
import os
import sqlite3
from datetime import date

from flask import Flask, g, jsonify, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB = os.path.join(BASE_DIR, "tareas.db")

PRIORIDADES = ("alta", "media", "baja")
ESTADOS = ("pendiente", "en_progreso", "completada")

SCHEMA = """
CREATE TABLE IF NOT EXISTS tareas (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo        TEXT NOT NULL,
    descripcion   TEXT NOT NULL DEFAULT '',
    prioridad     TEXT NOT NULL DEFAULT 'media',
    estado        TEXT NOT NULL DEFAULT 'pendiente',
    fecha_limite  TEXT,
    creada_en     TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def create_app(db_path=None):
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path or os.environ.get("TASKS_DB", DEFAULT_DB)

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    with app.app_context():
        get_db().executescript(SCHEMA)
        get_db().commit()

    # ---------- validación ----------
    def validar(datos, parcial=False):
        """Devuelve (datos_limpios, error)."""
        if not isinstance(datos, dict):
            return None, "El cuerpo debe ser un objeto JSON."
        limpio = {}
        if "titulo" in datos or not parcial:
            titulo = str(datos.get("titulo", "")).strip()
            if not titulo:
                return None, "El título es obligatorio."
            if len(titulo) > 120:
                return None, "El título no puede superar 120 caracteres."
            limpio["titulo"] = titulo
        if "descripcion" in datos:
            desc = str(datos["descripcion"] or "").strip()
            if len(desc) > 500:
                return None, "La descripción no puede superar 500 caracteres."
            limpio["descripcion"] = desc
        if "prioridad" in datos:
            if datos["prioridad"] not in PRIORIDADES:
                return None, f"Prioridad inválida. Use: {', '.join(PRIORIDADES)}."
            limpio["prioridad"] = datos["prioridad"]
        if "estado" in datos:
            if datos["estado"] not in ESTADOS:
                return None, f"Estado inválido. Use: {', '.join(ESTADOS)}."
            limpio["estado"] = datos["estado"]
        if "fecha_limite" in datos:
            valor = datos["fecha_limite"] or None
            if valor is not None:
                try:
                    date.fromisoformat(str(valor))
                except ValueError:
                    return None, "La fecha límite debe tener formato AAAA-MM-DD."
                valor = str(valor)
            limpio["fecha_limite"] = valor
        return limpio, None

    def fila_a_dict(fila):
        d = dict(fila)
        hoy = date.today().isoformat()
        d["vencida"] = bool(
            d["fecha_limite"] and d["fecha_limite"] < hoy and d["estado"] != "completada"
        )
        return d

    # ---------- rutas ----------
    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/tareas")
    def listar():
        condiciones, params = [], []
        estado = request.args.get("estado")
        prioridad = request.args.get("prioridad")
        q = (request.args.get("q") or "").strip()
        if estado in ESTADOS:
            condiciones.append("estado = ?")
            params.append(estado)
        if prioridad in PRIORIDADES:
            condiciones.append("prioridad = ?")
            params.append(prioridad)
        if q:
            condiciones.append("(titulo LIKE ? OR descripcion LIKE ?)")
            params += [f"%{q}%", f"%{q}%"]
        where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        filas = get_db().execute(
            f"""SELECT * FROM tareas {where}
                ORDER BY (estado = 'completada'),
                         CASE prioridad WHEN 'alta' THEN 0 WHEN 'media' THEN 1 ELSE 2 END,
                         (fecha_limite IS NULL), fecha_limite, id DESC""",
            params,
        ).fetchall()
        return jsonify([fila_a_dict(f) for f in filas])

    @app.post("/api/tareas")
    def crear():
        datos, error = validar(request.get_json(silent=True))
        if error:
            return jsonify({"error": error}), 400
        cur = get_db().execute(
            "INSERT INTO tareas (titulo, descripcion, prioridad, estado, fecha_limite) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                datos["titulo"],
                datos.get("descripcion", ""),
                datos.get("prioridad", "media"),
                datos.get("estado", "pendiente"),
                datos.get("fecha_limite"),
            ),
        )
        get_db().commit()
        fila = get_db().execute("SELECT * FROM tareas WHERE id = ?", (cur.lastrowid,)).fetchone()
        return jsonify(fila_a_dict(fila)), 201

    @app.put("/api/tareas/<int:tarea_id>")
    def actualizar(tarea_id):
        datos, error = validar(request.get_json(silent=True), parcial=True)
        if error:
            return jsonify({"error": error}), 400
        if not datos:
            return jsonify({"error": "No hay campos para actualizar."}), 400
        db = get_db()
        if db.execute("SELECT 1 FROM tareas WHERE id = ?", (tarea_id,)).fetchone() is None:
            return jsonify({"error": "Tarea no encontrada."}), 404
        sets = ", ".join(f"{campo} = ?" for campo in datos)
        db.execute(f"UPDATE tareas SET {sets} WHERE id = ?", [*datos.values(), tarea_id])
        db.commit()
        fila = db.execute("SELECT * FROM tareas WHERE id = ?", (tarea_id,)).fetchone()
        return jsonify(fila_a_dict(fila))

    @app.delete("/api/tareas/<int:tarea_id>")
    def borrar(tarea_id):
        db = get_db()
        cur = db.execute("DELETE FROM tareas WHERE id = ?", (tarea_id,))
        db.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Tarea no encontrada."}), 404
        return "", 204

    @app.get("/api/estadisticas")
    def estadisticas():
        db = get_db()
        total = db.execute("SELECT COUNT(*) FROM tareas").fetchone()[0]
        por_estado = {e: 0 for e in ESTADOS}
        for fila in db.execute("SELECT estado, COUNT(*) c FROM tareas GROUP BY estado"):
            por_estado[fila["estado"]] = fila["c"]
        vencidas = db.execute(
            "SELECT COUNT(*) FROM tareas WHERE fecha_limite < ? AND estado != 'completada'",
            (date.today().isoformat(),),
        ).fetchone()[0]
        pct = round(100 * por_estado["completada"] / total) if total else 0
        return jsonify(
            {"total": total, "por_estado": por_estado, "vencidas": vencidas, "porcentaje_completado": pct}
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
