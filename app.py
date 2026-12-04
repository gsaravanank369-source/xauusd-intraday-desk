from __future__ import annotations

import datetime as dt
import json
import re
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(page_title="XAUUSD Quant & Macro HUD", page_icon="🥇", layout="wide", initial_sidebar_state="expanded")

MYT = ZoneInfo("Asia/Kuala_Lumpur")
G, R, A, C = "#22c55e", "#ef4444", "#f59e0b", "#38bdf8"
GRID = "rgba(148,163,184,0.07)"
PANEL = "rgba(8,13,26,0.72)"
NOBAR = {"displayModeBar": False}

JARVIS_SCRIPTS = {
    "BUY": (
        "Good day, Indran. Wishing you a sharp and profitable session ahead. "
        "Candle close is confirmed and all five pillars are aligned for a Gold buy setup. "
        "DXY is weak, WaveTrend momentum is bullish, and volume confirms your entry."
    ),
    "SELL": (
        "Heads up, Indran. Stay disciplined and protect your capital. "
        "Candle close is confirmed and all five pillars are aligned for a Gold sell setup. "
        "DXY is strong, WaveTrend momentum is bearish, and volume confirms your short entry."
    ),
    "WAIT": (
        "Patience pays, Indran. Standing by with you—price is sideways or awaiting candle close confirmation. "
        "Take a breath and wait for a completed candle close before entering."
    ),
}


def rgba(hex_color: str, a: float) -> str:
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


def trigger_jarvis_voice(mode: str = "WAIT"):
    """Plays a subtle HUD telemetry chime followed by a British J.A.R.V.I.S. male voice briefing for Indran."""
    m = mode.upper()
    if "BULL" in m or m == "BUY":
        key, freqs = "BUY", "[587.33, 739.99, 880.00]"
    elif "BEAR" in m or m == "SELL":
        key, freqs = "SELL", "[880.00, 739.99, 587.33]"
    else:
        key, freqs = "WAIT", "[523.25, 659.25]"

    line_json = json.dumps(JARVIS_SCRIPTS[key])
    components.html(
        f"""
        <script>
        (function() {{
            try {{
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                const ctx = new AudioCtx();
                if (ctx.state === 'suspended') ctx.resume();
                const notes = {freqs};
                notes.forEach((f, i) => {{
                    const osc = ctx.createOscillator();
                    const gain = ctx.createGain();
                    osc.type = 'sine';
                    osc.frequency.setValueAtTime(f, ctx.currentTime + i * 0.11);
                    gain.gain.setValueAtTime(0.001, ctx.currentTime + i * 0.11);
                    gain.gain.exponentialRampToValueAtTime(0.16, ctx.currentTime + i * 0.11 + 0.02);
                    gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + i * 0.11 + 0.28);
                    osc.connect(gain);
                    gain.connect(ctx.destination);
                    osc.start(ctx.currentTime + i * 0.11);
                    osc.stop(ctx.currentTime + i * 0.11 + 0.30);
                }});
            }} catch (e) {{}}

            function speakJarvis() {{
                if (!('speechSynthesis' in window)) return;
                window.speechSynthesis.cancel();
                const utter = new SpeechSynthesisUtterance({line_json});
                const voices = window.speechSynthesis.getVoices();
                const preferred = voices.find(v =>
                    /en[-_]GB/i.test(v.lang) && /(Daniel|Arthur|George|Oliver|Malcolm|Google UK English Male|Male)/i.test(v.name)
                ) || voices.find(v => /en[-_]GB/i.test(v.lang) && !/(Female|Hazel|Libby|Sonia|Kate|Serena|Stephanie)/i.test(v.name))
                  || voices.find(v => /(Daniel|Arthur|George|Oliver|Malcolm|Google UK English Male|David|Guy|Mark)/i.test(v.name))
                  || voices.find(v => /en/i.test(v.lang));
                if (preferred) utter.voice = preferred;
                utter.rate = 0.95;
                utter.pitch = 0.85;
                utter.volume = 1.0;
                window.speechSynthesis.speak(utter);
            }}

            if ('speechSynthesis' in window) {{
                if (window.speechSynthesis.getVoices().length === 0) {{
                    window.speechSynthesis.onvoiceschanged = function() {{
                        setTimeout(speakJarvis, 280);
                    }};
                }} else {{
                    setTimeout(speakJarvis, 280);
                }}
            }}
        }})();
        </script>
        """,
        height=0,
        width=0,
    )


try:
    TD_KEY = str(st.secrets.get("TWELVEDATA_KEY", "")).strip()
except Exception:
    TD_KEY = ""
TD_LABEL = "XAU/USD (Twelve Data live)"
GOLD_OPTIONS = ([TD_LABEL] if TD_KEY else []) + ["GC=F", "XAUUSD=X"]

# ============================== STYLING ==============================
st.markdown(
    """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, .stApp { font-family:'Inter',sans-serif; }
.stApp { background: radial-gradient(circle at 15% 10%, rgba(14,165,233,.10) 0%, transparent 40%),
  radial-gradient(circle at 85% 15%, rgba(245,158,11,.08) 0%, transparent 40%),
  linear-gradient(180deg,#050811 0%,#090f1d 100%); color:#e2e8f0; }
.stApp::before { content:""; position:fixed; inset:0; pointer-events:none; z-index:0;
  background-image:linear-gradient(rgba(56,189,248,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(56,189,248,.035) 1px,transparent 1px);
  background-size:44px 44px; -webkit-mask-image:radial-gradient(ellipse at 50% 0%,#000 25%,transparent 78%); mask-image:radial-gradient(ellipse at 50% 0%,#000 25%,transparent 78%); }
section[data-testid="stSidebar"] { background:linear-gradient(180deg,#070b16 0%,#0b1222 100%); border-right:1px solid rgba(56,189,248,.16); }
.mono, .card-price, .hud-pill, .tick { font-family:'JetBrains Mono',monospace !important; }
.hud-header { background:rgba(15,23,42,.65); backdrop-filter:blur(14px); border:1px solid rgba(56,189,248,.22); border-radius:14px;
  padding:14px 20px; margin-bottom:12px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; box-shadow:0 8px 32px rgba(0,0,0,.35); }
.hud-title { font-size:1.55rem; font-weight:800; background:linear-gradient(90deg,#facc15 0%,#38bdf8 60%,#a855f7 100%); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.hud-pill { display:inline-block; padding:4px 11px; border-radius:999px; font-size:.76rem; font-weight:600; background:rgba(56,189,248,.12); border:1px solid rgba(56,189,248,.35); color:#7dd3fc; margin-left:6px; }
.signal-bull,.signal-bear,.signal-wait { position:relative; overflow:hidden; backdrop-filter:blur(16px); border-radius:16px; padding:20px 24px; margin-bottom:12px; }
.signal-bull { background:linear-gradient(135deg,rgba(6,78,59,.62),rgba(15,23,42,.85)); border:1px solid rgba(34,197,94,.65); box-shadow:0 0 28px rgba(34,197,94,.25); color:#ecfdf5; }
.signal-bear { background:linear-gradient(135deg,rgba(127,29,29,.62),rgba(15,23,42,.85)); border:1px solid rgba(239,68,68,.65); box-shadow:0 0 28px rgba(239,68,68,.25); color:#fef2f2; }
.signal-wait { background:linear-gradient(135deg,rgba(120,53,15,.58),rgba(15,23,42,.85)); border:1px solid rgba(245,158,11,.65); box-shadow:0 0 28px rgba(245,158,11,.15); color:#fffbeb; }
.signal-bull::after,.signal-bear::after,.signal-wait::after { content:""; position:absolute; top:0; left:-60%; width:40%; height:100%; pointer-events:none;
  background:linear-gradient(100deg,transparent,rgba(255,255,255,.07),transparent); animation:sheen 7s ease-in-out infinite; }
@keyframes sheen { 0%,60%{left:-60%} 100%{left:130%} }
.glass-card { background:rgba(15,23,42,.62); backdrop-filter:blur(12px); border:1px solid rgba(148,163,184,.18); border-radius:14px; padding:14px 16px; margin-bottom:8px;
  box-shadow:0 4px 24px rgba(0,0,0,.3), inset 0 1px 0 rgba(255,255,255,.05); transition:border-color .2s; }
.glass-card:hover { border-color:rgba(56,189,248,.45); }
.card-label { font-size:.76rem; text-transform:uppercase; letter-spacing:.6px; color:#94a3b8; font-weight:600; }
.card-price { font-size:1.55rem; font-weight:700; color:#f8fafc; margin:4px 0; }
.badge { display:inline-block; padding:2px 8px; border-radius:6px; font-size:.78rem; font-weight:700; }
.badge-up { background:rgba(34,197,94,.16); color:#4ade80; border:1px solid rgba(34,197,94,.35); }
.badge-down { background:rgba(239,68,68,.16); color:#f87171; border:1px solid rgba(239,68,68,.35); }
.badge-flat { background:rgba(148,163,184,.16); color:#cbd5e1; border:1px solid rgba(148,163,184,.3); }
.impact-line { font-size:.8rem; color:#cbd5e1; margin-top:8px; }
.section-title { font-size:1.15rem; font-weight:700; color:#f1f5f9; border-left:3px solid #38bdf8; padding-left:10px; margin:16px 0 10px; }
.conf-bar-bg { width:160px; height:7px; background:rgba(255,255,255,.12); border-radius:999px; margin:6px 0 0 auto; overflow:hidden; }
.live-dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:#22c55e; margin-right:6px; animation:pulse 1.8s infinite; }
@keyframes pulse { 0%{box-shadow:0 0 0 0 rgba(34,197,94,.7)} 70%{box-shadow:0 0 0 9px rgba(34,197,94,0)} 100%{box-shadow:0 0 0 0 rgba(34,197,94,0)} }
.gate-strip { display:flex; flex-wrap:wrap; gap:8px; margin-top:10px; }
.gate-chip { padding:4px 10px; border-radius:8px; font-size:.78rem; font-weight:600; font-family:'JetBrains Mono',monospace; }
.gate-pass { background:rgba(34,197,94,.18); border:1px solid rgba(34,197,94,.45); color:#86efac; }
.gate-fail { background:rgba(239,68,68,.18); border:1px solid rgba(239,68,68,.45); color:#fca5a5; }
.jarvis-box { margin-top:10px; padding:8px 12px; border-radius:10px; background:rgba(8,13,26,.65); border:1px solid rgba(56,189,248,.32); font-size:.85rem; color:#bae6fd; }
div[data-testid="stPlotlyChart"] { border:1px solid rgba(148,163,184,.14); border-radius:14px; overflow:hidden; box-shadow:0 6px 26px rgba(0,0,0,.35); background:rgba(8,13,26,.5); }
@media (prefers-reduced-motion:reduce) { * { animation:none !important; } }
</style>""",
    unsafe_allow_html=True,
)


