# Clasificador de reclamos · Semana 14

Aplicación de Python, Gradio y Plotly con clasificación basada en reglas (sin LLM).

## Archivos

- `app.py`: interfaz y lógica del clasificador.
- `requirements.txt`: dependencias.
- `.python-version`: versión de Python para Render.
- `.gitignore`: exclusiones del repositorio.
- `README.md`: descripción del proyecto.

## Comandos para Render (Web Service)

Build Command: `pip install -r requirements.txt`

Start Command: `python app.py`

## Casos de prueba

| Reclamo | Categoría | Urgencia |
|---|---|---|
| Mi entrega tiene retraso | Entrega | Media |
| No reconozco el cobro | Pago | Alta |
| Quiero cambiar mi producto | Producto | Baja |
| ¿Cuál es el horario de atención? | Consulta | Baja |

Los 12 reclamos de ejemplo son ficticios. No se almacenan reclamos ni claves.
