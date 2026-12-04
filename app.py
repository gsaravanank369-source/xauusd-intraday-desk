"""hud_visuals.py - drop-in visual upgrade for the XAUUSD Quant & Macro HUD.

Place next to your app file. Adds: terminal-grade typography, live ticker tape,
confidence gauge, multi-timeframe heatmap, macro sparklines and a pro candlestick
chart (Bollinger bands, ATR supply/demand zones, last-price tag, RSI pane,
weekend gaps removed).
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

NOBAR = {"displayModeBar": False}
GRID = "rgba(148,163,184,0.07)"
FONT = dict(family="Inter, Segoe UI, sans-serif", color="#cbd5e1", size=11)
PANEL = "rgba(8,13,26,0.72)"
GREEN, RED, AMBER, CYAN = "#22c55e", "#ef4444", "#f59e0b", "#38bdf8"

PRO_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, .stApp { font-family: 'Inter', sans-serif; }
.card-price, .hud-pill, .tick { font-family: 'JetBrains Mono', monospace !important; }
.stApp::before {
  content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0;
  background-image: linear-gradient(rgba(56,189,248,.035) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(56,189,248,.035) 1px, transparent 1px);
  background-size: 44px 44px;
  -webkit-mask-image: radial-gradient(ellipse at 50% 0%, #000 25%, transparent 78%);
          mask-image: radial-gradient(ellipse at 50% 0%, #000 25%, transparent 78%);
}
.live-dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:#22c55e;
  margin-right:6px; animation: pulse 1.8s infinite; }
@keyframes pulse { 0%{box-shadow:0 0 0 0 rgba(34,197,94,.7)} 70%{box-shadow:0 0 0 9px rgba(34,197,94,0)} 100%{box-shadow:0 0 0 0 rgba(34,197,94,0)} }
.ticker { overflow:hidden; white-space:nowrap; border:1px solid rgba(56,189,248,.2); border-radius:10px;
  background:rgba(15,23,42,.55); backdrop-filter:blur(10px); padding:8px 0; margin-bottom:12px; }
.ticker-track { display:inline-block; padding-left:100%; animation: scroll 45s linear infinite; }
.ticker:hover .ticker-track { animation-play-state: paused; }
@keyframes scroll { to { transform: translateX(-100%); } }
.tick { margin:0 26px; font-size:.82rem; color:#e2e8f0; }
.up { color:#4ade80; } .dn { color:#f87171; } .fl { color:#94a3b8; }
.signal-bull::after, .signal-bear::after, .signal-wait::after {
  content:""; position:absolute; top:0; left:-60%; width:40%; height:100%; pointer-events:none;
  background: linear-gradient(100deg, transparent, rgba(255,255,255,.07), transparent);
  animation: sheen 7s ease-in-out infinite; }
@keyframes sheen { 0%,60%{left:-60%} 100%{left:130%} }
.glass-card { box-shadow: 0 4px 24px rgba(0,0,0,.3), inset 0 1px 0 rgba(255,255,255,.05); }
div[data-testid="stPlotlyChart"] { border:1px solid rgba(148,163,184,.14); border-radius:14px; overflow:hidden;
  box-shadow:0 6px 26px rgba(0,0,0,.35); background:rgba(8,13,26,.5); }
button[data-baseweb="tab"] { font-weight:600; }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
</style>
"""


def inject_pro_css():
    st.markdown(PRO_CSS, unsafe_allow_html=True)


def _base_layout(fig, height, title=None, margin=None):
    fig.update_layout(
        template="plotly_dark", height=height, font=FONT,
        paper_bgcolor=PANEL, plot_bgcolor="rgba(0,0,0,0)",
        margin=margin or dict(l=10, r=10, t=50, b=10),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#0b1222", bordercolor="#334155", font=dict(size=11)),
    )
    if title:
        fig.update_layout(title=dict(text=title, x=0.01, y=0.97, font=dict(size=13.5, color="#f1f5f9")))
    return fig


def ticker_html(gold_price, macro_assets):
    def item(label, price, chg):
        cls = "up" if chg > 0.02 else ("dn" if chg < -0.02 else "fl")
        arrow = "▲" if chg > 0.02 else ("▼" if chg < -0.02 else "•")
        p = f"{price:,.2f}" if price is not None else "N/A"
        return f'<span class="tick">{label} <b>{p}</b> <span class="{cls}">{arrow} {chg:+.2f}%</span></span>'

    parts = ['<span class="tick"><span class="live-dot"></span><b>XAUUSD</b> '
             f'{"${:,.2f}".format(gold_price) if gold_price else "N/A"}</span>']
    for name, info in macro_assets.items():
        parts.append(item(name.split(" (")[0], info["price"], info["chg_pct"]))
    body = "".join(parts)
    return f'<div class="ticker"><div class="ticker-track">{body}{body}</div></div>'


