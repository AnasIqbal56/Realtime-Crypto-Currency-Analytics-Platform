"""
dashboard.py — Task 7: Live Streamlit Dashboard
=================================================
Design: Skeuomorphic — brushed metal panels, embossed cards, glowing accents
Palette: Deep space black + Bitcoin gold + Electric cyan + Emerald green + Alert red

Requirements:
  KPI Cards:   Total Market Cap | Highest Gainer | Most Volatile | Avg Price
  Charts:      Market Cap Bar | Price Change | Volume | Volatility Ranking
  Behavior:    Auto-refresh every 60s, live DB, reflects ETL changes instantly

Run:
    streamlit run dashboard.py
"""

import time
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timezone

from database import setup_database
from analysis import get_all_analytics

# ---------------------------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="CryptoAnalytics Pro",
    page_icon="🪙",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Skeuomorphic CSS — Golden Taupe Light Theme
# Palette (all elements from this set only):
#   #FDFBD4   soft cream   — page background
#   #F5EFB8   warm parchment — card / raised surfaces
#   #EDE4A0   deeper parchment — inset / chart areas
#   #D4AF37   muted gold   — primary accent, borders
#   #BDB76B   warm taupe   — secondary accent, labels
#   #CE8946   warm amber   — tertiary, gains, highlights
#   #7A6020   dark gold-brown — body text, headings
#   #4A3800   deep brown   — strong contrast text
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@400;500;600;700&family=Share+Tech+Mono&family=Orbitron:wght@700;900&display=swap');

/* ── BODY ── */
html, body, .stApp {
    background-color: #FDFBD4 !important;
    font-family: 'Rajdhani', sans-serif;
    color: #4A3800;
}

/* ── MAIN CONTENT AREA ── */
.main .block-container {
    padding: 1.5rem 2rem 2rem 2rem !important;
    max-width: 100% !important;
    background-color: #FDFBD4 !important;
}

/* ── SCROLLBAR ── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #F5EFB8; }
::-webkit-scrollbar-thumb { background: #D4AF37; border-radius: 3px; }

/* ── HEADER BANNER ── */
.crypto-header {
    background:
        linear-gradient(135deg,
            rgba(212,175,55,0.18) 0%,
            rgba(206,137,70,0.10) 50%,
            rgba(253,251,212,0) 100%),
        linear-gradient(180deg, #F0E898 0%, #FDFBD4 100%);
    border: 1px solid rgba(212,175,55,0.55);
    border-radius: 16px;
    padding: 28px 36px;
    margin-bottom: 28px;
    position: relative;
    overflow: hidden;
    box-shadow:
        0 1px 0 rgba(255,255,240,0.9) inset,
        0 -1px 0 rgba(180,140,20,0.25) inset,
        0 8px 32px rgba(180,140,20,0.15),
        0 2px 6px rgba(180,140,20,0.10);
}
.crypto-header::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(212,175,55,0.8), rgba(206,137,70,0.5), transparent);
}
.header-title {
    font-family: 'Orbitron', sans-serif;
    font-size: 28px;
    font-weight: 900;
    letter-spacing: 2px;
    background: linear-gradient(90deg, #7A6020, #D4AF37, #CE8946);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0 0 6px 0;
    text-shadow: none;
}
.header-sub {
    font-size: 13px;
    color: #BDB76B;
    letter-spacing: 1px;
    font-family: 'Share Tech Mono', monospace;
}
.header-time {
    font-family: 'Share Tech Mono', monospace;
    font-size: 12px;
    color: #7A6020;
    text-align: right;
    opacity: 0.9;
}
.pulse-dot {
    display: inline-block;
    width: 8px; height: 8px;
    background: #CE8946;
    border-radius: 50%;
    margin-right: 6px;
    box-shadow: 0 0 8px rgba(206,137,70,0.6);
    animation: pulse 2s infinite;
}
@keyframes pulse {
    0%, 100% { opacity: 1; box-shadow: 0 0 8px rgba(206,137,70,0.6); }
    50%       { opacity: 0.5; box-shadow: 0 0 18px rgba(206,137,70,0.9); }
}

/* ── SECTION LABEL ── */
.section-label {
    font-family: 'Rajdhani', sans-serif;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: #7A6020;
    padding: 6px 0 10px 0;
    display: flex;
    align-items: center;
    gap: 10px;
}
.section-label::after {
    content: '';
    flex: 1;
    height: 1px;
    background: linear-gradient(90deg, rgba(212,175,55,0.55), transparent);
}

/* ── KPI CARDS — embossed warm parchment ── */
.kpi-card {
    background:
        linear-gradient(160deg,
            #FFFEF5 0%,
            #FBF5D8 50%,
            #F5EFB8 100%);
    border-radius: 14px;
    padding: 22px 20px 18px 20px;
    text-align: center;
    position: relative;
    overflow: hidden;
    border: 1px solid rgba(212,175,55,0.45);
    box-shadow:
        0 1px 0 rgba(255,255,255,0.95) inset,
        0 -1px 0 rgba(180,140,20,0.2) inset,
        2px 0 0 rgba(255,255,255,0.7) inset,
        -2px 0 0 rgba(180,140,20,0.08) inset,
        0 8px 24px rgba(180,140,20,0.12),
        0 2px 6px rgba(180,140,20,0.08);
    transition: transform 0.2s, box-shadow 0.2s;
    margin-bottom: 8px;
}
.kpi-card:hover {
    transform: translateY(-2px);
    box-shadow:
        0 1px 0 rgba(255,255,255,0.95) inset,
        0 -1px 0 rgba(180,140,20,0.25) inset,
        0 14px 36px rgba(180,140,20,0.18),
        0 0 24px rgba(212,175,55,0.15);
}
.kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 10%; right: 10%;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.95), transparent);
}

