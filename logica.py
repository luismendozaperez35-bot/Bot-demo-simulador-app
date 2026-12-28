# -*- coding: utf-8 -*-
"""
Lógica pura del demo (sin Streamlit ni red): indicadores, lectura educativa,
calculadora de comisiones y datos de ejemplo. Se puede probar sola.
"""
import random

import pandas as pd

ZONA_HORARIA = "America/Mexico_City"


# ───────────────────────── Indicadores ─────────────────────────
def ema(serie: pd.Series, periodos: int) -> pd.Series:
    """Media móvil exponencial."""
    return serie.ewm(span=periodos, adjust=False).mean()


def rsi(serie: pd.Series, periodos: int = 14) -> pd.Series:
    """RSI de Wilder (0 a 100)."""
    cambio = serie.diff()
    ganancia = cambio.clip(lower=0).ewm(alpha=1 / periodos, adjust=False).mean()
    perdida = (-cambio.clip(upper=0)).ewm(alpha=1 / periodos, adjust=False).mean()
    rs = ganancia / perdida.where(perdida != 0)
    valor = 100 - 100 / (1 + rs)
    valor = valor.where(perdida != 0, 100.0)                      # sin pérdidas -> 100
    valor = valor.where(~((perdida == 0) & (ganancia == 0)), 50.0)  # serie plana -> 50
    return valor


# ───────────────────────── Lectura educativa ─────────────────────────
UMBRAL_CAMBIO_24H = 0.5  # % mínimo de movimiento en 24 h para hablar de tendencia


def lectura(serie: pd.Series) -> dict:
    """
    Resume qué muestran los indicadores. NO es una recomendación de compra o venta
    ni una probabilidad de acierto: solo describe el estado del mercado.
    Necesita al menos 49 cierres horarios.
    """
    if len(serie) < 49:
        raise ValueError("Se necesitan al menos 49 velas de 1 hora")

    ema12 = float(ema(serie, 12).iloc[-1])
    ema48 = float(ema(serie, 48).iloc[-1])
    cambio_24h = (float(serie.iloc[-1]) / float(serie.iloc[-25]) - 1) * 100
    rsi14 = float(rsi(serie).iloc[-1])

    if ema12 > ema48 and cambio_24h >= UMBRAL_CAMBIO_24H:
        estado = "ALCISTA"
    elif ema12 < ema48 and cambio_24h <= -UMBRAL_CAMBIO_24H:
        estado = "BAJISTA"
    else:
        estado = "NEUTRAL"

    if rsi14 >= 70:
        zona_rsi = "zona de sobrecompra (suele llamarse así por encima de 70)"
    elif rsi14 <= 30:
        zona_rsi = "zona de sobreventa (suele llamarse así por debajo de 30)"
    else:
        zona_rsi = "zona media (entre 30 y 70)"

    razones = [
        ("La media de 12 h (EMA12) está por encima de la de 48 h (EMA48)."
         if ema12 > ema48 else
         "La media de 12 h (EMA12) está por debajo de la de 48 h (EMA48)."),
        f"Cambio en 24 h: {cambio_24h:+.2f} %.",
        f"RSI de 14 horas: {rsi14:.0f}, {zona_rsi}.",
    ]
    return {
        "estado": estado,
        "ema12": ema12,
        "ema48": ema48,
        "cambio_24h": cambio_24h,
        "rsi": rsi14,
        "razones": razones,
    }


# ───────────────────────── Calculadora de comisiones ─────────────────────────
def calcular_comisiones(tp_pct: float, sl_pct: float, comision_lado_pct: float) -> dict:
    """
    Con comisión en cada lado (compra y venta):
      - llegar al TP rinde tp - 2*comisión
      - llegar al SL cuesta sl + 2*comisión
      - % de aciertos para empatar = pérdida_sl / (ganancia_tp + pérdida_sl)
    Simplificado: ignora el deslizamiento y las salidas por tiempo.
    """
    ida_y_vuelta = 2 * comision_lado_pct
    tp_neto = tp_pct - ida_y_vuelta
    sl_neto = -(sl_pct + ida_y_vuelta)
    empate = None
    if tp_neto > 0:
        empate = (-sl_neto) / (tp_neto - sl_neto) * 100
    return {
        "ida_y_vuelta": ida_y_vuelta,
        "tp_neto": tp_neto,
        "sl_neto": sl_neto,
        "empate_pct_aciertos": empate,
    }


def resultado_por_operacion(pct_aciertos: float, tp_neto: float, sl_neto: float) -> float:
    """Resultado medio por operación (en %) si un % de las veces llega al TP y el resto al SL."""
    p = pct_aciertos / 100
    return p * tp_neto + (1 - p) * sl_neto


# ───────────────────────── Datos de ejemplo (sin red) ─────────────────────────
def datos_ejemplo(precio_base: float, dias: int = 14, semilla: int = 7) -> pd.Series:
    """
    Serie horaria inventada (caminata aleatoria con semilla fija) para que el demo
    nunca se rompa si las fuentes de datos no responden. NO son precios reales.
    """
    azar = random.Random(semilla)
    n = dias * 24
    fin = pd.Timestamp.now(tz=ZONA_HORARIA).floor("h")
    indice = pd.date_range(end=fin, periods=n, freq="1h")
    precio = precio_base
    valores = []
    for _ in range(n):
        precio *= 1 + azar.gauss(0.0002, 0.006)
        valores.append(precio)
    return pd.Series(valores, index=indice, name="precio")