def confidence_gauge(overall, height=240):
    sig = overall["signal"]
    col = GREEN if "BULLISH" in sig else (RED if "BEARISH" in sig else AMBER)
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=overall["confidence"],
        number=dict(suffix="%", font=dict(size=36, color="#f8fafc", family="JetBrains Mono")),
        title=dict(text=f"{sig}<br><span style='font-size:.7em;color:#94a3b8'>{overall['edge']}</span>",
                   font=dict(size=15, color=col)),
        gauge=dict(
            axis=dict(range=[0, 100], tickcolor="#475569", tickfont=dict(size=10)),
            bar=dict(color=col, thickness=0.28), bgcolor="rgba(0,0,0,0)", borderwidth=0,
            steps=[dict(range=[0, 50], color="rgba(148,163,184,.08)"),
                   dict(range=[50, 70], color="rgba(245,158,11,.13)"),
                   dict(range=[70, 100], color="rgba(34,197,94,.15)")],
            threshold=dict(line=dict(color="#facc15", width=3), thickness=0.8, value=70),
        ),
    ))
    return _base_layout(fig, height, margin=dict(l=20, r=20, t=60, b=10))


def mtf_heatmap(tf_analysis, height=240):
    tfs = ["4h", "1h", "30m", "15m"]
    cols = ["Trend", "Momentum (RSI)", "Order Flow"]
    z, text = [], []
    for tf in tfs:
        r = tf_analysis[tf]
        rsi = r["rsi"] if r["rsi"] is not None else 50.0
        z.append([r["score"], (rsi - 50) * 4, (r["buy_vol_pct"] - 50) * 4])
        text.append([f"{r['score']:+d}", f"{rsi:.0f}", f"{r['buy_vol_pct']:.0f}% buy"])
    fig = go.Figure(go.Heatmap(
        z=z, x=cols, y=[t.upper() for t in tfs], text=text, texttemplate="%{text}",
        zmin=-100, zmax=100, xgap=4, ygap=4, showscale=False,
        colorscale=[[0, "#7f1d1d"], [0.5, "#111a2e"], [1, "#14532d"]],
        hoverinfo="skip", textfont=dict(size=13, family="JetBrains Mono"),
    ))
    fig.update_yaxes(autorange="reversed")
    return _base_layout(fig, height, title="Multi-timeframe confluence", margin=dict(l=10, r=10, t=44, b=10))


def sparkline(df, chg=0.0, height=60):
    fig = go.Figure()
    if df is not None and not df.empty:
        y = df["Close"].tail(48)
        c = GREEN if chg > 0.02 else (RED if chg < -0.02 else "#94a3b8")
        fig.add_trace(go.Scatter(x=y.index, y=y.values, mode="lines", line=dict(color=c, width=1.8),
                                 fill="tozeroy", fillcolor=c.replace("#", "#") + "22", hoverinfo="skip"))
        fig.update_yaxes(range=[y.min() * 0.9995, y.max() * 1.0005])
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig


def pro_tf_chart(tf_res, height=520):
    df = tf_res.get("df", pd.DataFrame())
    tf = tf_res["tf"].upper()
    if df is None or df.empty:
        return _base_layout(go.Figure(), 300, title=f"XAUUSD {tf} - no data")

    d = df.copy()
    ma = d["Close"].rolling(20).mean()
    sd = d["Close"].rolling(20).std()
    d["BBU"], d["BBL"] = ma + 2 * sd, ma - 2 * sd
    tr = pd.concat([d["High"] - d["Low"], (d["High"] - d["Close"].shift()).abs(),
                    (d["Low"] - d["Close"].shift()).abs()], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1]) if len(d) > 14 else 0.0
    p = d.tail(90)
    x = p.index

    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.025,
                        row_heights=[0.66, 0.14, 0.20])

    # Bollinger cloud
    fig.add_trace(go.Scatter(x=x, y=p["BBU"], line=dict(width=0), hoverinfo="skip", showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=p["BBL"], line=dict(width=0), fill="tonexty",
                             fillcolor="rgba(168,85,247,0.07)", name="Bollinger", hoverinfo="skip"), row=1, col=1)

    fig.add_trace(go.Candlestick(
        x=x, open=p["Open"], high=p["High"], low=p["Low"], close=p["Close"], name="XAUUSD",
        increasing=dict(line=dict(color=GREEN, width=1), fillcolor="rgba(34,197,94,0.85)"),
        decreasing=dict(line=dict(color=RED, width=1), fillcolor="rgba(239,68,68,0.85)")), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=p["EMA20"], name="EMA 20", line=dict(color="#facc15", width=1.4)), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=p["EMA50"], name="EMA 50", line=dict(color=CYAN, width=1.4)), row=1, col=1)

    # ATR-based supply / demand zones around MLSR levels
    z = max(atr * 0.35, 0.01)
    if tf_res["swing_high"] is not None:
        fig.add_hrect(y0=tf_res["swing_high"] - z, y1=tf_res["swing_high"] + z, fillcolor="rgba(239,68,68,0.12)",
                      line_width=0, row=1, col=1, annotation_text="SUPPLY", annotation_position="top left",
                      annotation_font=dict(size=9, color="#f87171"))
    if tf_res["swing_low"] is not None:
        fig.add_hrect(y0=tf_res["swing_low"] - z, y1=tf_res["swing_low"] + z, fillcolor="rgba(34,197,94,0.12)",
                      line_width=0, row=1, col=1, annotation_text="DEMAND", annotation_position="bottom left",
                      annotation_font=dict(size=9, color="#4ade80"))

    # Last price tag
    last, first = float(p["Close"].iloc[-1]), float(p["Open"].iloc[0])
    tag = GREEN if last >= first else RED
    fig.add_hline(y=last, line=dict(color=tag, width=1, dash="dash"), row=1, col=1)
    fig.add_annotation(xref="paper", yref="y", x=1.0, y=last, text=f"<b>{last:,.2f}</b>", showarrow=False,
                       xanchor="left", bgcolor=tag, font=dict(color="#04110a", size=11), borderpad=3)

    # Volume
    vc = [GREEN if c >= o else RED for o, c in zip(p["Open"], p["Close"])]
    fig.add_trace(go.Bar(x=x, y=p["Volume"], marker_color=vc, opacity=0.6, name="Volume"), row=2, col=1)

    # RSI
    fig.add_trace(go.Scatter(x=x, y=p["RSI"], name="RSI 14", line=dict(color="#a78bfa", width=1.6),
                             fill="tozeroy", fillcolor="rgba(167,139,250,0.07)"), row=3, col=1)
    fig.add_hrect(y0=70, y1=100, fillcolor="rgba(239,68,68,0.07)", line_width=0, row=3, col=1)
    fig.add_hrect(y0=0, y1=30, fillcolor="rgba(34,197,94,0.07)", line_width=0, row=3, col=1)
    fig.add_hline(y=50, line=dict(color="rgba(148,163,184,.3)", width=1, dash="dot"), row=3, col=1)

    rsi = tf_res["rsi"] or 50
    _base_layout(fig, height, title=f"XAUUSD {tf}  |  {tf_res['bias']}  |  RSI {rsi:.1f}  |  {tf_res['structure']}",
                 margin=dict(l=10, r=64, t=52, b=10))
    fig.update_layout(xaxis_rangeslider_visible=False, showlegend=True,
                      legend=dict(orientation="h", y=1.03, x=1, xanchor="right", font=dict(size=10)))
    fig.update_xaxes(gridcolor=GRID, tickformat="%I:%M %p<br>%b %d", showspikes=True, spikecolor="#475569",
                     spikethickness=1, spikemode="across", rangebreaks=[dict(bounds=["sat", "mon"])])
    fig.update_yaxes(gridcolor=GRID, showspikes=True, spikecolor="#475569", spikethickness=1)
    fig.update_yaxes(range=[0, 100], tickvals=[30, 50, 70], row=3, col=1)
    return fig


def render_command_row(overall, tf_analysis):
    """Gauge + confluence heatmap, side by side."""
    c1, c2 = st.columns([1, 1.5])
    c1.plotly_chart(confidence_gauge(overall), use_container_width=True, config=NOBAR)
    c2.plotly_chart(mtf_heatmap(tf_analysis), use_container_width=True, config=NOBAR)