# ============================== TIME ==============================
def get_trading_session(now: dt.datetime) -> str:
    h = now.hour
    if 8 <= h < 15:
        return "Asian Session (Tokyo/SG)"
    if 15 <= h < 20:
        return "London Session"
    if 20 <= h < 24:
        return "London / NY Overlap (High Volatility)"
    if 0 <= h < 5:
        return "New York Session"
    return "Rollover / Pre-Asian"


# ============================== DATA (60s LIVE CACHE) ==============================
@st.cache_data(ttl=55)
def fetch_ohlcv(ticker: str, interval: str, period: str) -> pd.DataFrame:
    try:
        df = yf.download(ticker, period=period, interval=interval, progress=False, auto_adjust=False, threads=False)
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


@st.cache_data(ttl=55)
def fetch_live_spot_basis() -> float | None:
    s, f = fetch_ohlcv("XAUUSD=X", "5m", "1d"), fetch_ohlcv("GC=F", "5m", "1d")
    if not s.empty and not f.empty:
        return round(float(s["Close"].iloc[-1]) - float(f["Close"].iloc[-1]), 2)
    return None


@st.cache_data(ttl=55)
def fetch_xauusd_timeframes(ticker: str, offset: float = 0.0) -> dict:
    d5 = fetch_ohlcv(ticker, "5m", "5d")
    d15 = fetch_ohlcv(ticker, "15m", "14d")
    d30 = fetch_ohlcv(ticker, "30m", "21d")
    d1h = fetch_ohlcv(ticker, "1h", "60d")

    def shift(df):
        if df.empty or offset == 0.0:
            return df
        out = df.copy()
        out[["Open", "High", "Low", "Close"]] += offset
        return out

    d5, d15, d30, d1h = shift(d5), shift(d15), shift(d30), shift(d1h)
    d4h = pd.DataFrame()
    if not d1h.empty:
        d4h = d1h.resample("4h").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}).dropna(subset=["Open", "High", "Low", "Close"])
    return {"5m": d5, "15m": d15, "30m": d30, "1h": d1h, "4h": d4h}


@st.cache_data(ttl=55)
def fetch_td_timeframes(key: str, symbol: str = "XAU/USD") -> dict:
    """Real-time series from Twelve Data: one 5m call, resampled to 15m/30m/1h/4h."""
    out = {k: pd.DataFrame() for k in ("5m", "15m", "30m", "1h", "4h")}
    try:
        r = requests.get("https://api.twelvedata.com/time_series", timeout=15,
                         params=dict(symbol=symbol, interval="5min", outputsize=4000, timezone="UTC", order="ASC", apikey=key)).json()
        vals = r.get("values")
        if not vals:
            return out
        df = pd.DataFrame(vals)
        df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
        df = df.set_index("datetime").sort_index()
        for c in ("open", "high", "low", "close"):
            df[c] = pd.to_numeric(df[c], errors="coerce")
        df["Volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0) if "volume" in df else 0.0
        df = df.rename(columns={"open": "Open", "high": "High", "low": "Low", "close": "Close"})[["Open", "High", "Low", "Close", "Volume"]]
        df = df.dropna(subset=["Open", "High", "Low", "Close"])
        df.index = df.index.tz_convert(MYT)
    except Exception:
        return out
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}
    out["5m"] = df
    for k, rule in (("15m", "15min"), ("30m", "30min"), ("1h", "1h"), ("4h", "4h")):
        out[k] = df.resample(rule).agg(agg).dropna(subset=["Open", "High", "Low", "Close"])
    return out


@st.cache_data(ttl=55)
def fetch_dxy_realtime() -> dict:
    """Step 1 Primary Gate: Real-Time 15m DXY Trend Engine (Completed Candle)."""
    ny_tz = ZoneInfo("America/New_York")
    df, used = pd.DataFrame(), "DX-Y.NYB"

    if TD_KEY:
        td_dxy = fetch_td_timeframes(TD_KEY, symbol="DXY")
        if not td_dxy["15m"].empty:
            df, used = td_dxy["15m"], "DXY (TD Live)"

    if df.empty:
        for t in ("DX-Y.NYB", "UUP"):
            df = fetch_ohlcv(t, "15m", "5d")
            if not df.empty and len(df) >= 35:
                used = t
                break

    if df.empty or len(df) < 10:
        return dict(ticker=used, price=None, chg_pct=0.0, trend="Unavailable", gold_impact="Neutral", structure="No Data", df=df)

    last = float(df["Close"].iloc[-1])
    ny_dates = df.index.tz_convert(ny_tz).date
    daily_closes = df.groupby(ny_dates)["Close"].last()
    prev = float(daily_closes.iloc[-2]) if len(daily_closes) >= 2 else float(df["Close"].iloc[0])
    chg = (last - prev) / prev * 100 if prev else 0.0

    # Use strictly completed candles (exclude forming candle)
    w = df.iloc[:-1] if len(df) > 35 else df
    e33 = float(w["Close"].ewm(span=33, adjust=False).mean().iloc[-1])
    e200 = float(w["Close"].ewm(span=200, adjust=False).mean().iloc[-1])
    c_closed = float(w["Close"].iloc[-1])

    h1, h0 = w["High"].iloc[-8:].max(), w["High"].iloc[-16:-8].max()
    l1, l0 = w["Low"].iloc[-8:].min(), w["Low"].iloc[-16:-8].min()
    bos_bull = h1 > h0 and l1 > l0
    bos_bear = h1 < h0 and l1 < l0

    dxy_score = 0
    dxy_score += 2 if c_closed > e33 > e200 else (-2 if c_closed < e33 < e200 else (1 if c_closed > e33 else -1))
    dxy_score += 1 if bos_bull else (-1 if bos_bear else 0)
    dxy_score += 1 if chg >= 0.05 else (-1 if chg <= -0.05 else 0)

    if dxy_score >= 2:
        trend, impact = "Bullish", "Bearish for Gold"
    elif dxy_score <= -2:
        trend, impact = "Bearish", "Bullish for Gold"
    else:
        trend, impact = "Neutral", "Neutral"

    struct_lbl = "HH/HL" if bos_bull else ("LH/LL" if bos_bear else "Range")
    return dict(ticker=used, price=last, chg_pct=chg, trend=trend, gold_impact=impact, structure=struct_lbl, df=df)


OTHER_MACRO = {
    "S&P 500": (["^GSPC"], "Bearish (Risk-On)", "Bullish (Risk-Off)"),
    "US 10Y Yield": (["^TNX"], "Bearish for Gold", "Bullish for Gold"),
    "WTI Crude Oil": (["CL=F"], "Bullish (Inflation)", "Bearish (Disinflation)"),
}