.kpi-icon {
    font-size: 22px;
    margin-bottom: 8px;
    filter: drop-shadow(0 2px 4px rgba(180,140,20,0.3));
}
.kpi-label {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    color: #BDB76B;
    margin-bottom: 10px;
    font-family: 'Rajdhani', sans-serif;
}
.kpi-value {
    font-family: 'Orbitron', sans-serif;
    font-size: 22px;
    font-weight: 700;
    color: #4A3800;
    margin-bottom: 6px;
    text-shadow: 0 1px 0 rgba(255,255,255,0.8);
    line-height: 1.2;
}
.kpi-sub-green {
    font-size: 13px;
    font-weight: 600;
    color: #CE8946;
    font-family: 'Share Tech Mono', monospace;
}
.kpi-sub-gold {
    font-size: 13px;
    font-weight: 600;
    color: #7A6020;
    font-family: 'Share Tech Mono', monospace;
}
.kpi-sub-cyan {
    font-size: 13px;
    font-weight: 600;
    color: #BDB76B;
    font-family: 'Share Tech Mono', monospace;
}
.kpi-sub-red {
    font-size: 13px;
    font-weight: 600;
    color: #8B3A0F;
    font-family: 'Share Tech Mono', monospace;
}

/* ── CHART WRAPPER ── */
.chart-panel {
    background: #F5EFB8;
    border: 1px solid rgba(212,175,55,0.4);
    border-radius: 14px;
    padding: 4px;
    box-shadow:
        0 1px 0 rgba(255,255,255,0.9) inset,
        0 -1px 0 rgba(180,140,20,0.15) inset,
        0 6px 20px rgba(180,140,20,0.1);
    margin-bottom: 16px;
}
.chart-label {
    font-family: 'Rajdhani', sans-serif;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #7A6020;
    padding: 10px 16px 4px 16px;
}

