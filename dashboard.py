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

/* ── SIDEBAR — dark chocolate so it's always distinct from cream main area ── */
[data-testid="stSidebar"],
[data-testid="stSidebar"] > div,
[data-testid="stSidebarContent"] {
    background: linear-gradient(180deg, #1E0F00 0%, #2A1500 60%, #1E0F00 100%) !important;
    border-right: 2px solid rgba(212,175,55,0.45) !important;
    min-width: 240px !important;
}
[data-testid="stSidebar"] .block-container {
    padding: 1.2rem 1rem !important;
    background: transparent !important;
}
[data-testid="stSidebar"] * { color: #F5EFB8 !important; }

/* sidebar metrics */
[data-testid="stSidebar"] [data-testid="stMetric"] {
    background: rgba(212,175,55,0.10) !important;
    border: 1px solid rgba(212,175,55,0.3) !important;
    border-radius: 8px !important; padding: 10px 12px !important;
    box-shadow: none !important; margin-bottom: 6px !important;
}
[data-testid="stSidebar"] [data-testid="stMetricLabel"] p {
    font-size: 10px !important; letter-spacing: 1.5px !important;
    color: #BDB76B !important; text-transform: uppercase !important;
}
[data-testid="stSidebar"] [data-testid="stMetricValue"] {
    font-family: 'Orbitron', sans-serif !important;
    font-size: 16px !important; color: #D4AF37 !important;
}
/* main area metric */
.main [data-testid="stMetric"] {
    background: linear-gradient(135deg, #FFFEF5, #F5EFB8) !important;
    border: 1px solid rgba(212,175,55,0.4) !important;
    border-radius: 10px !important; padding: 12px 14px !important;
    box-shadow: 0 3px 10px rgba(180,140,20,0.12), 0 1px 0 rgba(255,255,255,0.9) inset !important;
    margin-bottom: 8px !important;
}
[data-testid="stMetricLabel"] {
    font-size: 11px !important; letter-spacing: 1.5px !important; color: #BDB76B !important;
}
[data-testid="stMetricValue"] {
    font-family: 'Orbitron', sans-serif !important;
    font-size: 18px !important; color: #7A6020 !important;
}
/* sidebar button — red */
[data-testid="stSidebar"] .stButton button {
    background: linear-gradient(135deg, #CE3A1A, #E04A25) !important;
    border: none !important; color: #FFFEF5 !important;
    font-family: 'Rajdhani', sans-serif !important; font-weight: 700 !important;
    letter-spacing: 1.5px !important; border-radius: 8px !important;
    width: 100% !important; box-shadow: 0 4px 14px rgba(206,58,26,0.4) !important;
}
[data-testid="stSidebar"] .stButton button:hover {
    background: linear-gradient(135deg, #E04A25, #CE3A1A) !important;
    box-shadow: 0 6px 20px rgba(206,58,26,0.55) !important;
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

/* ── STYLED HTML TABLES (replaces dark AG Grid) ── */
.analytics-table { width: 100%; border-collapse: collapse; font-family: 'Rajdhani', sans-serif; }
.analytics-table thead tr {
    background: linear-gradient(135deg, #EDE4A0, #E0D880);
}
.analytics-table thead th {
    padding: 10px 14px; text-align: left;
    font-size: 10px; font-weight: 700; letter-spacing: 2px;
    text-transform: uppercase; color: #4A3800;
    border-bottom: 2px solid rgba(212,175,55,0.6);
}
.analytics-table tbody tr {
    background: #FFFEF5;
    border-bottom: 1px solid rgba(212,175,55,0.2);
    transition: background 0.15s;
}
.analytics-table tbody tr:nth-child(even) { background: #FBF5D8; }
.analytics-table tbody tr:hover { background: #F5EFB8; }
.analytics-table tbody td {
    padding: 9px 14px; font-size: 13px; color: #4A3800;
}
.analytics-table tbody td.num {
    font-family: 'Share Tech Mono', monospace;
    font-size: 12px; color: #7A6020;
}
.analytics-table tbody td.pos { color: #8B6914; font-weight: 700; }
.analytics-table tbody td.neg { color: #8B3A0F; font-weight: 700; }
.table-wrap {
    background: linear-gradient(160deg, #FFFEF5, #F5EFB8);
    border: 1px solid rgba(212,175,55,0.45);
    border-radius: 12px; overflow: hidden;
    box-shadow: 0 4px 16px rgba(180,140,20,0.10), 0 1px 0 rgba(255,255,255,0.9) inset;
    margin-bottom: 4px;
}

/* ── SELECTBOX ── */
[data-testid="stSelectbox"] > div > div {
    background: linear-gradient(135deg, #FFFEF5, #F5EFB8) !important;
    border: 1.5px solid rgba(212,175,55,0.65) !important;
    border-radius: 10px !important;
    color: #4A3800 !important;
    font-family: 'Rajdhani', sans-serif !important;
    font-weight: 600 !important;
}
[data-testid="stSelectbox"] svg { fill: #7A6020 !important; }

/* ── SQL ANALYTICS CARDS ── */
.sql-card {
    background: linear-gradient(160deg, #FFFEF5, #FBF5D8, #F5EFB8);
    border: 1px solid rgba(212,175,55,0.45); border-radius: 12px;
    padding: 16px 18px; text-align: center;
    box-shadow: 0 4px 16px rgba(180,140,20,0.12), 0 1px 0 rgba(255,255,255,0.95) inset;
}
.sql-card .sql-label {
    font-size: 9px; font-weight: 700; letter-spacing: 2px;
    text-transform: uppercase; color: #BDB76B; margin-bottom: 6px;
}
.sql-card .sql-val {
    font-family: 'Orbitron', sans-serif; font-size: 18px;
    font-weight: 700; color: #4A3800;
}
.sql-card .sql-sub {
    font-family: 'Share Tech Mono', monospace;
    font-size: 10px; color: #7A6020; margin-top: 4px;
}
.sql-tag {
    display: inline-block;
    background: rgba(212,175,55,0.18); border: 1px solid rgba(212,175,55,0.45);
    border-radius: 4px; padding: 2px 7px;
    font-family: 'Share Tech Mono', monospace;
    font-size: 9px; color: #7A6020; letter-spacing: 0.5px;
    margin: 2px 2px 0 0;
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
#MainMenu                      { display: none !important; }
footer                         { display: none !important; }
[data-testid="stDecoration"]   { display: none !important; }
[data-testid="stStatusWidget"] { visibility: hidden !important; }
[data-testid="stToolbar"]      { visibility: hidden !important; }

/*
  stHeader: blend into cream bg — NEVER use display:none or height:0.
  The sidebar collapse/expand toggle is a child of this element;
  destroying the element destroys the toggle permanently.
*/
[data-testid="stHeader"] {
    background-color: #FDFBD4 !important;
    border-bottom: none !important;
    box-shadow: none !important;
}

/* Sidebar collapse arrow — always visible, dark-gold styled */
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    background: linear-gradient(135deg, #2A1500, #3D2000) !important;
    border: 1px solid rgba(212,175,55,0.6) !important;
    border-left: none !important;
    border-radius: 0 8px 8px 0 !important;
    box-shadow: 3px 3px 12px rgba(0,0,0,0.4) !important;
    z-index: 99999 !important;
    padding: 8px 5px !important;
}
[data-testid="collapsedControl"] svg,
[data-testid="stSidebarCollapsedControl"] svg { fill: #D4AF37 !important; }

/* coin search input in main area */
.coin-search-box {
    background: linear-gradient(135deg, #FFFEF5, #F5EFB8) !important;
    border: 1.5px solid rgba(212,175,55,0.7) !important;
    border-radius: 10px !important; color: #4A3800 !important;
}

.main .block-container { padding-top: 0.5rem !important; }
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
# Table renderer — themed HTML table (bypasses Streamlit's dark AG Grid)
# ---------------------------------------------------------------------------
def render_table(df: pd.DataFrame, pct_cols: list = None, num_cols: list = None) -> str:
    """
    Render a DataFrame as a styled golden-taupe HTML table.
    pct_cols: column names whose values get green/red class based on +/-
    num_cols: column names styled in monospace
    """
    pct_cols = pct_cols or []
    num_cols = num_cols or []
    header = "".join(f"<th>{c}</th>" for c in df.columns)
    rows = []
    for _, row in df.iterrows():
        cells = []
        for col, val in zip(df.columns, row):
            if col in pct_cols:
                try:
                    sign = float(str(val).replace("%","").replace("▲","").replace("▼","").strip())
                    css = "pos" if sign >= 0 else "neg"
                except Exception:
                    css = "num"
                cells.append(f'<td class="{css}">{val}</td>')
            elif col in num_cols:
                cells.append(f'<td class="num">{val}</td>')
            else:
                cells.append(f"<td>{val}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    tbody = "".join(rows)
    return f"<div class='table-wrap'><table class='analytics-table'><thead><tr>{header}</tr></thead><tbody>{tbody}</tbody></table></div>"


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
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style='text-align:center; padding:8px 0 4px 0;'>
        <div style='font-family:Orbitron,sans-serif; font-size:18px; font-weight:900;
                    letter-spacing:2px; color:#D4AF37;'>🪙 Crypto Analytics</div>
        <div style='font-size:9px; font-weight:700; letter-spacing:2.5px;
                    text-transform:uppercase; color:#BDB76B; margin-top:4px;
        '>REAL-TIME MARKET INTELLIGENCE</div>
    </div>
    <div style='height:1px; background:linear-gradient(90deg,transparent,rgba(212,175,55,0.6),transparent); margin:14px 0;'></div>
    <div style='font-size:13px; font-weight:700; letter-spacing:1px; color:#F5EFB8; margin-bottom:10px;'>Dashboard Controls</div>
    """, unsafe_allow_html=True)

    auto_refresh     = st.toggle("Auto-Refresh (60s)", value=True)
    refresh_interval = st.slider("Interval (seconds)", 30, 300, 60, step=10)
    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    if st.button("Refresh Now"):
        st.cache_data.clear()
        st.rerun()

    st.markdown("""
    <div style='height:1px; background:linear-gradient(90deg,transparent,rgba(212,175,55,0.4),transparent); margin:16px 0;'></div>
    <div style='font-size:10px; font-weight:700; letter-spacing:2.5px;
                text-transform:uppercase; color:#BDB76B; margin-bottom:10px;'>PIPELINE STATS</div>
    """, unsafe_allow_html=True)

    snapshot_count = get_snapshot_count()
    st.metric("DB Snapshots", f"{snapshot_count:,}")
    st.metric("Coins Tracked", "20")
    st.metric("ETL Cadence", "5 min")

    st.markdown("""
    <div style='height:1px; background:linear-gradient(90deg,transparent,rgba(212,175,55,0.4),transparent); margin:16px 0 12px 0;'></div>
    <div style='font-size:13px; font-weight:700; letter-spacing:1px; color:#F5EFB8; margin-bottom:10px;'>Market Sentiment</div>
    """, unsafe_allow_html=True)
    _sentiment_placeholder = st.empty()   # filled after data loads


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

# Fill sidebar sentiment now that df is loaded
_avg_chg = df["price_change_24h"].mean()
_gainers = int((df["price_change_24h"] > 0).sum())
_losers  = int((df["price_change_24h"] <= 0).sum())
_lbl = "BULLISH 🟢" if _avg_chg > 1 else ("BEARISH 🔴" if _avg_chg < -1 else "NEUTRAL 🟡")
_clr = "#4CAF50"  if _avg_chg > 1 else ("#E05A35"  if _avg_chg < -1 else "#D4AF37")
_sentiment_placeholder.markdown(f"""
<div style='background:rgba(212,175,55,0.10); border:1px solid rgba(212,175,55,0.3);
            border-radius:10px; padding:12px; margin-bottom:10px;'>
    <div style='font-size:9px; letter-spacing:2px; color:#BDB76B;
                text-transform:uppercase; margin-bottom:5px;'>OVERALL SENTIMENT</div>
    <div style='font-size:17px; font-weight:900; font-family:Orbitron,sans-serif; color:{_clr};'>{_lbl}</div>
    <div style='font-size:11px; color:#F5EFB8; margin-top:5px;'>Avg 24h: <b style='color:{_clr}'>{_avg_chg:+.2f}%</b></div>
</div>
<div style='display:flex; gap:8px; margin-bottom:14px;'>
    <div style='flex:1; background:rgba(76,175,80,0.12); border:1px solid rgba(76,175,80,0.35);
                border-radius:8px; padding:8px; text-align:center;'>
        <div style='font-size:22px; font-weight:900; font-family:Orbitron,sans-serif; color:#4CAF50;'>{_gainers}</div>
        <div style='font-size:9px; letter-spacing:1.5px; color:#BDB76B; text-transform:uppercase;'>Gainers</div>
    </div>
    <div style='flex:1; background:rgba(224,90,53,0.12); border:1px solid rgba(224,90,53,0.35);
                border-radius:8px; padding:8px; text-align:center;'>
        <div style='font-size:22px; font-weight:900; font-family:Orbitron,sans-serif; color:#E05A35;'>{_losers}</div>
        <div style='font-size:9px; letter-spacing:1.5px; color:#BDB76B; text-transform:uppercase;'>Losers</div>
    </div>
</div>
<div style='height:1px; background:linear-gradient(90deg,transparent,rgba(212,175,55,0.4),transparent); margin-bottom:10px;'></div>
<div class='live-badge'><span class='pulse-dot'></span>LIVE</div>
<div style='font-size:10px; color:#BDB76B; margin-top:6px; font-family:Share Tech Mono,monospace;'>Supabase PostgreSQL 17.6</div>
""", unsafe_allow_html=True)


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
    st.plotly_chart(fig1, key="chart_mcap")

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
    st.plotly_chart(fig2, key="chart_price_change")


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
    st.plotly_chart(fig3, key="chart_volume")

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
    st.plotly_chart(fig4, key="chart_volatility")


# ===========================================================================
# CHART ROW 3 — Liquidity Ranking + Volume Distribution
# ===========================================================================
st.markdown("<div class='section-label'>💧 LIQUIDITY  &amp;  VOLUME DISTRIBUTION</div>", unsafe_allow_html=True)
c5, c6 = st.columns(2)

with c5:
    liq = df[df["market_cap"] > 0].copy()
    liq["liq_ratio"] = (liq["total_volume"] / liq["market_cap"]) * 100
    liq = liq.nlargest(10, "liq_ratio").sort_values("liq_ratio").reset_index(drop=True)
    nl = len(liq)
    liq_colors = [
        f"rgba({int(189+(212-189)*i/max(nl-1,1))},{int(183+(175-183)*i/max(nl-1,1))},{int(107+(55-107)*i/max(nl-1,1))},0.88)"
        for i in range(nl)
    ]
    fig5 = go.Figure(go.Bar(
        y=liq["symbol"].str.upper(), x=liq["liq_ratio"], orientation="h",
        marker=dict(color=liq_colors, line=dict(width=0), opacity=0.9),
        text=[f"{v:.1f}%" for v in liq["liq_ratio"]],
        textposition="outside", textfont=dict(size=10, color=FONT_CLR),
    ))
    apply_chart_theme(fig5, "Liquidity Ranking  (Volume / Market Cap %)", height=420)
    fig5.update_xaxes(showgrid=True, gridcolor=GRID_CLR, title_text="Volume/MCap Ratio (%)")
    fig5.update_yaxes(showgrid=False)
    st.plotly_chart(fig5, key="chart_liquidity")

with c6:
    vol_top = df.nlargest(10, "total_volume").copy()
    others_vol = df["total_volume"].sum() - vol_top["total_volume"].sum()
    if others_vol > 0:
        vol_top = pd.concat(
            [vol_top[["name","total_volume"]],
             pd.DataFrame([{"name":"Others","total_volume":others_vol}])],
            ignore_index=True,
        )
    donut_colors = [GOLD,CYAN,GREEN,RED,INDIGO,"#A0855A","#C8A040","#8B7D50","#D4B870","#7A5C30","#BDB076"]
    fig6 = go.Figure(go.Pie(
        labels=vol_top["name"], values=vol_top["total_volume"], hole=0.45,
        marker=dict(colors=donut_colors[:len(vol_top)], line=dict(color=BG_DEEP, width=2)),
        textinfo="percent", textfont=dict(size=10, color=FONT_CLR),
        hovertemplate="<b>%{label}</b><br>Volume: $%{value:,.0f}<br>Share: %{percent}<extra></extra>",
    ))
    fig6.update_layout(
        annotations=[dict(text="Volume<br>Share", x=0.5, y=0.5,
                          font_size=12, font_color=INDIGO, showarrow=False,
                          font_family="Rajdhani, sans-serif")],
        legend=dict(bgcolor="rgba(245,239,184,0.9)", bordercolor=GOLD,
                    borderwidth=1, font=dict(color=FONT_CLR, size=10)),
    )
    apply_chart_theme(fig6, "Volume Distribution — Top 10 Coins", height=420)
    st.plotly_chart(fig6, key="chart_vol_dist")


# ===========================================================================
# COIN SEARCH
# ===========================================================================
st.markdown("<div class='section-label'>🔍 COIN LOOKUP</div>", unsafe_allow_html=True)

coin_names   = sorted(df["name"].tolist())
coin_symbols = sorted(df["symbol"].str.upper().tolist())
all_coins    = sorted(set(coin_names + coin_symbols))

search_col, _ = st.columns([2, 3])
with search_col:
    query = st.selectbox(
        "Search for a coin",
        options=[""] + all_coins,
        format_func=lambda x: "🔍 Type or select a coin…" if x == "" else x,
        key="coin_search",
    )

if query:
    result = df[
        (df["name"].str.lower() == query.lower()) |
        (df["symbol"].str.lower() == query.lower())
    ]
    if result.empty:
        st.warning(f"No coin found matching '{query}'.")
    else:
        row = result.iloc[0]
        chg   = row["price_change_24h"]
        chg_c = "#CE8946" if chg >= 0 else "#8B3A0F"
        chg_arrow = "▲" if chg >= 0 else "▼"
        st.markdown(f"""
        <div style='
            background: linear-gradient(160deg, #FFFEF5, #FBF5D8, #F5EFB8);
            border: 1.5px solid rgba(212,175,55,0.55); border-radius: 16px;
            padding: 24px 28px; margin: 8px 0 20px 0;
            box-shadow: 0 8px 28px rgba(180,140,20,0.14), 0 1px 0 rgba(255,255,255,0.95) inset;
        '>
            <div style='display:flex; align-items:center; gap:14px; margin-bottom:18px;'>
                <div style='font-family:Orbitron,sans-serif; font-size:26px; font-weight:900; color:#4A3800;'>{row["name"]}</div>
                <div style='
                    background:rgba(212,175,55,0.2); border:1px solid rgba(212,175,55,0.5);
                    border-radius:6px; padding:3px 10px;
                    font-family:Share Tech Mono,monospace; font-size:13px; color:#7A6020; font-weight:700;
                '>{row["symbol"].upper()}</div>
                <div style='
                    margin-left:auto; font-size:20px; font-weight:700;
                    font-family:Share Tech Mono,monospace; color:{chg_c};
                '>{chg_arrow} {abs(chg):.2f}%</div>
            </div>
            <div style='display:grid; grid-template-columns:repeat(4,1fr); gap:14px;'>
                <div style='background:rgba(212,175,55,0.1); border:1px solid rgba(212,175,55,0.3);
                            border-radius:10px; padding:14px; text-align:center;'>
                    <div style='font-size:9px; letter-spacing:2px; color:#BDB76B;
                                text-transform:uppercase; margin-bottom:4px;'>Price</div>
                    <div style='font-family:Orbitron,sans-serif; font-size:16px;
                                font-weight:700; color:#4A3800;'>{fmt_currency(row["current_price"])}</div>
                </div>
                <div style='background:rgba(212,175,55,0.1); border:1px solid rgba(212,175,55,0.3);
                            border-radius:10px; padding:14px; text-align:center;'>
                    <div style='font-size:9px; letter-spacing:2px; color:#BDB76B;
                                text-transform:uppercase; margin-bottom:4px;'>Market Cap</div>
                    <div style='font-family:Orbitron,sans-serif; font-size:16px;
                                font-weight:700; color:#4A3800;'>{fmt_currency(row["market_cap"])}</div>
                </div>
                <div style='background:rgba(212,175,55,0.1); border:1px solid rgba(212,175,55,0.3);
                            border-radius:10px; padding:14px; text-align:center;'>
                    <div style='font-size:9px; letter-spacing:2px; color:#BDB76B;
                                text-transform:uppercase; margin-bottom:4px;'>24h Volume</div>
                    <div style='font-family:Orbitron,sans-serif; font-size:16px;
                                font-weight:700; color:#4A3800;'>{fmt_currency(row["total_volume"])}</div>
                </div>
                <div style='background:rgba(212,175,55,0.1); border:1px solid rgba(212,175,55,0.3);
                            border-radius:10px; padding:14px; text-align:center;'>
                    <div style='font-size:9px; letter-spacing:2px; color:#BDB76B;
                                text-transform:uppercase; margin-bottom:4px;'>Volatility</div>
                    <div style='font-family:Orbitron,sans-serif; font-size:16px;
                                font-weight:700; color:#4A3800;'>{row["volatility_score"]/1_000_000_000:.2f}B</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # mini sparkline — compare this coin to avg across all metrics
        compare_cols = ["current_price", "market_cap", "total_volume", "price_change_24h"]
        compare_labels = ["Price", "Mkt Cap", "Volume", "24h %"]
        # normalise each column 0–1 across all coins
        norms = []
        for col in compare_cols:
            col_min, col_max = df[col].min(), df[col].max()
            rng = col_max - col_min if col_max != col_min else 1
            norms.append((row[col] - col_min) / rng)
        avg_norms = [
            (df[col].mean() - df[col].min()) / (max(df[col].max() - df[col].min(), 1))
            for col in compare_cols
        ]
        fig_cmp = go.Figure()
        fig_cmp.add_trace(go.Bar(
            x=compare_labels, y=norms, name=row["symbol"].upper(),
            marker_color=[GOLD]*4, opacity=0.9,
        ))
        fig_cmp.add_trace(go.Scatter(
            x=compare_labels, y=avg_norms, name="Market Avg",
            mode="lines+markers",
            line=dict(color=RED, width=2, dash="dot"),
            marker=dict(size=7, color=RED),
        ))
        apply_chart_theme(fig_cmp, f"{row['name']} vs Market Average (normalised 0–1)", height=280)
        fig_cmp.update_layout(
            legend=dict(orientation="h", y=1.12, x=0),
            barmode="overlay",
        )
        st.plotly_chart(fig_cmp, key="chart_coin_compare")


# ===========================================================================
# SQL ANALYTICS SUMMARY — all 5 required queries highlighted
# ===========================================================================
st.markdown("<div class='section-label'>🧮 SQL ANALYTICS RESULTS</div>", unsafe_allow_html=True)

# Row of scalar KPI cards (queries 3 & 4)
avg_mcap_val  = data["avg_market_cap"]
total_mcap_val = data["total_market_value"]

sa1, sa2, sa3, sa4, sa5 = st.columns(5)
with sa1:
    st.markdown(f"""
    <div class='sql-card'>
        <div class='sql-label'>Query 1 • Top Gainer 24h</div>
        <div class='sql-val' style='font-size:15px'>{data['top_gainers'].iloc[0]['name'] if not data['top_gainers'].empty else 'N/A'}</div>
        <div class='sql-sub'>{data['top_gainers'].iloc[0]['price_change_24h']:+.2f}% &nbsp; {fmt_currency(data['top_gainers'].iloc[0]['current_price']) if not data['top_gainers'].empty else ''}</div>
        <div style='margin-top:8px'>
            <span class='sql-tag'>ORDER BY</span><span class='sql-tag'>ROW_NUMBER()</span>
        </div>
    </div>""", unsafe_allow_html=True)
with sa2:
    top_mc = data['top_market_cap'].iloc[0] if not data['top_market_cap'].empty else {}
    st.markdown(f"""
    <div class='sql-card'>
        <div class='sql-label'>Query 2 • Top Market Cap</div>
        <div class='sql-val' style='font-size:15px'>{top_mc.get('name','N/A')}</div>
        <div class='sql-sub'>{fmt_currency(top_mc.get('market_cap',0))}</div>
        <div style='margin-top:8px'>
            <span class='sql-tag'>ORDER BY</span><span class='sql-tag'>JOIN</span>
        </div>
    </div>""", unsafe_allow_html=True)
with sa3:
    st.markdown(f"""
    <div class='sql-card'>
        <div class='sql-label'>Query 3 • Avg Market Cap</div>
        <div class='sql-val'>{fmt_currency(avg_mcap_val)}</div>
        <div class='sql-sub'>Across 20 coins</div>
        <div style='margin-top:8px'>
            <span class='sql-tag'>AVG()</span><span class='sql-tag'>GROUP BY</span>
        </div>
    </div>""", unsafe_allow_html=True)
with sa4:
    st.markdown(f"""
    <div class='sql-card'>
        <div class='sql-label'>Query 4 • Total Market Value</div>
        <div class='sql-val'>{fmt_currency(total_mcap_val)}</div>
        <div class='sql-sub'>Top 20 Combined</div>
        <div style='margin-top:8px'>
            <span class='sql-tag'>SUM()</span><span class='sql-tag'>CTE</span>
        </div>
    </div>""", unsafe_allow_html=True)
with sa5:
    top_vol = data['volatility_ranking'].iloc[0] if not data['volatility_ranking'].empty else {}
    st.markdown(f"""
    <div class='sql-card'>
        <div class='sql-label'>Query 5 • Most Volatile</div>
        <div class='sql-val' style='font-size:15px'>{top_vol.get('name','N/A')}</div>
        <div class='sql-sub'>Score {top_vol.get('volatility_score',0)/1e9:.2f}B</div>
        <div style='margin-top:8px'>
            <span class='sql-tag'>DENSE_RANK()</span><span class='sql-tag'>WINDOW</span>
        </div>
    </div>""", unsafe_allow_html=True)

st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)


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
    st.markdown(render_table(g, pct_cols=["24h Change"], num_cols=["Price","Market Cap"]), unsafe_allow_html=True)

with tab2:
    m = data["top_market_cap"].copy()
    m["current_price"] = m["current_price"].apply(fmt_currency)
    m["market_cap"]    = m["market_cap"].apply(fmt_currency)
    m["total_volume"]  = m["total_volume"].apply(fmt_currency)
    m = m.drop(columns=["extracted_at"], errors="ignore")
    m.columns = ["Name", "Symbol", "Rank", "Price", "Market Cap", "Volume"]
    st.markdown(render_table(m, num_cols=["Price","Market Cap","Volume","Rank"]), unsafe_allow_html=True)

with tab3:
    v = data["volatility_ranking"].copy()
    v["current_price"]    = v["current_price"].apply(fmt_currency)
    v["price_change_24h"] = v["price_change_24h"].apply(lambda v: f"{v:+.2f}%")
    v["total_volume"]     = v["total_volume"].apply(fmt_currency)
    v["volatility_score"] = v["volatility_score"].apply(lambda x: f"{x/1_000_000_000:.3f}B")
    v.columns = ["Rank", "Name", "Symbol", "24h Change", "Volume", "Volatility Score", "Price"]
    st.markdown(render_table(v, pct_cols=["24h Change"], num_cols=["Price","Volume","Volatility Score","Rank"]), unsafe_allow_html=True)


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