@st.cache_data(ttl=55)
def fetch_macro_assets() -> dict:
    ny_tz = ZoneInfo("America/New_York")
    res = {"DXY (US Dollar)": fetch_dxy_realtime()}

    for name, (tickers, up_imp, dn_imp) in OTHER_MACRO.items():
        df, used = pd.DataFrame(), tickers[0]
        for t in tickers:
            df = fetch_ohlcv(t, "15m", "5d")
            if not df.empty and len(df) >= 10:
                used = t
                break
        if df.empty:
            res[name] = dict(ticker=used, price=None, chg_pct=0.0, trend="Unavailable", gold_impact="Neutral", df=df)
            continue

        last = float(df["Close"].iloc[-1])
        ny_dates = df.index.tz_convert(ny_tz).date
        daily_closes = df.groupby(ny_dates)["Close"].last()
        prev = float(daily_closes.iloc[-2]) if len(daily_closes) >= 2 else float(df["Close"].iloc[0])

        chg = (last - prev) / prev * 100 if prev else 0.0
        w = df.iloc[:-1] if len(df) > 35 else df
        ema = float(w["Close"].ewm(span=33, adjust=False).mean().iloc[-1])
        c_closed = float(w["Close"].iloc[-1])

        if chg >= 0.20 or (c_closed > ema and chg > 0.03):
            trend = "Bullish"
        elif chg <= -0.20 or (c_closed < ema and chg < -0.03):
            trend = "Bearish"
        else:
            trend = "Neutral"

        impact = up_imp if trend == "Bullish" else (dn_imp if trend == "Bearish" else "Neutral")
        res[name] = dict(ticker=used, price=last, chg_pct=chg, trend=trend, gold_impact=impact, df=df)
    return res


@st.cache_data(ttl=1800)
def fetch_fred_csv(series_id: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}")
        df.columns = ["date", "value"]
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        return df.dropna().sort_values("date").reset_index(drop=True)
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=1800)
def fetch_us_macro_fred() -> dict:
    payems, unrate = fetch_fred_csv("PAYEMS"), fetch_fred_csv("UNRATE")
    gdp, pce, cpce = fetch_fred_csv("A191RL1Q225SBEA"), fetch_fred_csv("PCEPI"), fetch_fred_csv("PCEPILFE")
    out = {}
    fmt = lambda d: d["date"].iloc[-1].strftime("%Y-%m-%d")
    if len(payems) >= 3:
        h = payems.copy()
        h["change"] = h["value"].diff()
        h = h.dropna().tail(18).reset_index(drop=True)
        out["NFP"] = dict(latest=float(h["change"].iloc[-1]), previous=float(h["change"].iloc[-2]), date=fmt(payems),
                          series=h[["date", "change"]].rename(columns={"change": "value"}))
    if not unrate.empty:
        out["UNRATE"] = dict(latest=float(unrate["value"].iloc[-1]), previous=float(unrate["value"].iloc[-2]) if len(unrate) > 1 else None,
                             date=fmt(unrate), series=unrate.tail(18).reset_index(drop=True))
    if not gdp.empty:
        out["GDP"] = dict(latest=float(gdp["value"].iloc[-1]), previous=float(gdp["value"].iloc[-2]) if len(gdp) > 1 else None,
                          date=fmt(gdp), series=gdp.tail(12).reset_index(drop=True))
    if len(pce) >= 13:
        v = pce["value"]
        out["PCE"] = dict(yoy=(v.iloc[-1] / v.iloc[-13] - 1) * 100, mom=(v.iloc[-1] / v.iloc[-2] - 1) * 100, date=fmt(pce))
    if len(cpce) >= 14:
        h = cpce.copy()
        h["yoy"] = h["value"].pct_change(12) * 100
        h = h.dropna().tail(18).reset_index(drop=True)
        v = cpce["value"]
        out["CORE_PCE"] = dict(yoy=float(h["yoy"].iloc[-1]), mom=(v.iloc[-1] / v.iloc[-2] - 1) * 100, date=fmt(cpce),
                               series=h[["date", "yoy"]].rename(columns={"yoy": "value"}))
    return out


