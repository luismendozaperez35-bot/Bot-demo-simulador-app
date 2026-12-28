# -*- coding: utf-8 -*-
"""
DEMO GRATIS · Simulador educativo de señales cripto (BTC / ETH en MXN)

Versión pequeña y de SOLO LECTURA: no opera, no pide llaves ni secretos y no
se conecta a ninguna cuenta. Usa datos públicos (Bitso y CoinGecko).
Herramienta educativa: no es asesoría financiera ni promete ganancias.
"""
import pandas as pd
import requests
import streamlit as st

from logica import (
    ZONA_HORARIA,
    calcular_comisiones,
    datos_ejemplo,
    ema,
    lectura,
    resultado_por_operacion,
    rsi,
)

# ───────────────────────── Textos editables ─────────────────────────
NOMBRE_CURSO = "CURSO PRÁCTICO DE PYTHON CON DATOS DEL MERCADO (CÓDIGO EDUCATIVO)"
AUTOR = "santiago uriel mendez arriaga"
URL_COMPRA = "https://pay.hotmart.com/F106768008X?checkoutMode=10&off=2wcm7ibr"
URL_WEB = "https://botsenalescriptointeligente.netlify.app/"

# Revisa esta lista: debe decir solo lo que de verdad trae el producto que vendes.
INCLUYE = [
    "Señales de compra, venta o espera para BTC y ETH en pesos mexicanos, con precios de Bitso.",
    "Avisos por Telegram con una opinión del mercado en lenguaje sencillo.",
    "Segunda opinión de IA (Groq) que puede bloquear una señal dudosa.",
    "Registro de resultados de cada señal a 1, 4 y 24 horas, para medir aciertos con datos propios.",
    "Simulación de objetivo y límite de pérdida (TP / SL) con comisiones incluidas.",
    "Panel en Streamlit y un proceso que corre por su cuenta en un servidor.",
    "Todo arranca en simulación: sin dinero real hasta que tú decidas lo contrario.",
]

MONEDAS = {
    "BTC": {"book": "btc_mxn", "coingecko": "bitcoin", "precio_ejemplo": 1_500_000.0},
    "ETH": {"book": "eth_mxn", "coingecko": "ethereum", "precio_ejemplo": 55_000.0},
}
CABECERAS = {"User-Agent": "demo-educativo-senales/1.0"}

st.set_page_config(
    page_title="Demo gratis · Simulador de señales cripto",
    page_icon="📈",
    layout="centered",
)


# ───────────────────────── Datos (con caché compartida) ─────────────────────────
# Las funciones con caché LANZAN la excepción si algo falla: así un fallo de red
# no se queda guardado en la caché. Más abajo se atrapa y se usan datos de ejemplo.
@st.cache_data(ttl=20, show_spinner=False)
def _ticker_bitso(book: str) -> dict:
    r = requests.get("https://api.bitso.com/v3/ticker/", params={"book": book},
                     headers=CABECERAS, timeout=8)
    r.raise_for_status()
    p = r.json()["payload"]
    return {"ultimo": float(p["last"]), "max": float(p["high"]), "min": float(p["low"])}


@st.cache_data(ttl=1800, show_spinner=False)
def _velas_coingecko(coin_id: str, dias: int) -> pd.Series:
    r = requests.get(
        f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart",
        params={"vs_currency": "mxn", "days": dias},
        headers=CABECERAS, timeout=12,
    )
    r.raise_for_status()
    df = pd.DataFrame(r.json()["prices"], columns=["t", "precio"])
    df["t"] = pd.to_datetime(df["t"], unit="ms", utc=True).dt.tz_convert(ZONA_HORARIA)
    serie = df.set_index("t")["precio"].resample("1h").last().dropna()
    if len(serie) < 60:
        raise ValueError("CoinGecko devolvió muy pocas velas")
    return serie


def cargar_datos(simbolo: str):
    """Devuelve (serie_horaria, precio_actual, es_ejemplo)."""
    cfg = MONEDAS[simbolo]
    try:
        serie = _velas_coingecko(cfg["coingecko"], 14)
    except Exception:
        return datos_ejemplo(cfg["precio_ejemplo"]), None, True
    try:
        precio = _ticker_bitso(cfg["book"])["ultimo"]
    except Exception:
        precio = float(serie.iloc[-1])
    return serie, precio, False


def pesos(valor: float) -> str:
    return f"${valor:,.0f}"


# ───────────────────────── Encabezado ─────────────────────────
st.title("📈 Demo gratis")
st.caption("Simulador educativo de señales · BTC y ETH en pesos (MXN)")
st.warning(
    "Demo educativo y de solo lectura: no opera ni pide llaves. No es asesoría financiera "
    "ni promete ganancias. Operar señales de pocas horas puede perder dinero."
)

tab_panel, tab_comisiones, tab_premium = st.tabs(["📊 Panel", "💸 Comisiones", "⭐ Versión premium"])

