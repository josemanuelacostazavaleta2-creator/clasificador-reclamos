import os
import re
import unicodedata

import gradio as gr
import pandas as pd
import plotly.express as px

# Orden de visualización en el gráfico.
CATEGORIAS = ["Entrega", "Producto", "Pago", "Consulta", "No disponible"]

# En empates prevalece la primera categoría del diccionario.
REGLAS = {
    "Pago": ["cobro", "cobraron", "cobrado", "cargo", "pago", "factura",
             "tarjeta", "reembolso", "devolucion", "saldo"],
    "Entrega": ["entrega", "envio", "retraso", "demora", "paquete",
                "transportista", "despacho", "pedido", "recibi", "llego"],
    "Producto": ["producto", "articulo", "roto", "defectuoso", "defecto",
                 "cambiar", "cambio", "garantia", "calidad"],
    "Consulta": ["consulta", "informacion", "horario", "disponibilidad",
                 "atencion", "quisiera saber", "pregunta"],
}

# Datos ficticios: permiten observar un gráfico sin usar información privada.
RECLAMOS_BASE = [
    "Mi entrega tiene retraso",
    "El envío llegó dos días tarde",
    "Aún no recibí el paquete",
    "El transportista no llegó a tiempo",
    "El producto llegó roto",
    "Quiero cambiar mi producto",
    "El artículo tiene un defecto",
    "No reconozco el cobro",
    "Me cobraron dos veces",
    "Solicito reembolso de mi pago",
    "Necesito información del horario",
    "¿Cuál es la disponibilidad de atención?",
]

df_base = pd.DataFrame({"Reclamo": RECLAMOS_BASE})

def normalizar(texto):
    """Convierte a minúsculas y elimina tildes para comparar reglas."""
    sin_tildes = unicodedata.normalize("NFKD", str(texto))
    sin_tildes = "".join(c for c in sin_tildes if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sin_tildes.lower()).strip()


def clasificar_reclamo(texto):
    """Devuelve categoría, urgencia y evidencia; NO utiliza un LLM."""
    if not str(texto or "").strip():
        return ("No disponible", "No disponible",
                "Escribe un reclamo para activar las reglas.")

    limpio = normalizar(texto)
    encontrados = {}
    for categoria, palabras in REGLAS.items():
        # Límites de palabra para evitar coincidencias parciales accidentales.
        encontrados[categoria] = [
            palabra for palabra in palabras
            if re.search(r"\b" + re.escape(palabra) + r"\b", limpio)
        ]

    categoria = max(REGLAS, key=lambda nombre: len(encontrados[nombre]))
    palabras_detectadas = encontrados[categoria]
    if not palabras_detectadas:
        return ("No disponible", "No disponible",
                "No hay coincidencias con las reglas; se requiere revisión manual.")

    alertas_altas = ["urgente", "inmediato", "fraude", "no reconozco", "hoy"]
    alertas_medias = ["retraso", "demora", "tarde", "no recibi", "no llego",
                     "no llega", "dos dias"]
    if any(frase in limpio for frase in alertas_altas):
        urgencia = "Alta"
    elif any(frase in limpio for frase in alertas_medias):
        urgencia = "Media"
    else:
        urgencia = "Baja"

    evidencia = "Palabras o expresiones detectadas: " + ", ".join(palabras_detectadas)
    return categoria, urgencia, evidencia


def construir_grafico(categoria_actual=None):
    """Cuenta 12 casos de ejemplo y, si existe, 1 reclamo actual."""
    categorias_base = [clasificar_reclamo(t)[0] for t in RECLAMOS_BASE]
    conteos = pd.Series(categorias_base).value_counts().to_dict()
    if categoria_actual is not None:
        conteos[categoria_actual] = conteos.get(categoria_actual, 0) + 1

    tabla = pd.DataFrame({
        "Categoría": CATEGORIAS,
        "Cantidad": [conteos.get(cat, 0) for cat in CATEGORIAS],
        "Énfasis": ["Reclamo actual" if cat == categoria_actual else "Ejemplos"
                    for cat in CATEGORIAS],
    })
    cantidad = len(RECLAMOS_BASE) + int(categoria_actual is not None)
    fig = px.bar(
        tabla, x="Cantidad", y="Categoría", orientation="h", color="Énfasis",
        text="Cantidad",
        color_discrete_map={"Reclamo actual": "#6D28D9", "Ejemplos": "#A8BCDC"},
        title=f"Distribución de reclamos ({cantidad} casos)",
        hover_data={"Categoría": True, "Cantidad": True, "Énfasis": False},
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_yaxes(
        title=None, categoryorder="array", categoryarray=list(reversed(CATEGORIAS))
    )
    fig.update_xaxes(title="Número de reclamos", dtick=1, rangemode="tozero")
    fig.update_layout(
        showlegend=False, template="plotly_white", height=340,
        margin=dict(l=25, r=55, t=65, b=35),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Arial", size=13),
    )
    return fig


def procesar_reclamo(texto):
    """Conecta la lógica de negocio con las salidas de Gradio."""
    categoria, urgencia, evidencia = clasificar_reclamo(texto)
    hay_reclamo = bool(str(texto or "").strip())
    grafico = construir_grafico(categoria if hay_reclamo else None)
    return categoria, urgencia, evidencia, grafico

def construir_interfaz():
    """Interfaz usada tanto en Colab como en Render."""
    with gr.Blocks(
        title="Clasificador empresarial de reclamos",
        theme=gr.themes.Soft(primary_hue="violet", secondary_hue="blue"),
    ) as demo:
        gr.Markdown("# Clasificador de reclamos de clientes")
        gr.Markdown(
            "Escribe un reclamo y observa su categoría, urgencia y distribución. "
            "**Es una simulación basada en reglas; no usa un LLM.**"
        )

        with gr.Row():
            with gr.Column(scale=3):
                entrada = gr.Textbox(
                    label="Reclamo del cliente",
                    placeholder="Ejemplo: Mi entrega tiene retraso",
                    lines=3,
                )
                boton = gr.Button("Clasificar reclamo", variant="primary")
                gr.Examples(
                    examples=[
                        ["Mi entrega tiene retraso"],
                        ["No reconozco el cobro"],
                        ["Quiero cambiar mi producto"],
                        ["¿Cuál es el horario de atención?"],
                    ],
                    inputs=[entrada],
                    label="Prueba con estos ejemplos",
                )
            with gr.Column(scale=2):
                salida_categoria = gr.Textbox(
                    label="Categoría", value="Pendiente", interactive=False
                )
                salida_urgencia = gr.Textbox(
                    label="Urgencia", value="Pendiente", interactive=False
                )
                salida_evidencia = gr.Textbox(
                    label="Evidencia de la regla", value="", interactive=False, lines=2
                )

        salida_grafico = gr.Plot(
            label="Gráfico interactivo con Plotly Express",
            value=construir_grafico(),
        )
        gr.Markdown(
            "**Cómo leer el gráfico:** resume 12 reclamos ficticios. "
            "Cada clasificación incorpora temporalmente el reclamo escrito "
            "y resalta su categoría en morado; no conserva historial."
        )

        salidas = [salida_categoria, salida_urgencia, salida_evidencia, salida_grafico]
        boton.click(fn=procesar_reclamo, inputs=entrada, outputs=salidas)
        entrada.submit(fn=procesar_reclamo, inputs=entrada, outputs=salidas)

    return demo

if __name__ == "__main__":
    # Render proporciona PORT. En producción no necesitamos share=True.
    app = construir_interfaz()
    app.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", "10000")),
        share=False,
        show_error=True,
    )