@st.cache_data(ttl=900)
def fetch_economic_calendar() -> pd.DataFrame:
    rows = []
    try:
        resp = requests.get("https://nfs.faireconomy.media/ff_calendar_thisweek.json", headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if resp.status_code == 200:
            for it in resp.json():
                if it.get("country") == "USD" and it.get("impact") in ("High", "Medium"):
                    try:
                        t = pd.to_datetime(it.get("date", "")).tz_convert(MYT).strftime("%Y-%m-%d %I:%M %p MYT")
                    except Exception:
                        t = it.get("date", "")
                    rows.append({"Time (MYT)": t, "Event": it.get("title", ""), "Impact": "🔴 High" if it["impact"] == "High" else "🟠 Medium",
                                 "Actual": it.get("actual") or "—", "Forecast": it.get("forecast") or "—", "Previous": it.get("previous") or "—"})
    except Exception:
        pass
    return pd.DataFrame(rows)


def extract_nfp_from_calendar(cal: pd.DataFrame) -> tuple[float, float]:
    d = 180.0
    if cal.empty:
        return d, d
    rows = cal[cal["Event"].str.contains("Non-Farm", case=False, na=False)]
    if rows.empty:
        return d, d
    row = rows.iloc[0]

    def parse(v):
        m = re.search(r"(-?\d+(?:\.\d+)?)", str(v).replace(",", "")) if v and v != "—" else None
        return float(m.group(1)) if m else None

    f, a = parse(row.get("Forecast")), parse(row.get("Actual"))
    f = f if f is not None else d
    return f, (a if a is not None else f)


# ============================== LEADING MOMENTUM: WAVETREND + VOLUME DELTA ==============================
def compute_wavetrend_and_delta(df: pd.DataFrame, n1: int = 10, n2: int = 21) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    ap = (df["High"] + df["Low"] + df["Close"]) / 3.0
    esa = ap.ewm(span=n1, adjust=False).mean()
    d = (ap - esa).abs().ewm(span=n1, adjust=False).mean().replace(0, np.nan)
    ci = ((ap - esa) / (0.015 * d)).fillna(0.0)
    wt1 = ci.ewm(span=n2, adjust=False).mean()
    wt2 = wt1.rolling(4).mean().fillna(wt1)
    wt_hist = wt1 - wt2

    rng = (df["High"] - df["Low"]).replace(0, np.nan)
    pressure = ((df["Close"] - df["Open"]) / rng).fillna(0.0).clip(-1.0, 1.0)
    vols = df["Volume"].replace(0, 1.0)
    vol_delta = (pressure * vols).ewm(span=5, adjust=False).mean()
    return wt1, wt2, wt_hist, vol_delta


def find_confirmed_swings(df: pd.DataFrame, order: int = 5, lookback: int = 120) -> tuple[float, float, pd.Timestamp, pd.Timestamp]:
    sub = df.tail(lookback)
    highs = sub["High"].values
    lows = sub["Low"].values
    idx = sub.index
    curr_close = float(sub["Close"].iloc[-1])

    res_lvl, res_idx = None, idx[-1]
    sup_lvl, sup_idx = None, idx[-1]

    for i in range(len(sub) - 1 - order, order - 1, -1):
        if highs[i] == max(highs[i - order : i + order + 1]) and highs[i] > curr_close:
            res_lvl, res_idx = float(highs[i]), idx[i]
            break

    for i in range(len(sub) - 1 - order, order - 1, -1):
        if lows[i] == min(lows[i - order : i + order + 1]) and lows[i] < curr_close:
            sup_lvl, sup_idx = float(lows[i]), idx[i]
            break

    if res_lvl is None:
        max_pos = int(np.argmax(highs))
        res_lvl, res_idx = float(highs[max_pos]), idx[max_pos]
    if sup_lvl is None:
        min_pos = int(np.argmin(lows))
        sup_lvl, sup_idx = float(lows[min_pos]), idx[min_pos]

    return res_lvl, sup_lvl, res_idx, sup_idx


def detect_imbalances(df: pd.DataFrame, atr: float, lookback: int = 90) -> list[dict]:
    if len(df) < 15:
        return []

    sub = df.tail(lookback)
    highs = sub["High"].values
    lows = sub["Low"].values
    closes = sub["Close"].values
    idx = sub.index
    n = len(sub)
    min_gap = max(atr * 0.15, 0.05)

    zones = []
    for i in range(2, n):
        if lows[i] > highs[i - 2] and (lows[i] - highs[i - 2]) >= min_gap:
            top = float(lows[i])
            bottom = float(highs[i - 2])
            start_ts = idx[i - 1]
            status = "OPEN"
            event_ts = None
            event_bar = None

            for j in range(i + 1, n):
                if closes[j] < bottom:
                    status = "FILLED"
                    event_ts = idx[j]
                    event_bar = j
                    break
                elif lows[j] < bottom and closes[j] >= bottom:
                    status = "SWEPT"
                    event_ts = idx[j]
                    event_bar = j

            if status in ("SWEPT", "FILLED") and event_bar is not None and (n - 1 - event_bar) > 30:
                continue

            zones.append({
                "type": "BULL_FVG",
                "top": top,
                "bottom": bottom,
                "mid": (top + bottom) / 2.0,
                "start_ts": start_ts,
                "status": status,
                "event_ts": event_ts,
            })

        elif highs[i] < lows[i - 2] and (lows[i - 2] - highs[i]) >= min_gap:
            top = float(lows[i - 2])
            bottom = float(highs[i])
            start_ts = idx[i - 1]
            status = "OPEN"
            event_ts = None
            event_bar = None

            for j in range(i + 1, n):
                if closes[j] > top:
                    status = "FILLED"
                    event_ts = idx[j]
                    event_bar = j
                    break
                elif highs[j] > top and closes[j] <= top:
                    status = "SWEPT"
                    event_ts = idx[j]
                    event_bar = j

            if status in ("SWEPT", "FILLED") and event_bar is not None and (n - 1 - event_bar) > 30:
                continue

            zones.append({
                "type": "BEAR_FVG",
                "top": top,
                "bottom": bottom,
                "mid": (top + bottom) / 2.0,
                "start_ts": start_ts,
                "status": status,
                "event_ts": event_ts,
            })

    active = [z for z in zones if z["status"] in ("OPEN", "SWEPT")][-4:]
    filled = [z for z in zones if z["status"] == "FILLED"][-2:]
    return active + filled


def analyze_timeframe(df: pd.DataFrame, tf: str, pivot_order: int = 5) -> dict:
    if df.empty or len(df) < 35:
        return dict(tf=tf, bias="WAIT", score=0, close=None, ema33=None, ema200=None,
                    wt1=None, wt2=None, wt_hist=None, wt_state="No Data",
                    is_sideways=True, candle_confirmed=False, last_closed_ts=None,
                    resistance=None, support=None, res_idx=None, sup_idx=None,
                    imbalances=[], fvg_summary="No Data", fvg_confluence=0,
                    buy_vol_pct=50.0, structure="Insufficient Data", df=pd.DataFrame())

    # Strictly use completed candles (df.iloc[:-1]) so live unclosed wicks never trigger false signals
    w = df.iloc[:-1].copy()
    w["EMA33"] = w["Close"].ewm(span=33, adjust=False).mean()
    w["EMA200"] = w["Close"].ewm(span=200, adjust=False).mean()
    w["WT1"], w["WT2"], w["WT_HIST"], w["VOL_DELTA"] = compute_wavetrend_and_delta(w)

    tr = pd.concat([w["High"] - w["Low"], (w["High"] - w["Close"].shift()).abs(), (w["Low"] - w["Close"].shift()).abs()], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1]) if len(w) >= 14 else 1.0

    last_bar = w.iloc[-1]
    prev_bar = w.iloc[-2]
    last_closed_ts = w.index[-1]
    close = float(last_bar["Close"])
    open_p = float(last_bar["Open"])
    body = abs(close - open_p)
    e33 = float(w["EMA33"].iloc[-1])
    e200 = float(w["EMA200"].iloc[-1])
    wt1 = float(w["WT1"].iloc[-1]) if pd.notna(w["WT1"].iloc[-1]) else 0.0
    wt2 = float(w["WT2"].iloc[-1]) if pd.notna(w["WT2"].iloc[-1]) else 0.0
    wt_hist = float(w["WT_HIST"].iloc[-1]) if pd.notna(w["WT_HIST"].iloc[-1]) else 0.0

    # Sideways & Completed-Candle Confirmation Gate:
    # 1. Last 6 completed candles must not be compressed in tight sideways chop
    # 2. Latest closed candle must have decisive body (> 0.35 * ATR) and close in trade direction
    recent6 = w.tail(6)
    box_range = float(recent6["High"].max() - recent6["Low"].min())
    net_move = abs(float(recent6["Close"].iloc[-1]) - float(recent6["Open"].iloc[0]))
    is_sideways = (box_range < atr * 1.65) or (net_move < box_range * 0.28)
    candle_confirmed = (body >= atr * 0.35) and (
        (close > open_p and close > float(prev_bar["High"])) or (close < open_p and close < float(prev_bar["Low"]))
    )

    if wt1 >= 60:
        wt_state = "Overbought (+60)"
    elif wt1 <= -60:
        wt_state = "Oversold (-60)"
    elif wt1 > wt2 and wt_hist > 0:
        wt_state = "Bull Wave ↑"
    elif wt1 < wt2 and wt_hist < 0:
        wt_state = "Bear Wave ↓"
    else:
        wt_state = "Neutral"

    res_lvl, sup_lvl, res_idx, sup_idx = find_confirmed_swings(w, order=pivot_order, lookback=120)

    imbalances = detect_imbalances(w, atr=atr, lookback=90)
    fvg_confluence = 0
    if imbalances:
        latest_fvg = imbalances[-1]
        fvg_dir = "Bull FVG" if latest_fvg["type"] == "BULL_FVG" else "Bear FVG"
        fvg_summary = f"{fvg_dir} ({latest_fvg['status']})"

        for z in imbalances:
            if z["status"] in ("OPEN", "SWEPT"):
                if z["type"] == "BULL_FVG" and close >= z["bottom"]:
                    fvg_confluence = 15 if z["status"] == "SWEPT" else 10
                elif z["type"] == "BEAR_FVG" and close <= z["top"]:
                    fvg_confluence = -15 if z["status"] == "SWEPT" else -10
    else:
        fvg_summary = "None"

    rec = w.tail(20)
    h1, h0 = w["High"].iloc[-10:].max(), w["High"].iloc[-20:-10].max()
    l1, l0 = w["Low"].iloc[-10:].min(), w["Low"].iloc[-20:-10].min()
    if is_sideways:
        structure = "Sideways Consolidation (Wait Close)"
    else:
        structure = "HH / HL (Bullish BOS)" if h1 > h0 and l1 > l0 else ("LH / LL (Bearish BOS)" if h1 < h0 and l1 < l0 else "Range / Consolidation")

    rng = (rec["High"] - rec["Low"]).replace(0, np.nan)
    ratio = ((rec["Close"] - rec["Low"]) / rng).fillna(0.5).clip(0, 1)
    vols = rec["Volume"].replace(0, 1)
    bv = float((vols * ratio).sum() / vols.sum() * 100)

    score = 35 if close > e33 > e200 else (-35 if close < e33 < e200 else (12 if close > e33 else -12))
    score += 20 if "Bullish" in structure else (-20 if "Bearish" in structure else 0)
    score += 18 if (wt1 > wt2 and -55 <= wt1 <= 58) else (-18 if (wt1 < wt2 and -58 <= wt1 <= 55) else 0)
    score += 15 if bv >= 55 else (-15 if bv <= 45 else 0)
    score += fvg_confluence
    if is_sideways:
        score = int(score * 0.45)

    bias = "STRONG BULLISH" if (score >= 55 and not is_sideways) else ("STRONG BEARISH" if (score <= -55 and not is_sideways) else "WAIT")

    full = df.copy()
    full["EMA33"] = full["Close"].ewm(span=33, adjust=False).mean()
    full["EMA200"] = full["Close"].ewm(span=200, adjust=False).mean()
    full["WT1"], full["WT2"], full["WT_HIST"], full["VOL_DELTA"] = compute_wavetrend_and_delta(full)

    return dict(tf=tf, bias=bias, score=score, close=close, ema33=e33, ema200=e200,
                wt1=wt1, wt2=wt2, wt_hist=wt_hist, wt_state=wt_state,
                is_sideways=is_sideways, candle_confirmed=candle_confirmed, last_closed_ts=last_closed_ts,
                resistance=res_lvl, support=sup_lvl, res_idx=res_idx, sup_idx=sup_idx,
                imbalances=imbalances, fvg_summary=fvg_summary, fvg_confluence=fvg_confluence,
                buy_vol_pct=bv, structure=structure, df=full)