# ───────────────────────── Pestaña 1: panel ─────────────────────────
with tab_panel:
    simbolo = st.radio("Moneda", list(MONEDAS), horizontal=True)
    serie, precio, es_ejemplo = cargar_datos(simbolo)

    if es_ejemplo:
        st.info(
            "Ahora mismo no pude conectar con las fuentes de datos, así que muestro "
            "**datos de ejemplo** (no son precios reales). Vuelve a cargar la página en un minuto."
        )

    info = lectura(serie)
    col1, col2, col3 = st.columns(3)
    col1.metric("Precio (ejemplo)" if es_ejemplo else "Precio", pesos(precio if precio else float(serie.iloc[-1])))
    col2.metric("Cambio 24 h", f"{info['cambio_24h']:+.2f} %")
    col3.metric("RSI (14 h)", f"{info['rsi']:.0f}")

    texto = "\n".join(f"- {linea}" for linea in info["razones"])
    if info["estado"] == "ALCISTA":
        st.success(f"**Lectura educativa: ALCISTA**\n\n{texto}")
    elif info["estado"] == "BAJISTA":
        st.error(f"**Lectura educativa: BAJISTA**\n\n{texto}")
    else:
        st.info(f"**Lectura educativa: NEUTRAL**\n\n{texto}")
    st.caption(
        "La lectura describe lo que muestran los indicadores. No es una recomendación de "
        "compra o venta ni una probabilidad de acierto."
    )

    grafica = pd.DataFrame({
        "Precio": serie,
        "EMA12": ema(serie, 12),
        "EMA48": ema(serie, 48),
    })
    st.subheader("Últimos 14 días (velas de 1 hora)")
    st.line_chart(grafica, height=300)
    st.subheader("RSI")
    st.line_chart(rsi(serie).tail(168), height=140)

    hora = serie.index[-1].strftime("%d/%m %H:%M")
    fuente = "datos de ejemplo" if es_ejemplo else "Bitso (precio) y CoinGecko (velas de 1 h)"
    st.caption(f"Fuente: {fuente}. Última vela: {hora} (hora de México).")

# ───────────────────────── Pestaña 2: comisiones ─────────────────────────
with tab_comisiones:
    st.subheader("¿Cuántas veces hay que acertar para no perder?")
    st.write(
        "Cada compra y cada venta cobran comisión. Mueve los números y mira cómo cambia "
        "el porcentaje de aciertos que necesitas solo para empatar."
    )
    c1, c2, c3 = st.columns(3)
    tp = c1.number_input("Objetivo (TP) %", min_value=0.5, max_value=20.0, value=5.0, step=0.5)
    sl = c2.number_input("Límite (SL) %", min_value=0.2, max_value=10.0, value=1.0, step=0.2)
    comision = c3.number_input("Comisión por lado %", min_value=0.0, max_value=2.0, value=0.78, step=0.01)
    st.caption(
        "0.78 % es la comisión taker de Bitso con menos de 20,000 MXN de volumen al mes; "
        "revisa la tabla vigente de tu cuenta."
    )

    calc = calcular_comisiones(tp, sl, comision)
    m1, m2 = st.columns(2)
    m1.metric("Comisión ida y vuelta", f"{calc['ida_y_vuelta']:.2f} %")
    m2.metric("Si llega al objetivo (neto)", f"{calc['tp_neto']:+.2f} %")
    m3, m4 = st.columns(2)
    m3.metric("Si llega al límite (neto)", f"{calc['sl_neto']:+.2f} %")
    if calc["empate_pct_aciertos"] is None:
        m4.metric("Aciertos para empatar", "Imposible")
        st.error("Con estos valores la comisión se come el objetivo: ni acertando siempre ganarías.")
    else:
        m4.metric("Aciertos para empatar", f"{calc['empate_pct_aciertos']:.1f} %")

    st.divider()
    st.subheader("Prueba un ejemplo")
    aciertos = st.slider("Si el ___ % de las operaciones llega al objetivo y el resto al límite",
                         min_value=0, max_value=100, value=50, step=1)
    monto = st.number_input("Monto por operación (MXN)", min_value=100.0, max_value=100000.0,
                            value=1000.0, step=100.0)
    medio = resultado_por_operacion(aciertos, calc["tp_neto"], calc["sl_neto"])
    st.metric(
        "Resultado medio por operación",
        f"{medio:+.2f} %",
        delta=f"{monto * medio / 100:+,.0f} MXN con {monto:,.0f} MXN",
        delta_color="off",
    )
    st.caption(
        "Ejemplo simplificado para aprender: ignora el deslizamiento del precio y las salidas "
        "por tiempo. No es una predicción de lo que te pasaría."
    )

# ───────────────────────── Pestaña 3: versión premium ─────────────────────────
with tab_premium:
    st.subheader("⭐ Versión premium")
    st.write(
        "Lo que acabas de ver es una versión pequeña y de solo lectura. La **versión premium** "
        "es el código completo (educativo) y trae:"
    )
    st.markdown("\n".join(f"- {linea}" for linea in INCLUYE))
    st.link_button("🌐 Conocer la versión premium en mi página web", URL_WEB)
    st.link_button("🛒 Ir al curso con el código educativo", URL_COMPRA)
    st.caption(f"{NOMBRE_CURSO} · Autor: {AUTOR}")
    st.warning(
        "Herramienta educativa. No es asesoría financiera, no promete ganancias, y operar "
        "señales de pocas horas puede perder dinero."
    )
