# TareaFlow · Gestor de tareas

Aplicación web de gestión de tareas con persistencia en base de datos local (SQLite).
Desarrollada íntegramente mediante interacción con un asistente de IA (Actividad 1 · Desarrollo de aplicaciones con asistentes de programación basados en IA).

## Funcionalidades
- Crear, editar, completar y eliminar tareas (CRUD).
- Prioridad (alta/media/baja), estado (pendiente/en progreso/completada) y fecha límite.
- Detección de tareas vencidas.
- Búsqueda por texto y filtros por estado y prioridad.
- Panel de estadísticas y barra de progreso.
- API REST JSON y validación de datos en servidor.
- Suite de 9 tests automáticos (pytest) y workflow de CI (GitHub Actions).

## Requisitos
- Python 3.9 o superior

## Ejecución en local
```bash
# 1. (opcional) entorno virtual
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. dependencias
pip install -r requirements.txt

# 3. arrancar
python app.py
```
Abre http://127.0.0.1:5000 en el navegador. La base de datos `tareas.db` se crea sola en el primer arranque.

Variables opcionales: `PORT` (puerto, por defecto 5000) y `TASKS_DB` (ruta del archivo SQLite).

## Tests
```bash
python -m pytest -q
```

## API
| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/tareas?estado=&prioridad=&q=` | Lista (con filtros opcionales) |
| POST | `/api/tareas` | Crea una tarea |
| PUT | `/api/tareas/<id>` | Actualiza campos (parcial) |
| DELETE | `/api/tareas/<id>` | Elimina |
| GET | `/api/estadisticas` | Totales, vencidas y % completado |

## Estructura
```
app.py              # backend Flask + SQLite
templates/index.html
static/style.css, static/app.js
tests/test_app.py
requirements.txt
.github/workflows/tests.yml
```