def compute_overall_prediction(tfr: dict, macro: dict, nfp_bias: str) -> dict:
    weights = {"4h": 0.15, "1h": 0.25, "30m": 0.20, "15m": 0.25, "5m": 0.15}
    tech = sum(tfr[k]["score"] * w for k, w in weights.items())
    sc = lambda name, pts: pts if "Bullish" in macro.get(name, {}).get("gold_impact", "") else (-pts if "Bearish" in macro.get(name, {}).get("gold_impact", "") else 0)
    macro_score = sc("DXY (US Dollar)", 16) + sc("US 10Y Yield", 12) + sc("WTI Crude Oil", 6)
    nfp_score = 15 if ("RISE" in nfp_bias or "BULLISH" in nfp_bias) else (-15 if ("FALL" in nfp_bias or "BEARISH" in nfp_bias) else 0)
    raw = tech * 0.65 + (macro_score + nfp_score) * 0.80
    conf = min(98, max(20, int(abs(raw) + 35)))

    dxy = macro.get("DXY (US Dollar)", {})
    dxy_trend = dxy.get("trend", "Unavailable")
    dxy_imp = dxy.get("gold_impact", "Neutral")
    tnx_imp = macro.get("US 10Y Yield", {}).get("gold_impact", "Neutral")

    m15, m5 = tfr["15m"], tfr["5m"]
    s1, s15, s5 = tfr["1h"]["score"], m15["score"], m5["score"]
    c15, e33, e200 = m15["close"], m15["ema33"], m15["ema200"]
    wt1_15, wt2_15 = m15["wt1"], m15["wt2"]
    wt1_5, wt2_5 = m5["wt1"], m5["wt2"]

    dxy_bull_gate = (dxy_trend == "Bearish")
    dxy_bear_gate = (dxy_trend == "Bullish")

    yield_bull_ok = ("Bearish" not in tnx_imp)
    yield_bear_ok = ("Bullish" not in tnx_imp)

    mtf_bull_ok = (s1 >= 20 and s15 >= 30 and s5 >= 15 and raw >= 35)
    mtf_bear_ok = (s1 <= -20 and s15 <= -30 and s5 <= -15 and raw <= -35)

    ema_bull_ok = (c15 is not None and e33 is not None and e200 is not None) and (c15 > e33 and c15 > e200)
    ema_bear_ok = (c15 is not None and e33 is not None and e200 is not None) and (c15 < e33 and c15 < e200)

    # Pillar 5: WaveTrend Zero-Lag Momentum + Completed Candle Close (No Sideways Chop) + Conf >= 72%
    not_sideways = (not m5.get("is_sideways", True)) and (not m15.get("is_sideways", True))
    close_ok = m5.get("candle_confirmed", False) or m15.get("candle_confirmed", False)

    wt_bull_ok = (wt1_15 is not None and wt2_15 is not None and wt1_5 is not None and wt2_5 is not None) and (
        wt1_15 > wt2_15 and wt1_15 < 60 and wt1_5 > wt2_5 and conf >= 72 and not_sideways and close_ok
    )
    wt_bear_ok = (wt1_15 is not None and wt2_15 is not None and wt1_5 is not None and wt2_5 is not None) and (
        wt1_15 < wt2_15 and wt1_15 > -60 and wt1_5 < wt2_5 and conf >= 72 and not_sideways and close_ok
    )

    is_bull_lean = raw >= 0
    pillars = [
        ("1. DXY 15m", dxy_bull_gate if is_bull_lean else dxy_bear_gate),
        ("2. 10Y Yield", yield_bull_ok if is_bull_lean else yield_bear_ok),
        ("3. 1H+15M+5M MTF", mtf_bull_ok if is_bull_lean else mtf_bear_ok),
        ("4. EMA 33/200", ema_bull_ok if is_bull_lean else ema_bear_ok),
        ("5. Candle Close & WT", wt_bull_ok if is_bull_lean else wt_bear_ok),
    ]

    if all(p[1] for p in pillars) and is_bull_lean:
        sig, edge, voice_key = "STRONG BULLISH", "5/5 CONFIRMED CANDLE CLOSE BUY", "BUY"
        act = f"DXY BEARISH ({dxy.get('price', 0):.2f}) + COMPLETED CANDLE CLOSE • EXECUTE LONGS ON 5M/15M BULL FVG"
    elif all(p[1] for p in pillars) and not is_bull_lean:
        sig, edge, voice_key = "STRONG BEARISH", "5/5 CONFIRMED CANDLE CLOSE SELL", "SELL"
        act = f"DXY BULLISH ({dxy.get('price', 0):.2f}) + COMPLETED CANDLE CLOSE • EXECUTE SHORTS ON 5M/15M BEAR FVG"
    elif is_bull_lean and raw > 10:
        sig, edge, voice_key = "WAIT", "BUY BIAS (WAITING FOR CANDLE CLOSE)", "WAIT"
        if not dxy_bull_gate:
            act = f"STEP 1 DXY GATE BLOCKED (DXY is {dxy_trend} → {dxy_imp}) • WAIT FOR DXY BEARISH"
        elif not not_sideways:
            act = "PRICE IN SIDEWAYS CONSOLIDATION • WAIT FOR BREAKOUT CANDLE CLOSE"
        elif not close_ok:
            act = "AWAITING COMPLETED 5M/15M CONFIRMATION CANDLE CLOSE"
        elif wt1_15 is not None and wt1_15 >= 60:
            act = f"WAVETREND OVEREXTENDED ({wt1_15:+.1f}) • WAIT FOR PULLBACK INTO BULL FVG"
        else:
            missing = ", ".join(name for name, ok in pillars if not ok)
            act = f"PENDING PILLARS: {missing}"
    elif not is_bull_lean and raw < -10:
        sig, edge, voice_key = "WAIT", "SELL BIAS (WAITING FOR CANDLE CLOSE)", "WAIT"
        if not dxy_bear_gate:
            act = f"STEP 1 DXY GATE BLOCKED (DXY is {dxy_trend} → {dxy_imp}) • WAIT FOR DXY BULLISH"
        elif not not_sideways:
            act = "PRICE IN SIDEWAYS CONSOLIDATION • WAIT FOR BREAKDOWN CANDLE CLOSE"
        elif not close_ok:
            act = "AWAITING COMPLETED 5M/15M CONFIRMATION CANDLE CLOSE"
        elif wt1_15 is not None and wt1_15 <= -60:
            act = f"WAVETREND OVERSOLD ({wt1_15:+.1f}) • WAIT FOR BOUNCE INTO BEAR FVG"
        else:
            missing = ", ".join(name for name, ok in pillars if not ok)
            act = f"PENDING PILLARS: {missing}"
    else:
        sig, edge, voice_key = "WAIT", "NEUTRAL / SIDEWAYS", "WAIT"
        act = f"DXY IS {dxy_trend.upper()} • WAIT FOR COMPLETED CANDLE CLOSE"

    return dict(signal=sig, edge=edge, action=act, confidence=conf, pillars=pillars, voice_key=voice_key, jarvis_text=JARVIS_SCRIPTS[voice_key])


# ============================== CHARTS ==============================
def base_layout(fig, height, title=None, margin=None):
    fig.update_layout(template="plotly_dark", height=height, font=dict(family="Inter, sans-serif", color="#cbd5e1", size=11),
                      paper_bgcolor=PANEL, plot_bgcolor="rgba(0,0,0,0)", margin=margin or dict(l=10, r=10, t=50, b=10),
                      hovermode="x unified", hoverlabel=dict(bgcolor="#0b1222", bordercolor="#334155"))
    if title:
        fig.update_layout(title=dict(text=title, x=0.01, y=0.97, font=dict(size=13.5, color="#f1f5f9")))
    return fig