/* ── SIDEBAR ── */
[data-testid="stSidebar"] {
    background:
        linear-gradient(180deg, #F0E898 0%, #F5EFB8 100%) !important;
    border-right: 1px solid rgba(212,175,55,0.4) !important;
}
[data-testid="stSidebar"] .block-container {
    padding: 1.5rem 1rem !important;
    background: transparent !important;
}

/* sidebar text override */
[data-testid="stSidebar"] * {
    color: #4A3800 !important;
}

/* ── SIDEBAR METRIC ── */
[data-testid="stMetric"] {
    background: linear-gradient(135deg, #FFFEF5, #F5EFB8);
    border: 1px solid rgba(212,175,55,0.4);
    border-radius: 10px;
    padding: 12px 14px;
    box-shadow: 0 3px 10px rgba(180,140,20,0.12), 0 1px 0 rgba(255,255,255,0.9) inset;
    margin-bottom: 8px;
}
[data-testid="stMetricLabel"] {
    font-size: 11px !important;
    letter-spacing: 1.5px !important;
    color: #BDB76B !important;
}
[data-testid="stMetricValue"] {
    font-family: 'Orbitron', sans-serif !important;
    font-size: 18px !important;
    color: #7A6020 !important;
}

/* ── TABS ── */
[data-testid="stTabs"] button {
    font-family: 'Rajdhani', sans-serif;
    font-weight: 600;
    letter-spacing: 1px;
    font-size: 13px;
    color: #BDB76B !important;
    border-radius: 8px 8px 0 0 !important;
    background: transparent !important;
}
[data-testid="stTabs"] button[aria-selected="true"] {
    color: #7A6020 !important;
    border-bottom: 2px solid #D4AF37 !important;
    background: rgba(212,175,55,0.12) !important;
}

/* ── DATAFRAME ── */
[data-testid="stDataFrame"] {
    border: 1px solid rgba(212,175,55,0.35) !important;
    border-radius: 10px;
    background: #FFFEF5 !important;
}

/* ── BUTTON ── */
.stButton button {
    background: linear-gradient(135deg, #F5EFB8, #EDE4A0) !important;
    border: 1px solid rgba(212,175,55,0.6) !important;
    color: #7A6020 !important;
    font-family: 'Rajdhani', sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: 1.5px !important;
    border-radius: 8px !important;
    box-shadow: 0 3px 10px rgba(180,140,20,0.15), 0 1px 0 rgba(255,255,255,0.9) inset !important;
    transition: all 0.2s !important;
}
.stButton button:hover {
    background: linear-gradient(135deg, #EDE4A0, #E0D480) !important;
    box-shadow: 0 4px 16px rgba(180,140,20,0.22), 0 1px 0 rgba(255,255,255,0.8) inset !important;
    border-color: rgba(212,175,55,0.9) !important;
}

/* ── TOGGLE & SLIDER ── */
[data-testid="stToggle"] { accent-color: #D4AF37; }

/* ── DIVIDER ── */
hr {
    border: none !important;
    height: 1px !important;
    background: linear-gradient(90deg, transparent, rgba(212,175,55,0.5), rgba(189,183,107,0.3), transparent) !important;
    margin: 20px 0 !important;
}

/* ── LIVE STATUS BADGE ── */
.live-badge {
    display: inline-flex;
    align-items: center;
    background: linear-gradient(135deg, rgba(206,137,70,0.2), rgba(206,137,70,0.08));
    border: 1px solid rgba(206,137,70,0.6);
    border-radius: 20px;
    padding: 5px 14px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: #8B5E1A;
    font-family: 'Rajdhani', sans-serif;
    text-transform: uppercase;
    box-shadow: 0 2px 8px rgba(206,137,70,0.2), 0 1px 0 rgba(255,255,255,0.8) inset;
}

/* ── REFRESH TICKER ── */
.refresh-ticker {
    font-family: 'Share Tech Mono', monospace;
    font-size: 11px;
    color: #BDB76B;
    text-align: center;
    padding: 8px;
    background: rgba(212,175,55,0.1);
    border: 1px solid rgba(212,175,55,0.25);
    border-radius: 6px;
    letter-spacing: 1px;
}

/* ── HIDE STREAMLIT CHROME ── */
#MainMenu                          { display: none !important; }
footer                             { display: none !important; }
[data-testid="stDecoration"]       { display: none !important; }
[data-testid="stStatusWidget"]     { visibility: hidden !important; }

/* Make the top header bar invisible but keep it in the DOM (sidebar toggle lives here) */
[data-testid="stHeader"] {
    background: transparent !important;
    border-bottom: none !important;
    box-shadow: none !important;
    height: 0 !important;
    min-height: 0 !important;
    overflow: visible !important;
    padding: 0 !important;
}
[data-testid="stToolbar"] {
    display: none !important;
}

/* Remove the top gap */
.main .block-container             { padding-top: 1.5rem !important; }
section[data-testid="stMain"] > div:first-child { padding-top: 0 !important; }

/* Sidebar expand/collapse arrow — both testid variants Streamlit uses */
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"] {
    visibility: visible !important;
    display: flex !important;
    position: fixed !important;
    top: 50vh !important;
    left: 0 !important;
    z-index: 999 !important;
    background: linear-gradient(135deg, #F5EFB8, #EDE4A0) !important;
    border: 1px solid rgba(212,175,55,0.7) !important;
    border-left: none !important;
    border-radius: 0 8px 8px 0 !important;
    box-shadow: 3px 3px 10px rgba(180,140,20,0.25) !important;
    padding: 10px 6px !important;
}
[data-testid="collapsedControl"]:hover,
[data-testid="stSidebarCollapsedControl"]:hover {
    background: linear-gradient(135deg, #EDE4A0, #D4AF37) !important;
}
[data-testid="collapsedControl"] svg,
[data-testid="stSidebarCollapsedControl"] svg {
    fill: #7A6020 !important;
    color: #7A6020 !important;
}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# DB Bootstrap (runs once)
# ---------------------------------------------------------------------------
@st.cache_resource
def init_db():
    setup_database()
    return True

init_db()


# ---------------------------------------------------------------------------
# Data Fetching (cached 55s TTL)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=55)
def load_dashboard_data():
    return get_all_analytics()


@st.cache_data(ttl=55)
def get_snapshot_count():
    from database import get_connection, release_connection
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM crypto_market;")
    count = cur.fetchone()[0]
    release_connection(conn)
    return count


# ---------------------------------------------------------------------------
# Formatting Helpers
# ---------------------------------------------------------------------------
def fmt_currency(value: float, decimals: int = 2) -> str:
    if value >= 1_000_000_000_000:
        return f"${value/1_000_000_000_000:.2f}T"
    elif value >= 1_000_000_000:
        return f"${value/1_000_000_000:.2f}B"
    elif value >= 1_000_000:
        return f"${value/1_000_000:.2f}M"
    else:
        return f"${value:,.{decimals}f}"

def fmt_pct(value: float) -> str:
    arrow = "▲" if value >= 0 else "▼"
    return f"{arrow} {abs(value):.2f}%"


# ---------------------------------------------------------------------------
# Plotly chart theme constants
# ---------------------------------------------------------------------------
# Golden Taupe palette constants — light theme
BG_DEEP   = "#FDFBD4"      # chart background — soft cream
BG_PANEL  = "#F5EFB8"      # chart plot area — warm parchment
GRID_CLR  = "rgba(189,183,107,0.35)"   # taupe grid lines
FONT_CLR  = "#4A3800"      # dark warm brown text
GOLD      = "#D4AF37"      # muted gold (primary)
CYAN      = "#BDB76B"      # warm taupe (secondary)
GREEN     = "#CE8946"      # warm amber (gain)
RED       = "#8B3A0F"      # burnt sienna (loss)
INDIGO    = "#7A6020"      # dark gold-brown (labels/borders)


def apply_chart_theme(fig, title: str = "", height: int = 400):
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(family="Rajdhani, sans-serif", size=13, color=INDIGO),
            x=0.0,
            xanchor="left",
            pad=dict(l=10, t=4),
        ),
        paper_bgcolor=BG_DEEP,
        plot_bgcolor=BG_PANEL,
        font=dict(color=FONT_CLR, family="Rajdhani, sans-serif", size=11),
        margin=dict(t=52, b=60, l=16, r=16),
        height=height,
        legend=dict(
            bgcolor="rgba(245,239,184,0.9)",
            bordercolor=GOLD,
            borderwidth=1,
            font=dict(color=FONT_CLR),
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        showline=True,
        linecolor=GRID_CLR,
        tickfont=dict(color=INDIGO),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor=GRID_CLR,
        zeroline=False,
        showline=False,
        tickfont=dict(color=INDIGO),
    )
    return fig


# ---------------------------------------------------------------------------
# Sidebar — skeuomorphic metal panel
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style='
        font-family: Orbitron, sans-serif;
        font-size: 14px;
        font-weight: 900;
        letter-spacing: 2px;
        color: #7A6020;
        margin-bottom: 4px;
    '>⚙ CONTROL PANEL</div>
    <div style='
        height: 1px;
        background: linear-gradient(90deg, #D4AF37, rgba(189,183,107,0.4), transparent);
        margin-bottom: 18px;
    '></div>
    """, unsafe_allow_html=True)

    auto_refresh     = st.toggle("Auto-Refresh", value=True)
    refresh_interval = st.slider("Interval (seconds)", 30, 300, 60, step=10)

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("""
    <div style='
        font-size: 10px; font-weight: 700; letter-spacing: 2.5px;
        text-transform: uppercase; color: #BDB76B; margin-bottom: 10px;
    '>PIPELINE STATS</div>
    """, unsafe_allow_html=True)

    snapshot_count = get_snapshot_count()
    st.metric("DB Snapshots", f"{snapshot_count:,}")
    st.metric("Coins Tracked", "20")
    st.metric("ETL Cadence", "5 min")

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Force Refresh"):
        st.cache_data.clear()
        st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        "<div class='live-badge'><span class='pulse-dot'></span>LIVE</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div style='font-size:10px; color:#BDB76B; margin-top:6px; font-family:Share Tech Mono,monospace;'>"
        "Supabase PostgreSQL 17.6</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Load Data
# ---------------------------------------------------------------------------
try:
    data   = load_dashboard_data()
    df     = data["full_snapshot"]
    vol_df = data["volatility_ranking"]
except Exception as e:
    st.error(f"Failed to load data: {e}")
    st.info("Make sure the ETL pipeline has run at least once: `python etl_pipeline.py`")
    st.stop()

if df.empty:
    st.warning("No data in database yet. Run `python etl_pipeline.py` first.")
    st.stop()


# ---------------------------------------------------------------------------
# Header Banner
# ---------------------------------------------------------------------------
now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d  %H:%M:%S UTC")

st.markdown(f"""
<div class='crypto-header'>
    <table width='100%' cellspacing='0' cellpadding='0'><tr>
        <td>
            <div class='header-title'>🪙 CRYPTOANALYTICS PRO</div>
            <div class='header-sub'>REAL-TIME MARKET INTELLIGENCE  ·  TOP 20 COINS  ·  COINGECKO API</div>
        </td>
        <td style='text-align:right; vertical-align:top;'>
            <div class='header-time'>🕐 {now_str}</div>
            <div style='margin-top:6px;'>
                <span class='live-badge'><span class='pulse-dot'></span>LIVE DATA</span>
            </div>
        </td>
    </tr></table>
</div>
""", unsafe_allow_html=True)


# ===========================================================================
# KPI CARDS
# ===========================================================================
st.markdown("<div class='section-label'>📈 KEY METRICS</div>", unsafe_allow_html=True)

kpi1, kpi2, kpi3, kpi4 = st.columns(4)

total_mcap = data["total_market_value"]
with kpi1:
    st.markdown(f"""
    <div class='kpi-card'>
        <div class='kpi-icon'>💰</div>
        <div class='kpi-label'>Total Market Cap</div>
        <div class='kpi-value'>{fmt_currency(total_mcap)}</div>
        <div class='kpi-sub-gold'>Top 20 Combined</div>
    </div>""", unsafe_allow_html=True)

gainer     = data["highest_gainer"]
gainer_pct = gainer.get("price_change_24h", 0)
pct_class  = "kpi-sub-green" if gainer_pct >= 0 else "kpi-sub-red"
with kpi2:
    st.markdown(f"""
    <div class='kpi-card'>
        <div class='kpi-icon'>🚀</div>
        <div class='kpi-label'>Highest Gainer 24h</div>
        <div class='kpi-value'>{gainer.get('name', 'N/A')}</div>
        <div class='{pct_class}'>{fmt_pct(gainer_pct)} · {fmt_currency(gainer.get("current_price", 0))}</div>
    </div>""", unsafe_allow_html=True)

volatile  = data["most_volatile"]
vol_score = volatile.get("volatility_score", 0)
with kpi3:
    st.markdown(f"""
    <div class='kpi-card'>
        <div class='kpi-icon'>⚡</div>
        <div class='kpi-label'>Most Volatile</div>
        <div class='kpi-value'>{volatile.get('name', 'N/A')}</div>
        <div class='kpi-sub-cyan'>Score {vol_score/1_000_000_000:.2f}B</div>
    </div>""", unsafe_allow_html=True)

avg_price = data["avg_price"]
with kpi4:
    st.markdown(f"""
    <div class='kpi-card'>
        <div class='kpi-icon'>📊</div>
        <div class='kpi-label'>Average Price</div>
        <div class='kpi-value'>{fmt_currency(avg_price)}</div>
        <div class='kpi-sub-gold'>Across 20 Coins</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# ===========================================================================
# CHART ROW 1 — Market Cap + Price Change
# ===========================================================================
st.markdown("<div class='section-label'>💰 MARKET CAP  &amp;  PRICE ACTION</div>", unsafe_allow_html=True)

c1, c2 = st.columns(2)

with c1:
    top10 = df.nlargest(10, "market_cap").reset_index(drop=True)
    n = len(top10)
    # Gold → cyan gradient; guard against single-bar edge case
    def _grad_color(i, total):
        t = i / max(total - 1, 1)
        r = int(245 * (1 - t))
        g = int(166 + (212 - 166) * t)
        b = int(35  + (255 - 35)  * t)
        return f"rgba({r},{g},{b},0.85)"
    bar_colors = [_grad_color(i, n) for i in range(n)]
    fig1 = go.Figure(go.Bar(
        x=top10["name"],
        y=top10["market_cap"],
        marker=dict(color=bar_colors, line=dict(width=0)),
        text=top10["market_cap"].apply(fmt_currency),
        textposition="outside",
        textfont=dict(size=10, color=FONT_CLR),
    ))
    apply_chart_theme(fig1, "Market Cap — Top 10", height=400)
    fig1.update_layout(xaxis_tickangle=-30)
    fig1.update_yaxes(showgrid=True, gridcolor=GRID_CLR)
    st.plotly_chart(fig1)

with c2:
    df_s   = df.sort_values("price_change_24h", ascending=False)
    colors = [GREEN if v >= 0 else RED for v in df_s["price_change_24h"]]
    fig2   = go.Figure(go.Bar(
        x=df_s["name"],
        y=df_s["price_change_24h"],
        marker=dict(
            color=colors,
            line=dict(width=0),
            opacity=0.85,
        ),
        text=[f"{v:+.2f}%" for v in df_s["price_change_24h"]],
        textposition="outside",
        textfont=dict(size=10, color=FONT_CLR),
    ))
    apply_chart_theme(fig2, "24h Price Change % — All Coins", height=400)
    fig2.update_layout(
        xaxis_tickangle=-35,
        shapes=[dict(
            type="line", xref="paper", x0=0, x1=1,
            yref="y", y0=0, y1=0,
            line=dict(color=INDIGO, width=1, dash="dot"),
        )],
    )
    st.plotly_chart(fig2)


# ===========================================================================
# CHART ROW 2 — Volume + Volatility
# ===========================================================================
st.markdown("<div class='section-label'>⚡ VOLUME  &amp;  VOLATILITY</div>", unsafe_allow_html=True)

c3, c4 = st.columns(2)

with c3:
    top_v = df.nlargest(10, "total_volume").sort_values("total_volume").reset_index(drop=True)
    nv = len(top_v)
    # Gold taupe → warm taupe gradient
    vol_colors = [
        f"rgba({int(189 + (206 - 189) * i / max(nv-1,1))},"
        f"{int(183 + (137 - 183) * i / max(nv-1,1))},"
        f"{int(107 + (70  - 107) * i / max(nv-1,1))},0.82)"
        for i in range(nv)
    ]
    fig3  = go.Figure(go.Bar(
        y=top_v["name"],
        x=top_v["total_volume"],
        orientation="h",
        marker=dict(color=vol_colors, line=dict(width=0), opacity=0.9),
        text=[fmt_currency(v) for v in top_v["total_volume"]],
        textposition="outside",
        textfont=dict(size=10, color=FONT_CLR),
    ))
    apply_chart_theme(fig3, "24h Trading Volume — Top 10", height=400)
    fig3.update_xaxes(showgrid=True, gridcolor=GRID_CLR)
    fig3.update_yaxes(showgrid=False)
    st.plotly_chart(fig3)

with c4:
    vt10 = vol_df.head(10).copy()
    vt10["vs_B"] = vt10["volatility_score"] / 1_000_000_000
    vt10 = vt10.sort_values("vs_B").reset_index(drop=True)
    nk = len(vt10)
    # Warm taupe → muted gold gradient
    vola_colors = [
        f"rgba({int(189 + (212 - 189) * i / max(nk-1,1))},"
        f"{int(183 + (175 - 183) * i / max(nk-1,1))},"
        f"{int(107 + (55  - 107) * i / max(nk-1,1))},0.88)"
        for i in range(nk)
    ]
    fig4 = go.Figure(go.Bar(
        y=vt10["name"],
        x=vt10["vs_B"],
        orientation="h",
        marker=dict(color=vola_colors, line=dict(width=0), opacity=0.95),
        text=[f"{v:.2f}B" for v in vt10["vs_B"]],
        textposition="outside",
        textfont=dict(size=10, color=FONT_CLR),
    ))
    apply_chart_theme(fig4, "Volatility Ranking  (|Δ24h%| × Volume)", height=400)
    fig4.update_xaxes(showgrid=True, gridcolor=GRID_CLR)
    fig4.update_yaxes(showgrid=False)
    st.plotly_chart(fig4)


# ===========================================================================
# DATA TABLES
# ===========================================================================
st.markdown("<div class='section-label'>📋 MARKET DATA TABLES</div>", unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs([
    "🏆  Top 5 Gainers",
    "💰  Top 5 Market Cap",
    "⚡  Full Volatility Ranking",
])

with tab1:
    g = data["top_gainers"].copy()
    g["current_price"]    = g["current_price"].apply(fmt_currency)
    g["price_change_24h"] = g["price_change_24h"].apply(lambda v: f"{v:+.2f}%")
    g["market_cap"]       = g["market_cap"].apply(fmt_currency)
    g = g.drop(columns=["extracted_at"], errors="ignore")
    g.columns = ["Name", "Symbol", "Price", "24h Change", "Market Cap"]
    st.dataframe(g, hide_index=True)

with tab2:
    m = data["top_market_cap"].copy()
    m["current_price"] = m["current_price"].apply(fmt_currency)
    m["market_cap"]    = m["market_cap"].apply(fmt_currency)
    m["total_volume"]  = m["total_volume"].apply(fmt_currency)
    m = m.drop(columns=["extracted_at"], errors="ignore")
    m.columns = ["Name", "Symbol", "Rank", "Price", "Market Cap", "Volume"]
    st.dataframe(m, hide_index=True)

with tab3:
    v = data["volatility_ranking"].copy()
    v["current_price"]    = v["current_price"].apply(fmt_currency)
    v["price_change_24h"] = v["price_change_24h"].apply(lambda v: f"{v:+.2f}%")
    v["total_volume"]     = v["total_volume"].apply(fmt_currency)
    v["volatility_score"] = v["volatility_score"].apply(lambda x: f"{x/1_000_000_000:.3f}B")
    v.columns = ["Rank", "Name", "Symbol", "24h Change", "Volume", "Volatility Score", "Price"]
    st.dataframe(v, hide_index=True)


# ===========================================================================
# FOOTER + AUTO-REFRESH
# ===========================================================================
st.markdown("""
<div style='
    margin-top: 32px;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(212,175,55,0.5), rgba(189,183,107,0.3), transparent);
'></div>
<div style='
    display: flex;
    justify-content: space-between;
    padding: 14px 4px 4px 4px;
    font-family: Share Tech Mono, monospace;
    font-size: 11px;
    color: #BDB76B;
    letter-spacing: 0.5px;
'>
    <span style='color:#8a7d5a;'>📡&nbsp; DATA SOURCE: COINGECKO PUBLIC API</span>
    <span style='color:#8a7d5a;'>🗄️&nbsp; SUPABASE POSTGRESQL 17.6</span>
    <span style='color:#8a7d5a;'>🔄&nbsp; ETL INTERVAL: EVERY 5 MINUTES</span>
</div>
""", unsafe_allow_html=True)

refresh_slot = st.empty()

if auto_refresh:
    for remaining in range(refresh_interval, 0, -1):
        refresh_slot.markdown(
            f"<div class='refresh-ticker'>⟳  AUTO-REFRESH IN  {remaining}s  ·  "
            f"DB SNAPSHOTS: {snapshot_count:,}</div>",
            unsafe_allow_html=True,
        )
        time.sleep(1)
    st.cache_data.clear()
    st.rerun()
