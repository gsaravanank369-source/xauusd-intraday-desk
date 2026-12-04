import datetime as dt
from zoneinfo import ZoneInfo
import re
import requests
import numpy as np
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# ==============================================================================
# PAGE CONFIG & FUTURISTIC GLASSMORPHIC STYLING
# ==============================================================================
st.set_page_config(
    page_title="XAUUSD Quant & Macro HUD",
    page_icon="🥇",
    layout="wide",
    initial_sidebar_state="expanded",
)

MYT = ZoneInfo("Asia/Kuala_Lumpur")

st.markdown(
    """
    <style>
    /* Deep Space Futuristic Background */
    .stApp {
        background: radial-gradient(circle at 15% 10%, rgba(14, 165, 233, 0.09) 0%, transparent 40%),
                    radial-gradient(circle at 85% 15%, rgba(245, 158, 11, 0.08) 0%, transparent 40%),
                    linear-gradient(180deg, #050811 0%, #090f1d 100%);
        color: #e2e8f0;
    }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #070b16 0%, #0b1222 100%);
        border-right: 1px solid rgba(56, 189, 248, 0.16);
    }

    /* Futuristic HUD Header Bar */
    .hud-header {
        background: rgba(15, 23, 42, 0.65);
        backdrop-filter: blur(14px);
        border: 1px solid rgba(56, 189, 248, 0.22);
        border-radius: 14px;
        padding: 14px 20px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
    }
    .hud-title {
        font-size: 1.55rem;
        font-weight: 800;
        letter-spacing: 0.4px;
        background: linear-gradient(90deg, #facc15 0%, #38bdf8 60%, #a855f7 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .hud-pill {
        display: inline-block;
        padding: 4px 11px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background: rgba(56, 189, 248, 0.12);
        border: 1px solid rgba(56, 189, 248, 0.35);
        color: #7dd3fc;
        margin-left: 6px;
    }

    /* Signal HUD Banners */
    .signal-bull, .signal-bear, .signal-wait {
        backdrop-filter: blur(16px);
        border-radius: 16px;
        padding: 20px 24px;
        margin-bottom: 16px;
        position: relative;
        overflow: hidden;
    }
    .signal-bull {
        background: linear-gradient(135deg, rgba(6, 78, 59, 0.62) 0%, rgba(15, 23, 42, 0.85) 100%);
        border: 1px solid rgba(34, 197, 94, 0.65);
        box-shadow: 0 0 28px rgba(34, 197, 94, 0.18);
        color: #ecfdf5;
    }
    .signal-bear {
        background: linear-gradient(135deg, rgba(127, 29, 29, 0.62) 0%, rgba(15, 23, 42, 0.85) 100%);
        border: 1px solid rgba(239, 68, 68, 0.65);
        box-shadow: 0 0 28px rgba(239, 68, 68, 0.18);
        color: #fef2f2;
    }
    .signal-wait {
        background: linear-gradient(135deg, rgba(120, 53, 15, 0.58) 0%, rgba(15, 23, 42, 0.85) 100%);
        border: 1px solid rgba(245, 158, 11, 0.65);
        box-shadow: 0 0 28px rgba(245, 158, 11, 0.15);
        color: #fffbeb;
    }
    .conf-bar-bg {
        width: 160px;
        height: 7px;
        background: rgba(255, 255, 255, 0.12);
        border-radius: 999px;
        margin-top: 6px;
        margin-left: auto;
        overflow: hidden;
    }

    /* Glassmorphic Intermarket & Macro Cards */
    .glass-card {
        background: rgba(15, 23, 42, 0.62);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 10px;
        transition: border-color 0.2s ease, transform 0.2s ease;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
    }
    .glass-card:hover {
        border-color: rgba(56, 189, 248, 0.45);
    }
    .card-label {
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        color: #94a3b8;
        font-weight: 600;
    }
    .card-price {
        font-size: 1.65rem;
        font-weight: 800;
        color: #f8fafc;
        margin: 4px 0;
        font-variant-numeric: tabular-nums;
    }
    .badge-up {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 700;
        background: rgba(34, 197, 94, 0.16);
        color: #4ade80;
        border: 1px solid rgba(34, 197, 94, 0.35);
    }
    .badge-down {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 700;
        background: rgba(239, 68, 68, 0.16);
        color: #f87171;
        border: 1px solid rgba(239, 68, 68, 0.35);
    }
    .badge-flat {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 700;
        background: rgba(148, 163, 184, 0.16);
        color: #cbd5e1;
        border: 1px solid rgba(148, 163, 184, 0.3);
    }
    .impact-line {
        font-size: 0.80rem;
        color: #cbd5e1;
        margin-top: 8px;
    }
    .section-title {
        font-size: 1.15rem;
        font-weight: 700;
        letter-spacing: 0.3px;
        color: #f1f5f9;
        border-left: 3px solid #38bdf8;
        padding-left: 10px;
        margin: 14px 0 10px 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# SESSION & TIME HELPERS (MYT GMT+8, 12-HOUR FORMAT)
# ==============================================================================
def get_myt_now() -> dt.datetime:
    return dt.datetime.now(MYT)


def get_trading_session(myt_now: dt.datetime) -> str:
    h = myt_now.hour
    if 8 <= h < 15:
        return "Asian Session (Tokyo/SG)"
    elif 15 <= h < 20:
        return "London Session"
    elif 20 <= h < 24:
        return "London / NY Overlap (High Volatility)"
    elif 0 <= h < 5:
        return "New York Session"
    else:
        return "Rollover / Pre-Asian"


# ==============================================================================
# OPEN-SOURCE DATA FETCHERS (ZERO API KEYS)
# ==============================================================================
@st.cache_data(ttl=120)
def fetch_ohlcv(ticker: str, interval: str, period: str) -> pd.DataFrame:
    """Fetch OHLCV from Yahoo Finance (no API key required) and convert index to MYT."""
    try:
        df = yf.download(
            ticker,
            period=period,
            interval=interval,
            progress=False,
            auto_adjust=False,
            threads=False,
        )
        if df is None or df.empty:
            return pd.DataFrame()
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[["Open", "High", "Low", "Close", "Volume"]].dropna(subset=["Open", "High", "Low", "Close"])
        if df.index.tz is None:
            df.index = df.index.tz_localize("UTC")
        df.index = df.index.tz_convert(MYT)
        return df
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=120)
def fetch_live_spot_basis() -> float | None:
    """Estimate live Spot (XAUUSD=X) minus Futures (GC=F) basis in USD."""
    df_spot = fetch_ohlcv("XAUUSD=X", interval="15m", period="1d")
    df_fut = fetch_ohlcv("GC=F", interval="15m", period="1d")
    if not df_spot.empty and not df_fut.empty:
        return round(float(df_spot["Close"].iloc[-1]) - float(df_fut["Close"].iloc[-1]), 2)
    return None


@st.cache_data(ttl=120)
def fetch_xauusd_timeframes(gold_ticker: str, price_offset: float = 0.0) -> dict[str, pd.DataFrame]:
    """Fetch 15m, 30m, 1h natively and resample 1h -> 4h cleanly, applying optional spot offset."""
    df_15m = fetch_ohlcv(gold_ticker, interval="15m", period="5d")
    df_30m = fetch_ohlcv(gold_ticker, interval="30m", period="10d")
    df_1h = fetch_ohlcv(gold_ticker, interval="1h", period="30d")

    def apply_offset(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or price_offset == 0.0:
            return df
        shifted = df.copy()
        for col in ("Open", "High", "Low", "Close"):
            shifted[col] = shifted[col] + price_offset
        return shifted

    df_15m = apply_offset(df_15m)
    df_30m = apply_offset(df_30m)
    df_1h = apply_offset(df_1h)

    df_4h = pd.DataFrame()
    if not df_1h.empty:
        df_4h = (
            df_1h.resample("4h")
            .agg(
                {
                    "Open": "first",
                    "High": "max",
                    "Low": "min",
                    "Close": "last",
                    "Volume": "sum",
                }
            )
            .dropna(subset=["Open", "High", "Low", "Close"])
        )

    return {
        "15m": df_15m,
        "30m": df_30m,
        "1h": df_1h,
        "4h": df_4h,
    }


@st.cache_data(ttl=120)
def fetch_macro_assets() -> dict[str, dict]:
    """Fetch DXY, S&P 500, US 10Y Yield, and WTI Oil from Yahoo Finance."""
    assets = {
        "DXY (US Dollar)": {"tickers": ["DX-Y.NYB", "UUP"]},
        "S&P 500": {"tickers": ["^GSPC"]},
        "US 10Y Yield": {"tickers": ["^TNX"]},
        "WTI Crude Oil": {"tickers": ["CL=F"]},
    }
    results = {}
    for name, cfg in assets.items():
        df = pd.DataFrame()
        used_ticker = cfg["tickers"][0]
        for t in cfg["tickers"]:
            df = fetch_ohlcv(t, interval="1h", period="10d")
            if not df.empty and len(df) >= 5:
                used_ticker = t
                break
        if df.empty:
            results[name] = {
                "ticker": used_ticker,
                "price": None,
                "chg_pct": 0.0,
                "trend": "Unavailable",
                "gold_impact": "Neutral",
                "df": df,
            }
            continue

        last_close = float(df["Close"].iloc[-1])
        prev_close = float(df["Close"].iloc[-24]) if len(df) >= 24 else float(df["Close"].iloc[0])
        chg_pct = ((last_close - prev_close) / prev_close) * 100 if prev_close else 0.0
        ema20 = df["Close"].ewm(span=20, adjust=False).mean().iloc[-1]
        trend = "Bullish" if last_close > ema20 and chg_pct > 0.05 else ("Bearish" if last_close < ema20 and chg_pct < -0.05 else "Neutral")

        if name in ("DXY (US Dollar)", "US 10Y Yield"):
            if trend == "Bullish":
                gold_impact = "Bearish for Gold"
            elif trend == "Bearish":
                gold_impact = "Bullish for Gold"
            else:
                gold_impact = "Neutral"
        elif name == "WTI Crude Oil":
            if trend == "Bullish":
                gold_impact = "Bullish (Inflation)"
            elif trend == "Bearish":
                gold_impact = "Bearish (Disinflation)"
            else:
                gold_impact = "Neutral"
        else:
            if trend == "Bearish":
                gold_impact = "Bullish (Risk-Off)"
            elif trend == "Bullish":
                gold_impact = "Bearish (Risk-On)"
            else:
                gold_impact = "Neutral"

        results[name] = {
            "ticker": used_ticker,
            "price": last_close,
            "chg_pct": chg_pct,
            "trend": trend,
            "gold_impact": gold_impact,
            "df": df,
        }
    return results


@st.cache_data(ttl=1800)
def fetch_fred_csv(series_id: str) -> pd.DataFrame:
    """Download public CSV directly from St. Louis Fed FRED (no API key required)."""
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    try:
        df = pd.read_csv(url)
        date_col = df.columns[0]
        val_col = df.columns[1]
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
        df = df.dropna().sort_values(date_col).reset_index(drop=True)
        df.columns = ["date", "value"]
        return df
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=1800)
def fetch_us_macro_fred() -> dict:
    """Pull latest US NFP, Unemployment Rate, Real GDP Growth, Headline PCE, and Core PCE + history from FRED."""
    payems = fetch_fred_csv("PAYEMS")
    unrate = fetch_fred_csv("UNRATE")
    gdp = fetch_fred_csv("A191RL1Q225SBEA")
    pce = fetch_fred_csv("PCEPI")
    core_pce = fetch_fred_csv("PCEPILFE")

    out = {}

    if len(payems) >= 2:
        payems_hist = payems.copy()
        payems_hist["change"] = payems_hist["value"].diff()
        payems_hist = payems_hist.dropna().tail(18).reset_index(drop=True)
        nfp_diff = float(payems_hist["change"].iloc[-1])
        nfp_prev_diff = float(payems_hist["change"].iloc[-2]) if len(payems_hist) >= 2 else None
        out["NFP"] = {
            "latest": nfp_diff,
            "previous": nfp_prev_diff,
            "date": payems["date"].iloc[-1].strftime("%Y-%m-%d"),
            "unit": "K jobs",
            "series": payems_hist[["date", "change"]].rename(columns={"change": "value"}),
        }

    if not unrate.empty:
        out["UNRATE"] = {
            "latest": float(unrate["value"].iloc[-1]),
            "previous": float(unrate["value"].iloc[-2]) if len(unrate) >= 2 else None,
            "date": unrate["date"].iloc[-1].strftime("%Y-%m-%d"),
            "unit": "%",
            "series": unrate.tail(18).reset_index(drop=True),
        }

    if not gdp.empty:
        out["GDP"] = {
            "latest": float(gdp["value"].iloc[-1]),
            "previous": float(gdp["value"].iloc[-2]) if len(gdp) >= 2 else None,
            "date": gdp["date"].iloc[-1].strftime("%Y-%m-%d"),
            "unit": "% QoQ Ann.",
            "series": gdp.tail(12).reset_index(drop=True),
        }

    if len(pce) >= 13:
        pce_yoy = ((float(pce["value"].iloc[-1]) / float(pce["value"].iloc[-13])) - 1.0) * 100
        pce_mom = ((float(pce["value"].iloc[-1]) / float(pce["value"].iloc[-2])) - 1.0) * 100
        out["PCE"] = {
            "yoy": pce_yoy,
            "mom": pce_mom,
            "date": pce["date"].iloc[-1].strftime("%Y-%m-%d"),
        }

    if len(core_pce) >= 13:
        cpce_hist = core_pce.copy()
        cpce_hist["yoy"] = cpce_hist["value"].pct_change(12) * 100.0
        cpce_hist = cpce_hist.dropna().tail(18).reset_index(drop=True)
        cpce_yoy = float(cpce_hist["yoy"].iloc[-1])
        cpce_mom = ((float(core_pce["value"].iloc[-1]) / float(core_pce["value"].iloc[-2])) - 1.0) * 100
        out["CORE_PCE"] = {
            "yoy": cpce_yoy,
            "mom": cpce_mom,
            "date": core_pce["date"].iloc[-1].strftime("%Y-%m-%d"),
            "series": cpce_hist[["date", "yoy"]].rename(columns={"yoy": "value"}),
        }

    return out


@st.cache_data(ttl=900)
def fetch_economic_calendar() -> pd.DataFrame:
    """Fetch public weekly USD economic calendar JSON (12-hour MYT format, no API key required)."""
    url = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
    rows = []
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            for item in data:
                if item.get("country") == "USD" and item.get("impact") in ("High", "Medium"):
                    dt_str = item.get("date", "")
                    try:
                        dt_parsed = pd.to_datetime(dt_str).tz_convert(MYT).strftime("%Y-%m-%d %I:%M %p MYT")
                    except Exception:
                        dt_parsed = dt_str
                    imp = item.get("impact", "")
                    imp_badge = "🔴 High" if imp == "High" else "🟠 Medium"
                    rows.append(
                        {
                            "Time (MYT)": dt_parsed,
                            "Event": item.get("title", ""),
                            "Impact": imp_badge,
                            "Actual": item.get("actual", "") or "—",
                            "Forecast": item.get("forecast", "") or "—",
                            "Previous": item.get("previous", "") or "—",
                        }
                    )
    except Exception:
        pass
    return pd.DataFrame(rows)


def extract_nfp_from_calendar(econ_cal: pd.DataFrame) -> tuple[float, float]:
    """Extract NFP Forecast and Actual (in K jobs) from calendar if present."""
    default_f, default_a = 180.0, 180.0
    if econ_cal.empty:
        return default_f, default_a
    nfp_rows = econ_cal[econ_cal["Event"].str.contains("Non-Farm", case=False, na=False)]
    if nfp_rows.empty:
        return default_f, default_a
    row = nfp_rows.iloc[0]

    def parse_k(val: str) -> float | None:
        if not val or val == "—":
            return None
        m = re.search(r"(-?\d+(?:\.\d+)?)", str(val).replace(",", ""))
        return float(m.group(1)) if m else None

    f_val = parse_k(row.get("Forecast", ""))
    a_val = parse_k(row.get("Actual", ""))
    forecast_k = f_val if f_val is not None else default_f
    actual_k = a_val if a_val is not None else forecast_k
    return forecast_k, actual_k


# ==============================================================================
# TECHNICAL & SMC / MLSR ANALYSIS ENGINE
# ==============================================================================
def compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(window=period).mean()
    loss = (-delta.clip(upper=0)).rolling(window=period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def analyze_timeframe(df: pd.DataFrame, tf_label: str) -> dict:
    """Compute EMA20/50, RSI, Swing High/Low (MLSR), and Buy/Sell Volume Delta."""
    if df.empty or len(df) < 30:
        return {
            "tf": tf_label,
            "bias": "WAIT",
            "score": 0,
            "close": None,
            "ema20": None,
            "ema50": None,
            "rsi": None,
            "swing_high": None,
            "swing_low": None,
            "buy_vol_pct": 50.0,
            "structure": "Insufficient Data",
        }

    work = df.copy()
    work["EMA20"] = work["Close"].ewm(span=20, adjust=False).mean()
    work["EMA50"] = work["Close"].ewm(span=50, adjust=False).mean()
    work["RSI"] = compute_rsi(work["Close"], 14)

    close = float(work["Close"].iloc[-1])
    ema20 = float(work["EMA20"].iloc[-1])
    ema50 = float(work["EMA50"].iloc[-1])
    rsi = float(work["RSI"].iloc[-1]) if pd.notna(work["RSI"].iloc[-1]) else 50.0

    recent = work.tail(20)
    swing_high = float(recent["High"].max())
    swing_low = float(recent["Low"].min())

    if len(work) >= 20:
        h1 = float(work["High"].iloc[-10:].max())
        h0 = float(work["High"].iloc[-20:-10].max())
        l1 = float(work["Low"].iloc[-10:].min())
        l0 = float(work["Low"].iloc[-20:-10].min())
        if h1 > h0 and l1 > l0:
            structure = "HH / HL (Bullish BOS)"
        elif h1 < h0 and l1 < l0:
            structure = "LH / LL (Bearish BOS)"
        else:
            structure = "Range / Consolidation"
    else:
        structure = "Neutral"

    rng = (recent["High"] - recent["Low"]).replace(0, np.nan)
    buy_ratio = ((recent["Close"] - recent["Low"]) / rng).fillna(0.5).clip(0, 1)
    vols = recent["Volume"].replace(0, 1)
    buy_vol = float((vols * buy_ratio).sum())
    total_vol = float(vols.sum())
    buy_vol_pct = (buy_vol / total_vol) * 100 if total_vol > 0 else 50.0

    score = 0
    if close > ema20 > ema50:
        score += 40
    elif close < ema20 < ema50:
        score -= 40
    elif close > ema20:
        score += 15
    elif close < ema20:
        score -= 15

    if "Bullish" in structure:
        score += 25
    elif "Bearish" in structure:
        score -= 25

    if 55 <= rsi < 75:
        score += 20
    elif 25 < rsi <= 45:
        score -= 20

    if buy_vol_pct >= 55:
        score += 15
    elif buy_vol_pct <= 45:
        score -= 15

    if score >= 50:
        bias = "STRONG BULLISH"
    elif score <= -50:
        bias = "STRONG BEARISH"
    else:
        bias = "WAIT"

    return {
        "tf": tf_label,
        "bias": bias,
        "score": score,
        "close": close,
        "ema20": ema20,
        "ema50": ema50,
        "rsi": rsi,
        "swing_high": swing_high,
        "swing_low": swing_low,
        "buy_vol_pct": buy_vol_pct,
        "structure": structure,
        "df": work,
    }


def compute_overall_prediction(
    tf_results: dict[str, dict],
    macro_assets: dict[str, dict],
    nfp_bias: str,
) -> dict:
    """Combine 4h/1h/30m/15m technicals + DXY/Yield/Oil/SP500 + NFP rule."""
    weights = {"4h": 0.20, "1h": 0.30, "30m": 0.25, "15m": 0.25}
    tech_score = sum(tf_results[tf]["score"] * w for tf, w in weights.items())

    macro_score = 0
    dxy_imp = macro_assets.get("DXY (US Dollar)", {}).get("gold_impact", "Neutral")
    tnx_imp = macro_assets.get("US 10Y Yield", {}).get("gold_impact", "Neutral")
    oil_imp = macro_assets.get("WTI Crude Oil", {}).get("gold_impact", "Neutral")

    if "Bullish" in dxy_imp:
        macro_score += 12
    elif "Bearish" in dxy_imp:
        macro_score -= 12

    if "Bullish" in tnx_imp:
        macro_score += 10
    elif "Bearish" in tnx_imp:
        macro_score -= 10

    if "Bullish" in oil_imp:
        macro_score += 8
    elif "Bearish" in oil_imp:
        macro_score -= 8

    nfp_score = 0
    if "RISE" in nfp_bias or "BULLISH" in nfp_bias:
        nfp_score = 15
    elif "FALL" in nfp_bias or "BEARISH" in nfp_bias:
        nfp_score = -15

    total_raw = tech_score * 0.65 + (macro_score + nfp_score) * 0.80
    confidence = min(98, max(20, int(abs(total_raw) + 35)))

    s_1h = tf_results["1h"]["score"]
    s_15m = tf_results["15m"]["score"]
    aligned = (s_1h > 15 and s_15m > 15) or (s_1h < -15 and s_15m < -15)

    if total_raw >= 35 and aligned and confidence >= 70:
        signal = "STRONG BULLISH"
        edge = "BUY BIAS"
        action = "LOOK FOR LONGS ON RETEST / DISCOUNT"
    elif total_raw <= -35 and aligned and confidence >= 70:
        signal = "STRONG BEARISH"
        edge = "SELL BIAS"
        action = "LOOK FOR SHORTS ON RETEST / PREMIUM"
    else:
        signal = "WAIT"
        if total_raw > 12:
            edge = "BUY BIAS"
            action = "LOOK FOR LONGS AFTER M15/M5 CONFIRMATION"
        elif total_raw < -12:
            edge = "SELL BIAS"
            action = "LOOK FOR SHORTS AFTER M15/M5 CONFIRMATION"
        else:
            edge = "NEUTRAL"
            action = "CAPITAL PRESERVATION — NO CLEAR EDGE"

    return {
        "signal": signal,
        "edge": edge,
        "action": action,
        "confidence": confidence,
        "tech_score": round(tech_score, 1),
        "macro_score": macro_score,
        "nfp_score": nfp_score,
    }


def make_tf_chart(tf_res: dict, height: int = 410) -> go.Figure:
    """Create a futuristic dark-space candlestick + EMA20/50 + MLSR level chart in 12h MYT format."""
    df = tf_res.get("df", pd.DataFrame())
    tf_label = tf_res["tf"]
    if df.empty:
        fig = go.Figure()
        fig.update_layout(
            title=f"XAUUSD {tf_label} — No data available",
            height=height,
            template="plotly_dark",
            paper_bgcolor="rgba(11, 17, 32, 0.55)",
            plot_bgcolor="rgba(5, 8, 17, 0.85)",
        )
        return fig

    plot_df = df.tail(80)
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.78, 0.22],
    )

    fig.add_trace(
        go.Candlestick(
            x=plot_df.index,
            open=plot_df["Open"],
            high=plot_df["High"],
            low=plot_df["Low"],
            close=plot_df["Close"],
            name="Price",
            increasing_line_color="#22c55e",
            decreasing_line_color="#ef4444",
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=plot_df["EMA20"],
            mode="lines",
            name="EMA 20",
            line=dict(color="#facc15", width=1.5),
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=plot_df["EMA50"],
            mode="lines",
            name="EMA 50",
            line=dict(color="#38bdf8", width=1.5),
        ),
        row=1,
        col=1,
    )

    if tf_res["swing_high"] is not None:
        fig.add_hline(
            y=tf_res["swing_high"],
            line_dash="dot",
            line_color="#f87171",
            annotation_text=f"Res {tf_res['swing_high']:.2f}",
            annotation_position="top left",
            row=1,
            col=1,
        )
    if tf_res["swing_low"] is not None:
        fig.add_hline(
            y=tf_res["swing_low"],
            line_dash="dot",
            line_color="#4ade80",
            annotation_text=f"Sup {tf_res['swing_low']:.2f}",
            annotation_position="bottom left",
            row=1,
            col=1,
        )

    vol_colors = ["#22c55e" if c >= o else "#ef4444" for o, c in zip(plot_df["Open"], plot_df["Close"])]
    fig.add_trace(
        go.Bar(
            x=plot_df.index,
            y=plot_df["Volume"],
            name="Volume",
            marker_color=vol_colors,
            opacity=0.65,
        ),
        row=2,
        col=1,
    )

    fig.update_layout(
        title=dict(
            text=f"XAUUSD {tf_label.upper()}  •  {tf_res['bias']}  (RSI {tf_res['rsi']:.1f} | {tf_res['structure']})",
            x=0.01,
            y=0.97,
            font=dict(size=13.5, color="#f1f5f9"),
        ),
        template="plotly_dark",
        paper_bgcolor="rgba(11, 17, 32, 0.55)",
        plot_bgcolor="rgba(5, 8, 17, 0.85)",
        height=height,
        margin=dict(l=10, r=10, t=72, b=10),
        xaxis_rangeslider_visible=False,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0.0,
            font=dict(size=11),
        ),
    )
    fig.update_xaxes(
        gridcolor="rgba(148, 163, 184, 0.08)",
        tickformat="%I:%M %p<br>%b %d",
    )
    fig.update_yaxes(gridcolor="rgba(148, 163, 184, 0.08)")
    return fig


def make_macro_chart(
    series_df: pd.DataFrame,
    title: str,
    y_label: str,
    chart_type: str = "bar",
    line_color: str = "#38bdf8",
    target_line: float | None = None,
    target_label: str = "",
    height: int = 290,
) -> go.Figure:
    """Create a futuristic dark-space Plotly trend chart for US Macro indicators."""
    fig = go.Figure()
    if series_df is None or series_df.empty:
        fig.update_layout(
            title=f"{title} — No data",
            template="plotly_dark",
            height=height,
            paper_bgcolor="rgba(11, 17, 32, 0.55)",
            plot_bgcolor="rgba(5, 8, 17, 0.85)",
        )
        return fig

    if chart_type == "bar":
        colors = ["#22c55e" if v >= 0 else "#ef4444" for v in series_df["value"]]
        fig.add_trace(
            go.Bar(
                x=series_df["date"],
                y=series_df["value"],
                marker_color=colors,
                name=y_label,
                text=[f"{v:+.1f}" for v in series_df["value"]],
                textposition="outside",
            )
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=series_df["date"],
                y=series_df["value"],
                mode="lines+markers",
                name=y_label,
                line=dict(color=line_color, width=2.4),
                marker=dict(size=6),
                fill="tozeroy",
                fillcolor="rgba(56, 189, 248, 0.12)" if line_color == "#38bdf8" else "rgba(250, 204, 21, 0.12)",
            )
        )

    if target_line is not None:
        fig.add_hline(
            y=target_line,
            line_dash="dot",
            line_color="#f59e0b",
            annotation_text=target_label,
            annotation_position="top left",
        )

    fig.update_layout(
        title=dict(text=title, x=0.01, y=0.95, font=dict(size=13, color="#f1f5f9")),
        yaxis_title=y_label,
        template="plotly_dark",
        paper_bgcolor="rgba(11, 17, 32, 0.55)",
        plot_bgcolor="rgba(5, 8, 17, 0.85)",
        height=height,
        margin=dict(l=10, r=10, t=44, b=10),
        showlegend=False,
    )
    fig.update_xaxes(gridcolor="rgba(148, 163, 184, 0.08)")
    fig.update_yaxes(gridcolor="rgba(148, 163, 184, 0.08)")
    return fig


# ==============================================================================
# PRE-FETCH CALENDAR & BASIS FOR SIDEBAR DEFAULTS
# ==============================================================================
econ_cal = fetch_economic_calendar()
cal_forecast_k, cal_actual_k = extract_nfp_from_calendar(econ_cal)
live_basis = fetch_live_spot_basis()

# ==============================================================================
# SIDEBAR CONTROLS (ZERO API KEYS)
# ==============================================================================
with st.sidebar:
    st.title("⚡ Desk Controls")
    st.caption("100% Open-Source • Zero API Keys")

    gold_source = st.selectbox(
        "Gold Feed (Yahoo Finance)",
        options=["GC=F", "XAUUSD=X"],
        index=0,
        help="GC=F (COMEX Gold Futures) has reliable intraday volume; XAUUSD=X is Spot FX proxy.",
    )

    auto_spot_sync = False
    manual_offset = 0.0
    if gold_source == "GC=F":
        auto_spot_sync = st.checkbox(
            "Auto-Sync GC=F to Spot Price (XAUUSD=X)",
            value=False,
            help=f"Automatically shifts GC=F prices by live Spot-Futures spread ({live_basis:+.2f} USD) while keeping GC=F volume."
            if live_basis is not None
            else "Shifts GC=F prices to match Spot Gold.",
        )
        if not auto_spot_sync:
            manual_offset = st.number_input(
                "OANDA Spot Offset ($)",
                value=0.00,
                step=0.50,
                format="%.2f",
                help="Example: enter -24.80 if GC=F is $24.80 above your OANDA TradingView price.",
            )

    active_offset = (live_basis if live_basis is not None else 0.0) if (gold_source == "GC=F" and auto_spot_sync) else manual_offset

    if st.button("🔄 Refresh All Live Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    st.subheader("📅 NFP Forecast Simulator")
    st.caption("Rule: NFP Weak → Gold Rise | NFP Strong → Gold Fall")
    nfp_forecast_k = st.number_input("NFP Forecast (K jobs)", value=float(cal_forecast_k), step=5.0)
    nfp_actual_k = st.number_input("NFP Actual / Expected (K jobs)", value=float(cal_actual_k), step=5.0)
    use_nfp_override = st.checkbox("Apply NFP Forecast Bias to Signal", value=True)

    nfp_diff_sim = nfp_actual_k - nfp_forecast_k
    if not use_nfp_override or abs(nfp_diff_sim) < 10:
        nfp_sim_bias = "NEUTRAL (In-Line)"
    elif nfp_diff_sim < 0:
        nfp_sim_bias = "NFP WEAK → GOLD RISE (BULLISH)"
    else:
        nfp_sim_bias = "NFP STRONG → GOLD FALL (BEARISH)"

    st.info(f"**NFP Bias:** {nfp_sim_bias}")


# ==============================================================================
# LOAD DATA
# ==============================================================================
myt_now = get_myt_now()
session_name = get_trading_session(myt_now)

with st.spinner("Syncing XAUUSD, Macro Assets & US Economic Data..."):
    tf_raw = fetch_xauusd_timeframes(gold_source, price_offset=active_offset)
    if tf_raw["15m"].empty and gold_source == "GC=F":
        tf_raw = fetch_xauusd_timeframes("XAUUSD=X", price_offset=0.0)

    tf_analysis = {tf: analyze_timeframe(df, tf) for tf, df in tf_raw.items()}
    macro_assets = fetch_macro_assets()
    fred_data = fetch_us_macro_fred()
    overall = compute_overall_prediction(tf_analysis, macro_assets, nfp_sim_bias)


# ==============================================================================
# FUTURISTIC HUD HEADER & PREDICTION BANNER
# ==============================================================================
offset_pill = f'<span class="hud-pill">Offset {active_offset:+.2f}</span>' if active_offset != 0.0 else ""
st.markdown(
    f"""
    <div class="hud-header">
        <div>
            <div class="hud-title">🥇 XAUUSD QUANT & MACRO HUD</div>
            <div style="font-size:0.84rem; color:#94a3b8; margin-top:2px;">
                Institutional Intraday Desk • 12-Hour Malaysia Time (MYT)
            </div>
        </div>
        <div>
            <span class="hud-pill">🕒 {myt_now.strftime('%Y-%m-%d %I:%M %p MYT')}</span>
            <span class="hud-pill">⚡ {session_name}</span>
            <span class="hud-pill">📡 {gold_source}</span>
            {offset_pill}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

sig = overall["signal"]
banner_cls = "signal-bull" if "BULLISH" in sig else ("signal-bear" if "BEARISH" in sig else "signal-wait")
bar_color = "#22c55e" if "BULLISH" in sig else ("#ef4444" if "BEARISH" in sig else "#f59e0b")
gold_price = tf_analysis["15m"]["close"]
gold_price_str = f"${gold_price:,.2f}" if gold_price else "N/A"

st.markdown(
    f"""
    <div class="{banner_cls}">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
            <div>
                <div style="font-size:0.82rem; letter-spacing:1.2px; opacity:0.8; font-weight:700;">AI TREND PREDICTION ENGINE</div>
                <div style="font-size:2.2rem; font-weight:900; letter-spacing:0.6px;">{sig}</div>
                <div style="font-size:0.98rem; margin-top:4px; opacity:0.95;">
                    <b>Directional Edge:</b> {overall['edge']} &nbsp;•&nbsp;
                    <b>Next Action:</b> {overall['action']}
                </div>
            </div>
            <div style="text-align:right;">
                <div style="font-size:0.82rem; letter-spacing:1px; opacity:0.8; font-weight:700;">LIVE XAUUSD</div>
                <div style="font-size:2.0rem; font-weight:800; font-variant-numeric:tabular-nums;">{gold_price_str}</div>
                <div style="font-size:0.92rem; margin-top:2px;">Confidence: <b>{overall['confidence']}%</b></div>
                <div class="conf-bar-bg">
                    <div style="width:{overall['confidence']}%; height:100%; background:{bar_color}; border-radius:999px;"></div>
                </div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# SECTION 1: INTERMARKET CORRELATION GLASS CARDS
# ==============================================================================
st.markdown('<div class="section-title">🌍 Intermarket Drivers: DXY • S&P 500 • US 10Y Yield • WTI Oil</div>', unsafe_allow_html=True)
cols = st.columns(4)
for idx, (name, info) in enumerate(macro_assets.items()):
    with cols[idx]:
        price_val = f"{info['price']:,.2f}" if info["price"] is not None else "N/A"
        chg = info["chg_pct"]
        badge_cls = "badge-up" if chg > 0.02 else ("badge-down" if chg < -0.02 else "badge-flat")
        arrow = "▲" if chg > 0.02 else ("▼" if chg < -0.02 else "•")
        st.markdown(
            f"""
            <div class="glass-card">
                <div class="card-label">{name} ({info['ticker']})</div>
                <div class="card-price">{price_val}</div>
                <span class="{badge_cls}">{arrow} {chg:+.2f}%</span>
                <div class="impact-line">Trend: <b>{info['trend']}</b> → <b>{info['gold_impact']}</b></div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ==============================================================================
# SECTION 2: NFP FORECAST & US MACRO ECONOMICS (GDP, PCE, NFP)
# ==============================================================================
st.markdown('<div class="section-title">🇺🇸 US Macro Desk: NFP Forecast & America Economics (GDP • PCE • NFP)</div>', unsafe_allow_html=True)

left_col, right_col = st.columns([1.05, 1.45])

with left_col:
    st.markdown("##### 📌 NFP Playbook & Latest Release")
    st.success("**NFP WEAK** (Actual < Forecast) → **GOLD RISE (Bullish XAUUSD)**")
    st.error("**NFP STRONG** (Actual > Forecast) → **GOLD FALL (Bearish XAUUSD)**")

    nfp = fred_data.get("NFP", {})
    unrate = fred_data.get("UNRATE", {})
    gdp = fred_data.get("GDP", {})
    pce = fred_data.get("PCE", {})
    cpce = fred_data.get("CORE_PCE", {})

    m1, m2 = st.columns(2)
    with m1:
        st.markdown(
            f"""
            <div class="glass-card">
                <div class="card-label">US NFP (PAYEMS Change)</div>
                <div class="card-price">{f"{nfp['latest']:+,.0f}K" if nfp else "N/A"}</div>
                <span class="badge-flat">Prev: {f"{nfp['previous']:+,.0f}K" if nfp and nfp.get('previous') is not None else "N/A"}</span>
            </div>
            <div class="glass-card">
                <div class="card-label">US Real GDP (QoQ Ann.)</div>
                <div class="card-price">{f"{gdp['latest']:.1f}%" if gdp else "N/A"}</div>
                <span class="badge-flat">Prev: {f"{gdp['previous']:.1f}%" if gdp and gdp.get('previous') is not None else "N/A"}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f"""
            <div class="glass-card">
                <div class="card-label">US Unemployment Rate</div>
                <div class="card-price">{f"{unrate['latest']:.1f}%" if unrate else "N/A"}</div>
                <span class="badge-flat">Prev: {f"{unrate['previous']:.1f}%" if unrate and unrate.get('previous') is not None else "N/A"}</span>
            </div>
            <div class="glass-card">
                <div class="card-label">US Core PCE Inflation</div>
                <div class="card-price">{f"{cpce['yoy']:.2f}% YoY" if cpce else "N/A"}</div>
                <span class="badge-flat">{f"{cpce['mom']:+.2f}% MoM" if cpce else "N/A"}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if pce:
        st.caption(
            f"Headline PCE: **{pce['yoy']:.2f}% YoY** ({pce['mom']:+.2f}% MoM) • "
            f"FRED Updated: {nfp.get('date', 'N/A')} (NFP), {gdp.get('date', 'N/A')} (GDP), {pce.get('date', 'N/A')} (PCE)"
        )

with right_col:
    st.markdown("##### 🗓️ Live US Economic Calendar (12-Hour MYT)")
    if not econ_cal.empty:
        st.dataframe(econ_cal, use_container_width=True, hide_index=True, height=345)
    else:
        st.warning("Public weekly calendar feed temporarily rate-limited. FRED GDP, PCE, and NFP data on the left remain live.")

st.markdown("##### 📈 US Macro Trend Charts (NFP • Real GDP • Unemployment • Core PCE)")
mc1, mc2 = st.columns(2)
with mc1:
    st.plotly_chart(
        make_macro_chart(
            nfp.get("series"),
            title=f"US NFP Monthly Change (PAYEMS) • Latest: {nfp['latest']:+,.0f}K" if nfp else "US NFP Monthly Change",
            y_label="Jobs (K)",
            chart_type="bar",
        ),
        use_container_width=True,
    )
    st.plotly_chart(
        make_macro_chart(
            unrate.get("series"),
            title=f"US Unemployment Rate (%) • Latest: {unrate['latest']:.1f}%" if unrate else "US Unemployment Rate",
            y_label="Percent (%)",
            chart_type="line",
            line_color="#38bdf8",
        ),
        use_container_width=True,
    )
with mc2:
    st.plotly_chart(
        make_macro_chart(
            gdp.get("series"),
            title=f"US Real GDP Growth (QoQ Ann. %) • Latest: {gdp['latest']:.1f}%" if gdp else "US Real GDP Growth",
            y_label="GDP %",
            chart_type="bar",
        ),
        use_container_width=True,
    )
    st.plotly_chart(
        make_macro_chart(
            cpce.get("series"),
            title=f"US Core PCE Inflation (YoY %) • Latest: {cpce['yoy']:.2f}%" if cpce else "US Core PCE Inflation",
            y_label="Core PCE %",
            chart_type="line",
            line_color="#facc15",
            target_line=2.0,
            target_label="Fed Target 2.0%",
        ),
        use_container_width=True,
    )


# ==============================================================================
# SECTION 3: SEPARATE TIMEFRAME CHARTS (15m / 30m / 1h / 4h)
# ==============================================================================
st.markdown('<div class="section-title">📊 XAUUSD Multi-Timeframe Charts (15m / 30m / 1h / 4h)</div>', unsafe_allow_html=True)

tf_rows = []
for tf in ["4h", "1h", "30m", "15m"]:
    r = tf_analysis[tf]
    tf_rows.append(
        {
            "Timeframe": tf.upper(),
            "Prediction": r["bias"],
            "Structure": r["structure"],
            "RSI (14)": f"{r['rsi']:.1f}" if r["rsi"] is not None else "N/A",
            "Buy Vol %": f"{r['buy_vol_pct']:.1f}%",
            "MLSR Resistance": f"{r['swing_high']:.2f}" if r["swing_high"] is not None else "N/A",
            "MLSR Support": f"{r['swing_low']:.2f}" if r["swing_low"] is not None else "N/A",
        }
    )
st.dataframe(pd.DataFrame(tf_rows), use_container_width=True, hide_index=True)

view_mode = st.radio(
    "Chart Layout",
    options=["All 4 Timeframes Separately (Grid)", "Individual Tabs (15m / 30m / 1h / 4h)"],
    horizontal=True,
)

if view_mode == "All 4 Timeframes Separately (Grid)":
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(make_tf_chart(tf_analysis["15m"]), use_container_width=True)
        st.plotly_chart(make_tf_chart(tf_analysis["1h"]), use_container_width=True)
    with c2:
        st.plotly_chart(make_tf_chart(tf_analysis["30m"]), use_container_width=True)
        st.plotly_chart(make_tf_chart(tf_analysis["4h"]), use_container_width=True)
else:
    t15, t30, t1h, t4h = st.tabs(["15m Setup", "30m Structure", "1h Directional Bias", "4h Market Context"])
    with t15:
        st.plotly_chart(make_tf_chart(tf_analysis["15m"], height=520), use_container_width=True)
    with t30:
        st.plotly_chart(make_tf_chart(tf_analysis["30m"], height=520), use_container_width=True)
    with t1h:
        st.plotly_chart(make_tf_chart(tf_analysis["1h"], height=520), use_container_width=True)
    with t4h:
        st.plotly_chart(make_tf_chart(tf_analysis["4h"], height=520), use_container_width=True)