def make_tf_chart(res: dict, height: int = 520) -> go.Figure:
    df, tf = res.get("df"), res["tf"].upper()
    if df is None or df.empty:
        return base_layout(go.Figure(), 300, title=f"XAUUSD {tf} - no data")

    d = df.copy()
    ma, sd = d["Close"].rolling(20).mean(), d["Close"].rolling(20).std()
    d["BBU"], d["BBL"] = ma + 2 * sd, ma - 2 * sd
    tr = pd.concat([d["High"] - d["Low"], (d["High"] - d["Close"].shift()).abs(), (d["Low"] - d["Close"].shift()).abs()], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1])
    z = max(atr * 0.35 if pd.notna(atr) else 0, 0.01)

    p = d.tail(90)
    x = p.index
    x_start, x_end = x[0], x[-1]
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.025, row_heights=[0.64, 0.14, 0.22])

    fig.add_trace(go.Scatter(x=x, y=p["BBU"], line=dict(width=0), hoverinfo="skip", showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=p["BBL"], line=dict(width=0), fill="tonexty", fillcolor="rgba(168,85,247,0.07)", name="Bollinger", hoverinfo="skip"), row=1, col=1)
    fig.add_trace(go.Candlestick(x=x, open=p["Open"], high=p["High"], low=p["Low"], close=p["Close"], name="XAUUSD",
                                 increasing=dict(line=dict(color=G, width=1), fillcolor="rgba(34,197,94,0.85)"),
                                 decreasing=dict(line=dict(color=R, width=1), fillcolor="rgba(239,68,68,0.85)")), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=p["EMA33"], name="EMA 33", line=dict(color="#facc15", width=1.6)), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=p["EMA200"], name="EMA 200", line=dict(color=C, width=1.8)), row=1, col=1)

    res_lvl, sup_lvl = res["resistance"], res["support"]
    fig.add_hrect(y0=res_lvl - z, y1=res_lvl + z, fillcolor="rgba(239,68,68,0.14)", line=dict(color="rgba(239,68,68,0.45)", width=1), row=1, col=1,
                  annotation_text=f"RESISTANCE ({res_lvl:,.2f})", annotation_position="top left", annotation_font=dict(size=11, color="#f87171"))
    fig.add_hrect(y0=sup_lvl - z, y1=sup_lvl + z, fillcolor="rgba(34,197,94,0.14)", line=dict(color="rgba(34,197,94,0.45)", width=1), row=1, col=1,
                  annotation_text=f"SUPPORT ({sup_lvl:,.2f})", annotation_position="bottom left", annotation_font=dict(size=11, color="#4ade80"))

    for fvg in res.get("imbalances", []):
        is_bull = fvg["type"] == "BULL_FVG"
        status = fvg["status"]
        x0 = max(fvg["start_ts"], x_start)
        x1 = fvg["event_ts"] if (status == "FILLED" and fvg["event_ts"] is not None) else x_end
        if x1 < x_start:
            continue

        if status == "OPEN":
            fill_c = "rgba(56,189,248,0.18)" if is_bull else "rgba(245,158,11,0.18)"
            line_c = "#38bdf8" if is_bull else "#f59e0b"
            dash_style = "solid"
            tag_txt = f"{'BULL' if is_bull else 'BEAR'} FVG • OPEN ({fvg['mid']:,.2f})"
        elif status == "SWEPT":
            fill_c = "rgba(168,85,247,0.24)"
            line_c = "#c084fc"
            dash_style = "dash"
            tag_txt = f"{'BULL' if is_bull else 'BEAR'} FVG • ⚡ SWEPT ({fvg['mid']:,.2f})"
        else:
            fill_c = "rgba(148,163,184,0.08)"
            line_c = "rgba(148,163,184,0.45)"
            dash_style = "dot"
            tag_txt = f"{'BULL' if is_bull else 'BEAR'} FVG • ✓ FILLED"

        fig.add_shape(
            type="rect",
            x0=x0, x1=x1, y0=fvg["bottom"], y1=fvg["top"],
            fillcolor=fill_c,
            line=dict(color=line_c, width=1.3, dash=dash_style),
            row=1, col=1,
        )
        fig.add_annotation(
            x=x1, y=fvg["top"] if is_bull else fvg["bottom"],
            text=f"<b>{tag_txt}</b>",
            showarrow=False,
            xanchor="right",
            yanchor="bottom" if is_bull else "top",
            font=dict(size=10, color=line_c),
            bgcolor="rgba(8,13,26,0.75)",
            borderpad=2,
            row=1, col=1,
        )

    last, first = float(p["Close"].iloc[-1]), float(p["Open"].iloc[0])
    tag = G if last >= first else R
    fig.add_hline(y=last, line=dict(color=tag, width=1, dash="dash"), row=1, col=1)
    fig.add_annotation(xref="paper", yref="y", x=1.0, y=last, text=f"<b>{last:,.2f}</b>", showarrow=False, xanchor="left",
                       bgcolor=tag, font=dict(color="#04110a", size=11), borderpad=3)

    vd = p["VOL_DELTA"]
    fig.add_trace(go.Bar(x=x, y=vd, marker_color=[G if v >= 0 else R for v in vd], opacity=0.75, name="Vol Delta"), row=2, col=1)
    fig.add_hline(y=0, line=dict(color="rgba(148,163,184,0.3)", width=1), row=2, col=1)

    wh = p["WT_HIST"]
    fig.add_trace(go.Bar(x=x, y=wh, marker_color=["rgba(34,197,94,0.45)" if v >= 0 else "rgba(239,68,68,0.45)" for v in wh], name="WT Impulse"), row=3, col=1)
    fig.add_trace(go.Scatter(x=x, y=p["WT1"], name="WT1 (Fast)", line=dict(color="#38bdf8", width=1.8)), row=3, col=1)
    fig.add_trace(go.Scatter(x=x, y=p["WT2"], name="WT2 (Trigger)", line=dict(color="#f59e0b", width=1.4, dash="dot")), row=3, col=1)
    fig.add_hrect(y0=60, y1=100, fillcolor="rgba(239,68,68,0.08)", line_width=0, row=3, col=1)
    fig.add_hrect(y0=-100, y1=-60, fillcolor="rgba(34,197,94,0.08)", line_width=0, row=3, col=1)
    fig.add_hline(y=0, line=dict(color="rgba(148,163,184,0.35)", width=1), row=3, col=1)

    base_layout(fig, height, title=f"XAUUSD {tf} (Closed-Candle Verified)  |  {res['bias']}  |  WaveTrend {res['wt1']:+.1f} ({res['wt_state']})  |  FVG: {res['fvg_summary']}", margin=dict(l=10, r=64, t=52, b=10))
    fig.update_layout(xaxis_rangeslider_visible=False, legend=dict(orientation="h", y=1.03, x=1, xanchor="right", font=dict(size=10)))
    fig.update_xaxes(gridcolor=GRID, tickformat="%I:%M %p<br>%b %d", showspikes=True, spikecolor="#475569", spikethickness=1,
                     spikemode="across", rangebreaks=[dict(bounds=["sat", "mon"])])
    fig.update_yaxes(gridcolor=GRID)
    fig.update_yaxes(range=[-100, 100], tickvals=[-60, 0, 60], row=3, col=1)
    return fig


def make_macro_chart(series, title, y_label, kind="bar", color=C, target=None, target_label="", height=290):
    fig = go.Figure()
    if series is None or len(series) == 0:
        return base_layout(fig, height, title=f"{title} - no data")
    if kind == "bar":
        fig.add_trace(go.Bar(x=series["date"], y=series["value"], marker_color=[G if v >= 0 else R for v in series["value"]],
                             text=[f"{v:+.1f}" for v in series["value"]], textposition="outside"))
    else:
        fig.add_trace(go.Scatter(x=series["date"], y=series["value"], mode="lines+markers", line=dict(color=color, width=2.4),
                                 marker=dict(size=6), fill="tozeroy", fillcolor=rgba(color, 0.12)))
    if target is not None:
        fig.add_hline(y=target, line_dash="dot", line_color=A, annotation_text=target_label, annotation_position="top left")
    base_layout(fig, height, title=title, margin=dict(l=10, r=10, t=44, b=10))
    fig.update_layout(showlegend=False, yaxis_title=y_label, hovermode="closest")
    fig.update_xaxes(gridcolor=GRID)
    fig.update_yaxes(gridcolor=GRID)
    return fig


def confidence_gauge(o: dict) -> go.Figure:
    col = G if "BULLISH" in o["signal"] else (R if "BEARISH" in o["signal"] else A)
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=o["confidence"], number=dict(suffix="%", font=dict(size=36, color="#f8fafc")),
        title=dict(text=f"{o['signal']}<br><span style='font-size:.7em;color:#94a3b8'>{o['edge']}</span>", font=dict(size=15, color=col)),
        gauge=dict(axis=dict(range=[0, 100], tickcolor="#475569"), bar=dict(color=col, thickness=0.28), bgcolor="rgba(0,0,0,0)", borderwidth=0,
                   steps=[dict(range=[0, 50], color="rgba(148,163,184,.08)"), dict(range=[50, 72], color="rgba(245,158,11,.13)"), dict(range=[72, 100], color="rgba(34,197,94,.15)")],
                   threshold=dict(line=dict(color="#facc15", width=3), thickness=0.8, value=72))))
    return base_layout(fig, 240, margin=dict(l=20, r=20, t=60, b=10))


def mtf_heatmap(tfr: dict) -> go.Figure:
    tfs = ["4h", "1h", "30m", "15m", "5m"]
    z, txt = [], []
    for t in tfs:
        r = tfr[t]
        wt1 = r["wt1"] if r["wt1"] is not None else 0.0
        z.append([r["score"], wt1 * 1.4, (r["buy_vol_pct"] - 50) * 4])
        txt.append([f"{r['score']:+d}", f"{wt1:+.1f} ({r['wt_state'].split()[0]})", f"{r['buy_vol_pct']:.0f}% buy"])
    fig = go.Figure(go.Heatmap(z=z, x=["Trend (EMA 33/200)", "WaveTrend (Zero-Lag)", "Vol Delta Flow"], y=[t.upper() for t in tfs], text=txt, texttemplate="%{text}",
                               zmin=-100, zmax=100, xgap=4, ygap=4, showscale=False, hoverinfo="skip",
                               colorscale=[[0, "#7f1d1d"], [0.5, "#111a2e"], [1, "#14532d"]], textfont=dict(size=12.5)))
    fig.update_yaxes(autorange="reversed")
    return base_layout(fig, 250, title="Multi-timeframe confluence (4H → 5M)", margin=dict(l=10, r=10, t=44, b=10))


