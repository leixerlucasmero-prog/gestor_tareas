import os
import sys
from datetime import date, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app  # noqa: E402


@pytest.fixture
def client(tmp_path):
    app = create_app(str(tmp_path / "test.db"))
    app.config["TESTING"] = True
    return app.test_client()


def crear(client, **kw):
    datos = {"titulo": "Tarea de prueba", **kw}
    return client.post("/api/tareas", json=datos)


def test_crear_y_listar(client):
    r = crear(client, prioridad="alta", descripcion="algo")
    assert r.status_code == 201
    assert r.get_json()["prioridad"] == "alta"
    assert len(client.get("/api/tareas").get_json()) == 1


def test_titulo_obligatorio(client):
    assert client.post("/api/tareas", json={"titulo": "   "}).status_code == 400
    assert client.post("/api/tareas", json={}).status_code == 400


def test_validaciones(client):
    assert crear(client, prioridad="urgente").status_code == 400
    assert crear(client, estado="hecho").status_code == 400
    assert crear(client, fecha_limite="31-12-2025").status_code == 400
    assert crear(client, titulo="x" * 121).status_code == 400


def test_actualizar_parcial_y_404(client):
    tid = crear(client).get_json()["id"]
    r = client.put(f"/api/tareas/{tid}", json={"estado": "completada"})
    assert r.status_code == 200 and r.get_json()["estado"] == "completada"
    assert r.get_json()["titulo"] == "Tarea de prueba"
    assert client.put("/api/tareas/999", json={"estado": "pendiente"}).status_code == 404


def test_borrar(client):
    tid = crear(client).get_json()["id"]
    assert client.delete(f"/api/tareas/{tid}").status_code == 204
    assert client.delete(f"/api/tareas/{tid}").status_code == 404


def test_filtros_y_busqueda(client):
    crear(client, titulo="Comprar leche", prioridad="baja")
    crear(client, titulo="Estudiar IA", prioridad="alta", estado="en_progreso")
    assert len(client.get("/api/tareas?prioridad=alta").get_json()) == 1
    assert len(client.get("/api/tareas?estado=en_progreso").get_json()) == 1
    assert client.get("/api/tareas?q=leche").get_json()[0]["titulo"] == "Comprar leche"


def test_vencida_y_estadisticas(client):
    ayer = (date.today() - timedelta(days=1)).isoformat()
    crear(client, fecha_limite=ayer)
    crear(client, fecha_limite=ayer, estado="completada")
    tareas = client.get("/api/tareas").get_json()
    assert sum(t["vencida"] for t in tareas) == 1
    s = client.get("/api/estadisticas").get_json()
    assert s["total"] == 2 and s["vencidas"] == 1 and s["porcentaje_completado"] == 50


def test_persistencia(tmp_path):
    ruta = str(tmp_path / "p.db")
    c1 = create_app(ruta).test_client()
    c1.post("/api/tareas", json={"titulo": "Persistente"})
    c2 = create_app(ruta).test_client()
    assert c2.get("/api/tareas").get_json()[0]["titulo"] == "Persistente"


def test_index(client):
    assert client.get("/").status_code == 200