def sparkline(df, chg=0.0) -> go.Figure:
    fig = go.Figure()
    if df is not None and not df.empty:
        y = df["Close"].tail(48)
        c = G if chg > 0.02 else (R if chg < -0.02 else "#94a3b8")
        fig.add_trace(go.Scatter(x=y.index, y=y.values, mode="lines", line=dict(color=c, width=1.8), fill="tozeroy", fillcolor=rgba(c, 0.13), hoverinfo="skip"))
        fig.update_yaxes(range=[y.min() * 0.9995, y.max() * 1.0005])
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=60, margin=dict(l=0, r=0, t=0, b=0), showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig


# ============================== SIDEBAR ==============================
econ_cal = fetch_economic_calendar()
cal_f, cal_a = extract_nfp_from_calendar(econ_cal)
live_basis = fetch_live_spot_basis()

if "last_voice_key" not in st.session_state:
    st.session_state["last_voice_key"] = None

with st.sidebar:
    st.title("⚡ Desk Controls")
    st.caption("Welcome, Indran • 5M-4H • J.A.R.V.I.S. AI")
    auto_refresh = st.toggle("🟢 Auto-Refresh Live Desk (60s)", value=True,
                             help="Automatically refreshes DXY, XAUUSD (5m-4h), signals, and charts every 60 seconds.")
    jarvis_voice = st.toggle("🎙️ J.A.R.V.I.S. AI Voice (Indran)", value=True,
                             help="Speaks a British male AI briefing for Indran whenever the signal shifts between BUY, SELL, and WAIT.")
    announce_wait = st.checkbox("Also speak WAIT status changes", value=True,
                                help="Speaks when returning to WAIT mode as well as BUY/SELL confirmations.")

    v1, v2, v3 = st.columns(3)
    if v1.button("🔊 Buy", use_container_width=True):
        trigger_jarvis_voice("BUY")
    if v2.button("🔊 Sell", use_container_width=True):
        trigger_jarvis_voice("SELL")
    if v3.button("🔊 Wait", use_container_width=True):
        trigger_jarvis_voice("WAIT")

    st.divider()
    gold_source = st.selectbox("Gold Feed", GOLD_OPTIONS, index=0,
                               help="GC=F (futures) is the reliable feed. XAUUSD=X often returns no intraday data on Yahoo, and the app then falls back to GC=F.")
    auto_sync, manual_offset = False, 0.0
    if gold_source == "GC=F":
        auto_sync = st.checkbox("Auto-Sync GC=F to Spot (XAUUSD=X)", value=True,
                                help=f"Shifts GC=F by the live Spot-Futures spread ({live_basis:+.2f} USD)." if live_basis is not None else "Shifts GC=F to Spot.")
        if not auto_sync:
            manual_offset = st.number_input("OANDA Spot Offset ($)", value=-36.30, step=0.50, format="%.2f",
                                            help="Enter -36.30 if GC=F is $36.30 above your OANDA price.")
    active_offset = (live_basis or 0.0) if (gold_source == "GC=F" and auto_sync) else manual_offset
    pivot_order = st.slider("S/R Pivot Confirmation Bars (Left/Right)", min_value=3, max_value=12, value=5,
                            help="Higher values lock onto major structural Support/Resistance swings; lower values react faster to intraday pivots.")
    if st.button("🔄 Refresh Now", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.divider()
    st.subheader("📅 NFP Forecast Simulator")
    st.caption("Rule: NFP Weak → Gold Rise | NFP Strong → Gold Fall")
    nfp_f = st.number_input("NFP Forecast (K jobs)", value=float(cal_f), step=5.0)
    nfp_a = st.number_input("NFP Actual / Expected (K jobs)", value=float(cal_a), step=5.0)
    use_nfp = st.checkbox("Apply NFP Forecast Bias to Signal", value=True)
    diff = nfp_a - nfp_f
    if not use_nfp or abs(diff) < 10:
        nfp_bias = "NEUTRAL (In-Line)"
    elif diff < 0:
        nfp_bias = "NFP WEAK → GOLD RISE (BULLISH)"
    else:
        nfp_bias = "NFP STRONG → GOLD FALL (BEARISH)"
    st.info(f"**NFP Bias:** {nfp_bias}")


# ============================== AUTO-REFRESHING LIVE DESK ==============================
@st.fragment(run_every=60 if auto_refresh else None)
def render_live_desk():
    now = dt.datetime.now(MYT)
    try:
        feed_used = gold_source
        if gold_source == TD_LABEL:
            tf_raw = fetch_td_timeframes(TD_KEY)
        else:
            tf_raw = fetch_xauusd_timeframes(gold_source, active_offset)
        if tf_raw["15m"].empty:
            alt = "XAUUSD=X" if gold_source == "GC=F" else "GC=F"
            alt_raw = fetch_xauusd_timeframes(alt, 0.0)
            if not alt_raw["15m"].empty:
                tf_raw, feed_used = alt_raw, alt
                st.warning(f"{gold_source} returned no data, so the app switched to {alt}.")
            else:
                st.warning("Yahoo Finance returned no gold data for either feed. Retrying automatically on next 60s cycle.")
        tfa = {k: analyze_timeframe(v, k, pivot_order=pivot_order) for k, v in tf_raw.items()}
        macro = fetch_macro_assets()
        fred = fetch_us_macro_fred()
        overall = compute_overall_prediction(tfa, macro, nfp_bias)
    except Exception as e:
        st.error(f"Data load failed: {e}")
        return

    sig = overall["signal"]
    vkey = overall["voice_key"]
    live_df = tf_raw["5m"] if not tf_raw["5m"].empty else tf_raw["15m"]
    gold_price = float(live_df["Close"].iloc[-1]) if not live_df.empty else None
    gp = f"${gold_price:,.2f}" if gold_price else "N/A"

    # Trigger J.A.R.V.I.S. AI Voice for Indran when signal state changes
    prev_vkey = st.session_state.get("last_voice_key")
    if jarvis_voice and vkey != prev_vkey:
        if vkey in ("BUY", "SELL") or (vkey == "WAIT" and announce_wait):
            trigger_jarvis_voice(vkey)
        st.toast(f"🎙️ J.A.R.V.I.S.: {overall['jarvis_text']}", icon="🤖")
    st.session_state["last_voice_key"] = vkey

    dxy_info = macro.get("DXY (US Dollar)", {})
    dxy_p = f"{dxy_info['price']:.2f}" if dxy_info.get("price") is not None else "N/A"
    dxy_pill = f'<span class="hud-pill">💵 DXY 15m: {dxy_p} ({dxy_info.get("trend", "N/A").upper()})</span>'
    voice_pill = '<span class="hud-pill">🎙️ J.A.R.V.I.S. • INDRAN</span>' if jarvis_voice else '<span class="hud-pill">🔇 VOICE MUTED</span>'

    # ============================== HEADER + BANNER ==============================
    offset_pill = f'<span class="hud-pill">Offset {active_offset:+.2f}</span>' if active_offset else ""
    live_badge = '<span class="hud-pill"><span class="live-dot"></span>AUTO 60s</span>' if auto_refresh else '<span class="hud-pill">⏸ PAUSED</span>'
    st.markdown(
        f'<div class="hud-header"><div><div class="hud-title">🥇 XAUUSD QUANT &amp; MACRO HUD</div>'
        f'<div style="font-size:.84rem;color:#94a3b8;margin-top:2px;">Commander Indran • Closed-Candle Verified • Zero-Lag WaveTrend + Vol Delta</div></div>'
        f'<div>{live_badge}{voice_pill}{dxy_pill}<span class="hud-pill">🕒 {now.strftime("%Y-%m-%d %I:%M:%S %p MYT")}</span>'
        f'<span class="hud-pill">⚡ {get_trading_session(now)}</span><span class="hud-pill">📡 {feed_used}</span>{offset_pill}</div></div>',
        unsafe_allow_html=True,
    )

    cls = "signal-bull" if "BULLISH" in sig else ("signal-bear" if "BEARISH" in sig else "signal-wait")
    barc = G if "BULLISH" in sig else (R if "BEARISH" in sig else A)

    pillar_chips = "".join(
        f'<span class="gate-chip {"gate-pass" if ok else "gate-fail"}">{"✓" if ok else "✗"} {label}</span>'
        for label, ok in overall.get("pillars", [])
    )

    st.markdown(
        f'<div class="{cls}"><div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">'
        f'<div style="max-width:76%;"><div style="font-size:.82rem;letter-spacing:1.2px;opacity:.8;font-weight:700;">AI TREND PREDICTION ENGINE (COMPLETED CANDLE CLOSE • ALL 5 MUST AGREE)</div>'
        f'<div style="font-size:2.2rem;font-weight:900;">{sig}</div>'
        f'<div style="font-size:.98rem;margin-top:4px;opacity:.95;"><b>Directional Edge:</b> {overall["edge"]} &nbsp;•&nbsp; <b>Next Action:</b> {overall["action"]}</div>'
        f'<div class="gate-strip">{pillar_chips}</div>'
        f'<div class="jarvis-box">🎙️ <b>J.A.R.V.I.S. Briefing:</b> "{overall["jarvis_text"]}"</div></div>'
        f'<div style="text-align:right;"><div style="font-size:.82rem;letter-spacing:1px;opacity:.8;font-weight:700;">LIVE XAUUSD</div>'
        f'<div class="mono" style="font-size:2rem;font-weight:700;">{gp}</div>'
        f'<div style="font-size:.92rem;margin-top:2px;">Confidence: <b>{overall["confidence"]}%</b></div>'
        f'<div class="conf-bar-bg"><div style="width:{overall["confidence"]}%;height:100%;background:{barc};border-radius:999px;"></div></div></div></div></div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-title">📈 Main Chart</div>', unsafe_allow_html=True)
    tf_pick = st.radio("Timeframe", ["5m", "15m", "30m", "1h", "4h"], index=1, horizontal=True, key="tf_pick")
    st.plotly_chart(make_tf_chart(tfa[tf_pick], 780), use_container_width=True)

    g1, g2 = st.columns([1, 1.5])
    g1.plotly_chart(confidence_gauge(overall), use_container_width=True, config=NOBAR)
    g2.plotly_chart(mtf_heatmap(tfa), use_container_width=True, config=NOBAR)

    # ============================== INTERMARKET ==============================
    st.markdown('<div class="section-title">🌍 Intermarket Drivers (15m Real-Time Gate): DXY • S&amp;P 500 • US 10Y Yield • WTI Oil</div>', unsafe_allow_html=True)
    st.caption("DXY is tracked on 15-minute completed intraday candles (EMA 33/200 + BOS structure) as Gate #1 every 60 seconds.")
    for col, (name, info) in zip(st.columns(4), macro.items()):
        chg = info["chg_pct"]
        bc = "badge-up" if chg > 0.02 else ("badge-down" if chg < -0.02 else "badge-flat")
        ar = "▲" if chg > 0.02 else ("▼" if chg < -0.02 else "•")
        pv = f"{info['price']:,.2f}" if info["price"] is not None else "N/A"
        extra = f" • {info['structure']}" if name == "DXY (US Dollar)" and info.get("structure") else ""
        with col:
            st.markdown(
                f'<div class="glass-card"><div class="card-label">{name} ({info["ticker"]}{extra})</div><div class="card-price">{pv}</div>'
                f'<span class="badge {bc}">{ar} {chg:+.2f}%</span>'
                f'<div class="impact-line">Trend: <b>{info["trend"]}</b> → <b>{info["gold_impact"]}</b></div></div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(sparkline(info["df"], chg), use_container_width=True, config=NOBAR)

    # ============================== US MACRO ==============================
    st.markdown('<div class="section-title">🇺🇸 US Macro Desk: NFP Forecast &amp; Economics (GDP • PCE • NFP)</div>', unsafe_allow_html=True)
    nfp, unr, gdp, pce, cpce = (fred.get(k, {}) for k in ("NFP", "UNRATE", "GDP", "PCE", "CORE_PCE"))

    def mcard(label, main, sub):
        return f'<div class="glass-card"><div class="card-label">{label}</div><div class="card-price">{main}</div><span class="badge badge-flat">{sub}</span></div>'

    def prev_txt(d, f):
        return f"Prev: {f.format(d['previous'])}" if d and d.get("previous") is not None else "Prev: N/A"

    left, right = st.columns([1.05, 1.45])
    with left:
        st.markdown("##### 📌 NFP Playbook & Latest Release")
        st.success("**NFP WEAK** (Actual < Forecast) → **GOLD RISE (Bullish XAUUSD)**")
        st.error("**NFP STRONG** (Actual > Forecast) → **GOLD FALL (Bearish XAUUSD)**")
        m1, m2 = st.columns(2)
        m1.markdown(mcard("US NFP (PAYEMS Change)", f"{nfp['latest']:+,.0f}K" if nfp else "N/A", prev_txt(nfp, "{:+,.0f}K"))
                    + mcard("US Real GDP (QoQ Ann.)", f"{gdp['latest']:.1f}%" if gdp else "N/A", prev_txt(gdp, "{:.1f}%")), unsafe_allow_html=True)
        m2.markdown(mcard("US Unemployment Rate", f"{unr['latest']:.1f}%" if unr else "N/A", prev_txt(unr, "{:.1f}%"))
                    + mcard("US Core PCE Inflation", f"{cpce['yoy']:.2f}% YoY" if cpce else "N/A", f"{cpce['mom']:+.2f}% MoM" if cpce else "N/A"), unsafe_allow_html=True)
        if pce:
            st.caption(f"Headline PCE: **{pce['yoy']:.2f}% YoY** ({pce['mom']:+.2f}% MoM) • FRED updated: {nfp.get('date', 'N/A')} (NFP), {gdp.get('date', 'N/A')} (GDP), {pce['date']} (PCE)")
    with right:
        st.markdown("##### 🗓️ Live US Economic Calendar (12-Hour MYT)")
        if not econ_cal.empty:
            st.dataframe(econ_cal, use_container_width=True, hide_index=True, height=345)
        else:
            st.warning("Public weekly calendar feed unavailable or rate-limited. FRED data on the left remains live.")

    st.markdown("##### 📈 US Macro Trend Charts")
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(make_macro_chart(nfp.get("series"), f"US NFP Monthly Change • {nfp['latest']:+,.0f}K" if nfp else "US NFP Monthly Change", "Jobs (K)", "bar"), use_container_width=True, config=NOBAR)
        st.plotly_chart(make_macro_chart(unr.get("series"), f"US Unemployment Rate • {unr['latest']:.1f}%" if unr else "US Unemployment Rate", "%", "line"), use_container_width=True, config=NOBAR)
    with c2:
        st.plotly_chart(make_macro_chart(gdp.get("series"), f"US Real GDP Growth (QoQ Ann.) • {gdp['latest']:.1f}%" if gdp else "US Real GDP Growth", "GDP %", "bar"), use_container_width=True, config=NOBAR)
        st.plotly_chart(make_macro_chart(cpce.get("series"), f"US Core PCE (YoY) • {cpce['yoy']:.2f}%" if cpce else "US Core PCE", "%", "line", "#facc15", 2.0, "Fed Target 2.0%"), use_container_width=True, config=NOBAR)

    # ============================== MULTI-TIMEFRAME ==============================
    st.markdown('<div class="section-title">📊 XAUUSD Multi-Timeframe Charts (5m / 15m / 30m / 1h / 4h)</div>', unsafe_allow_html=True)
    rows = []
    for t in ["4h", "1h", "30m", "15m", "5m"]:
        r = tfa[t]
        rows.append({"Timeframe": t.upper(), "Prediction": r["bias"], "Structure": r["structure"], "Imbalance (FVG)": r["fvg_summary"],
                     "WaveTrend (WT1)": f"{r['wt1']:+.1f} ({r['wt_state']})" if r["wt1"] is not None else "N/A",
                     "Buy Vol %": f"{r['buy_vol_pct']:.1f}%", "Resistance": f"{r['resistance']:.2f}" if r["resistance"] is not None else "N/A",
                     "Support": f"{r['support']:.2f}" if r["support"] is not None else "N/A"})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    if st.radio("Chart Layout", ["Grid (all 5)", "Tabs"], horizontal=True, key="chart_layout") == "Grid (all 5)":
        a, b = st.columns(2)
        for col, tf in ((a, "5m"), (b, "15m"), (a, "30m"), (b, "1h")):
            col.plotly_chart(make_tf_chart(tfa[tf], 460), use_container_width=True)
        st.plotly_chart(make_tf_chart(tfa["4h"], 460), use_container_width=True)
    else:
        for tab, tf in zip(st.tabs(["5m Sniper Entry", "15m Setup", "30m Structure", "1h Directional Bias", "4h Market Context"]), ["5m", "15m", "30m", "1h", "4h"]):
            with tab:
                st.plotly_chart(make_tf_chart(tfa[tf], 560), use_container_width=True)

    st.caption("For educational use only. Not financial advice. Data: Yahoo Finance, Twelve Data, FRED, ForexFactory public feed.")


render_live_desk()
