"""
Drilling & Production Dashboard — Single Screen
================================================
Run:  streamlit run app.py
"""

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import base64
import time
import json
from pathlib import Path
from datetime import datetime
from auth import check_password, is_admin, logout, get_role
from data_manager import load_data, save_data, parse_excel, DATA_FILE

# ─── Folder setup ─────────────────────────────────────────────────────────────
ASSETS = Path("assets")
ASSETS.mkdir(exist_ok=True)

MAP_IMG = ASSETS / "map.png"
CORR_IMG = ASSETS / "corr.png"
RIG_IMG = ASSETS / "rig.png"


def img_b64(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    data = base64.b64encode(path.read_bytes()).decode()
    return f"data:{mime};base64,{data}"


def build_fuel_chart_html(fuel: list) -> str:
    """
    Returns a self-contained HTML snippet with an inline Plotly Combo chart.
    """
    if not fuel:
        return (
            '<div style="display:flex;flex-direction:column;align-items:center;'
            'justify-content:center;height:190px;color:#1a3a5a;font-size:11px;'
            'font-family:Share Tech Mono,monospace;gap:6px">'
            '<span style="font-size:28px">⛽</span>'
            '<span>No fuel data — add via Admin sidebar</span>'
            '<span style="font-size:9px;color:#0d2040">or upload an Excel file</span>'
            '</div>'
        )

    df_f = pd.DataFrame(fuel)

    # التأكد من وجود البيانات وتنسيقها
    for col in ["received", "used", "remaining"]:
        if col not in df_f.columns:
            df_f[col] = 0
        df_f[col] = pd.to_numeric(df_f[col], errors="coerce").fillna(0)

    dates = list(df_f["date"].astype(str))
    received = list(df_f["received"])
    used = list(df_f["used"])
    remaining = list(df_f["remaining"])

    # تعريف المخططات الثلاثة
    traces = [
        {
            "type": "bar", "x": dates, "y": used,
            "name": "Used",
            "marker": {"color": "#ff6040"},
            "hovertemplate": "<b>%{x}</b><br>Used: %{y:,} L<extra></extra>"
        },
        {
            "type": "bar", "x": dates, "y": remaining,
            "name": "Remaining",
            "marker": {"color": "#3aafff"},
            "hovertemplate": "<b>%{x}</b><br>Remaining: %{y:,} L<extra></extra>"
        },
        {
            "type": "scatter", "x": dates, "y": received,
            "mode": "lines+markers",
            "name": "Received",
            "line": {"color": "#2ecc71", "width": 2.5},
            "marker": {"size": 6, "color": "#2ecc71", "line": {"color": "#071526", "width": 1.5}},
            "hovertemplate": "<b>%{x}</b><br>Received: %{y:,} L<extra></extra>"
        }
    ]

    layout = {
        "barmode": "group",
        "paper_bgcolor": "#071526", "plot_bgcolor": "#071526",
        "margin": {"l": 36, "r": 10, "t": 25, "b": 40},
        "height": 190, "showlegend": True,
        "legend": {
            "orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1,
            "font": {"color": "#8ab8d8", "size": 9}
        },
        "xaxis": {
            "tickfont": {"color": "#3a6a8a", "size": 8},
            "gridcolor": "#0a1d35", "gridwidth": 0.5, "tickangle": -35,
            "linecolor": "#0d2540", "tickcolor": "#0d2540", "zeroline": False,
        },
        "yaxis": {
            "tickfont": {"color": "#3a6a8a", "size": 8},
            "gridcolor": "#0a1d35", "gridwidth": 0.5, "tickformat": ",",
            "linecolor": "#0d2540", "tickcolor": "#0d2540", "zeroline": False,
        },
    }

    config = {"displayModeBar": False, "responsive": True}
    div_id = "fuel_chart_div"

    return f"""
<div id="{div_id}" style="width:100%;height:190px;"></div>
<script>
(function render(){{
  if(typeof Plotly!=='undefined'){{
    Plotly.newPlot('{div_id}',{json.dumps(traces)},{json.dumps(layout)},{json.dumps(config)});
  }} else {{ setTimeout(render, 100); }}
}})();
</script>"""


# ════════════════════════════════════════════════════════════════════════════
#  PAGE CONFIG
# ════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Al-Qurnayn Field",
    page_icon="🛢️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ════════════════════════════════════════════════════════════════════════════
#  CSS
# ════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@400;600;700&family=Share+Tech+Mono&display=swap');

/* ── Base ── */
html, body {
    overflow: hidden !important; height: 100vh !important;
    background: #050e1c !important;
}
[data-testid="stAppViewContainer"] {
    background: #050e1c !important; overflow: hidden !important; height: 100vh !important;
}
[data-testid="stHeader"]  { display: none !important; }
[data-testid="stMainBlockContainer"],
[data-testid="stMain"]    { overflow: hidden !important; height: 100vh !important; }
.block-container {
    padding: 0.3rem 0.7rem 0 0.7rem !important;
    max-height: 100vh !important; overflow: hidden !important;
}

/* ════ SIDEBAR — ALWAYS VISIBLE ════ */
[data-testid="stSidebar"] {
    background: #070f1e !important;
    border-right: 1px solid #0d2540 !important;
    min-width: 268px !important;
    max-width: 268px !important;
    transform: none !important;
    transition: none !important;
    visibility: visible !important;
    display: flex !important;
}
[data-testid="stSidebar"] > div:first-child {
    min-width: 268px !important; max-width: 268px !important;
}
/* Kill the collapse/expand arrow button */
[data-testid="stSidebarCollapseButton"] { display: none !important; }
[data-testid="collapsedControl"]        { display: none !important; }

[data-testid="stSidebar"] * { color: #c0d8f0 !important; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { color: #3aafff !important; }

/* ── Panel ── */
.panel {
    background: #071526; border: 1px solid #0d2540;
    border-radius: 8px; padding: 4px 7px 4px 7px;
    height: 284px; overflow: hidden; box-sizing: border-box;
    position: relative; display: flex; flex-direction: column;
}
.panel::before {
    content:""; position:absolute; top:0; left:0; right:0; height:2px;
    background:linear-gradient(90deg,transparent,#1a5a9a,transparent);
}
/* Compact title — never taller than one line */
.panel-title {
    font-family:'Rajdhani',sans-serif; font-size:9px; font-weight:700;
    color:#3a8abf; text-transform:uppercase; letter-spacing:1.2px;
    border-bottom:1px solid #0d2540; padding-bottom:2px; margin-bottom:3px;
    text-align:center; line-height:1; flex-shrink:0;
}
/* Image containers */
.img-frame {
    flex:1; border-radius:4px; overflow:hidden; background:#040d1a;
    display:flex; align-items:center; justify-content:center; min-height:0;
}
.img-frame img { width:100%; height:100%; object-fit:contain; }
.img-placeholder {
    flex:1; display:flex; flex-direction:column;
    align-items:center; justify-content:center;
    border:2px dashed #0d2540; border-radius:4px;
    color:#1a3a5a; font-size:10px; gap:4px;
    font-family:'Share Tech Mono',monospace; min-height:0;
}
.rig-frame {
    width:100%; height:168px; flex-shrink:0;
    display:flex; align-items:center; justify-content:center;
    overflow:hidden; border-radius:4px; background:#040d1a;
}
.rig-frame img { width:100%; height:100%; object-fit:contain; }

/* Mini table for rig status and production */
.mini-table     { width:100%; border-collapse:collapse; font-size:9px; margin-top:1px; }
.mini-table td  { padding:2.5px 3px; border-bottom:1px solid #081830; }
.mini-table .lbl{ color:#2a5a7a; font-family:'Share Tech Mono',monospace; font-size:8px; }
.mini-table .val{ text-align:right; font-weight:700; color:#3aafff;
                  font-family:'Rajdhani',sans-serif; font-size:10.5px; }
.mini-table .warn { color:#ff6040 !important; }
.mini-table .grn  { color:#2ecc71 !important; }

/* Custom Production Table Styles */
.prod-table-container {
    overflow-y:auto; overflow-x:auto; flex:1; margin-top:2px;
}
.prod-table {
    width:100%; text-align:center; font-family:'Rajdhani',sans-serif; white-space:nowrap;
    border-collapse: collapse;
}
.prod-table th {
    color:#3a8abf; font-size:9px; padding:5px; border-bottom:1px solid #1a5a9a;
    position: sticky; top: 0; background: #071526; z-index: 1;
}
.prod-table td {
    color:#c0d8f0; font-size:10px; padding:4px 5px; border-bottom:1px solid #081830;
}
.prod-table tr:hover td { background-color: #0a1d35; }


/* Info rows */
.info-row   { display:flex; align-items:center; gap:6px; padding:2px 0; border-bottom:1px solid #081830; }
.info-label { font-size:8px; color:#2a5a7a; font-family:'Share Tech Mono',monospace; }
.info-val   { font-size:10.5px; font-weight:700; font-family:'Rajdhani',sans-serif; }

/* Depth bar */
.depth-bar-bg   { background:#0a1d35; border-radius:3px; height:5px;
                  overflow:hidden; margin:3px 0 1px 0; flex-shrink:0; }
.depth-bar-fill { height:100%; border-radius:3px; background:linear-gradient(90deg,#1a5a9a,#3aafff); }

/* Fuel stats strip */
.fuel-stat-row {
    display:flex; justify-content:space-around; align-items:center;
    padding:3px 0 0 0; flex-shrink:0;
    border-top:1px solid #0a1d35; margin-top:2px;
}
.fuel-stat-item { text-align:center; }
.fuel-stat-label {
    font-size:7.5px; color:#2a5a7a;
    font-family:'Share Tech Mono',monospace; margin-bottom:1px;
}
.fuel-stat-value {
    font-size:11px; font-weight:700; color:#3aafff;
    font-family:'Rajdhani',sans-serif;
}
.fuel-stat-sep { width:1px; height:26px; background:#0d2540; }

/* Live dot */
.live-dot { display:inline-block; width:6px; height:6px; border-radius:50%;
            background:#2ecc71; animation:pulse 2s infinite; margin-right:3px; }
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.2} }

/* Badges */
.badge-admin  { background:#051a35; border:1px solid #1a5aff; color:#5a9fff;
                padding:2px 10px; border-radius:20px; font-size:10px; font-weight:700; }
.badge-viewer { background:#051a10; border:1px solid #1aff5a; color:#2ecc71;
                padding:2px 10px; border-radius:20px; font-size:10px; font-weight:700; }

/* Buttons */
.stButton > button {
    background:#071526 !important; border:1px solid #0d2540 !important;
    color:#3aafff !important; font-size:11px !important;
    padding:3px 10px !important; border-radius:5px !important;
}
.stButton > button:hover { border-color:#3aafff !important; }

/* Hide Streamlit chrome */
#MainMenu, footer, [data-testid="stToolbar"],
[data-testid="stDecoration"] { visibility:hidden !important; }

/* Scrollbar */
::-webkit-scrollbar { width:4px; height:4px; }
::-webkit-scrollbar-track { background:#050e1c; }
::-webkit-scrollbar-thumb { background:#0d2540; border-radius:3px; }

/* Fix iframe for fuel panel */
iframe { border:none !important; background:transparent !important; }
</style>
""", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════
#  AUTH
# ════════════════════════════════════════════════════════════════════════════
if not check_password():
    st.stop()

admin = is_admin()

# ════════════════════════════════════════════════════════════════════════════
#  DATA
# ════════════════════════════════════════════════════════════════════════════
data = load_data()
info = data.get("info", {})
tasks = data.get("tasks", [])
fuel = data.get("fuel", [])
layers = data.get("layers", [])

active_layer = str(info.get("layer", "—"))
active_layer_obj = next((l for l in layers if str(l.get("layer", "")) == active_layer), None)
layer_color = active_layer_obj["color"] if active_layer_obj else "#3aafff"

# ════════════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown(
        "<div style='font-family:Rajdhani,sans-serif;font-size:14px;font-weight:700;"
        "color:#3aafff;padding:4px 0 2px 0'>🛢️ Dashboard Controls</div>",
        unsafe_allow_html=True)
    st.markdown(
        f"<div style='font-size:8px;color:#1a4a6a;font-family:Share Tech Mono,monospace;"
        f"margin-bottom:4px'>{'🔐 ADMIN MODE' if admin else '👁 VIEWER MODE'}</div>",
        unsafe_allow_html=True)
    st.markdown("---")

    if admin:
        # Excel Upload
        st.markdown(
            "<div style='font-size:10px;color:#3a6a8a;font-weight:700;"
            "margin-bottom:3px'>📊 Upload Excel Data</div>",
            unsafe_allow_html=True)
        xl_file = st.file_uploader(
            "xlsx", type=["xlsx", "xls"],
            label_visibility="collapsed", key="xl_up")
        if xl_file:
            with st.spinner("Parsing…"):
                nd = parse_excel(xl_file)
            if nd:
                save_data(nd)
                st.success(f"✅ Loaded {datetime.now().strftime('%H:%M:%S')}")
                st.rerun()
            else:
                st.error("❌ Parse failed — check sheet format")

        st.markdown("---")

        # Image Uploads
        st.markdown(
            "<div style='font-size:10px;color:#3a6a8a;font-weight:700;"
            "margin-bottom:3px'>🖼️ Asset Images</div>",
            unsafe_allow_html=True)

        st.caption("🗺️ Map  →  assets/map.png")
        mf = st.file_uploader("map", type=["png", "jpg", "jpeg"],
                              label_visibility="collapsed", key="map_up")
        if mf:
            MAP_IMG.write_bytes(mf.read());
            st.success("✅ Map saved");
            st.rerun()

        st.caption("📈 Correlation  →  assets/corr.png")
        cf = st.file_uploader("corr", type=["png", "jpg", "jpeg"],
                              label_visibility="collapsed", key="corr_up")
        if cf:
            CORR_IMG.write_bytes(cf.read());
            st.success("✅ Correlation saved");
            st.rerun()

        st.caption("🏗️ Rig  →  assets/rig.png")
        rf = st.file_uploader("rig", type=["png", "jpg", "jpeg"],
                              label_visibility="collapsed", key="rig_up")
        if rf:
            RIG_IMG.write_bytes(rf.read());
            st.success("✅ Rig image saved");
            st.rerun()

        st.markdown("---")

        # Quick Edit
        with st.expander("✏️ Edit Well Info", expanded=False):
            ni = dict(info)
            for field, label, ks in [
                ("date", "Date", "qe_date"),
                ("time", "Time", "qe_time"),
                ("well", "Well", "qe_well"),
                ("field", "Field / Location", "qe_field"),
                ("operation", "Operation", "qe_op"),
                ("rop", "ROP", "qe_rop"),
                ("targetFormation", "Target Formation", "qe_tf"),
                ("currentIssue", "Current Issue", "qe_issue"),
                ("org", "Organization", "qe_org"),
                ("division", "Division", "qe_div"),
                ("contract", "Contract", "qe_contract"),
                ("prepared", "Prepared By", "qe_prep"),
                ("supervised", "Supervised By", "qe_sup"),
                ("approved", "Approved By", "qe_app"),
                ("dashTitle", "Dashboard Title", "qe_title"),
            ]:
                ni[field] = st.text_input(label, info.get(field, ""), key=ks)

            ni["depth"] = st.number_input("Depth (m)", value=int(info.get("depth", 0)), step=10, key="qe_depth")
            ni["targetDepth"] = st.number_input("Target Depth (m)", value=int(info.get("targetDepth", 3200)), step=10,
                                                key="qe_tdepth")
            ni["layer"] = st.text_input("Current Layer", info.get("layer", ""), key="qe_layer")

            if st.button("💾 Save Info", use_container_width=True, key="qe_save"):
                data["info"] = ni;
                save_data(data);
                st.success("Saved!");
                st.rerun()

        # Task Manager
        with st.expander("📋 Add Task", expanded=False):
            t_name = st.text_input("Task Name", key="task_name")
            t_status = st.selectbox("Status", ["Done", "Planned"], key="task_status")
            if st.button("➕ Add Task", use_container_width=True, key="task_add"):
                data.setdefault("tasks", []).append({"task": t_name, "status": t_status})
                save_data(data);
                st.success("Task added!");
                st.rerun()

        # Layer Manager
        with st.expander("🪨 Geological Layer", expanded=False):
            l_num = st.text_input("Layer Number", key="layer_num")
            l_name = st.text_input("Layer Name", key="layer_name_inp")
            l_color = st.color_picker("Color", "#3aafff", key="layer_color_pick")
            if st.button("➕ Add Layer", use_container_width=True, key="layer_add"):
                data.setdefault("layers", []).append({"layer": l_num, "name": l_name, "color": l_color})
                save_data(data);
                st.success("Layer added!");
                st.rerun()

    else:
        st.markdown(
            "<div style='text-align:center;padding:20px 0;color:#2ecc71;"
            "font-family:Share Tech Mono,monospace;font-size:11px'>"
            "<span class='live-dot'></span>LIVE VIEW<br>"
            "<span style='font-size:9px;color:#1a4a2a'>Refreshes every 15 s</span>"
            "</div>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════
#  TOP BAR
# ════════════════════════════════════════════════════════════════════════════
c1, c2, c3, c4, c5 = st.columns([0.04, 0.36, 0.40, 0.12, 0.08])
with c1:
    st.markdown("<div style='font-size:20px;padding-top:3px'>🛢️</div>", unsafe_allow_html=True)
with c2:
    st.markdown(
        f"<div style='font-family:Rajdhani,sans-serif;font-size:15px;font-weight:700;"
        f"color:#c8e4ff;padding-top:4px'>"
        f"{info.get('dashTitle', 'Drilling & Production Dashboard')}</div>",
        unsafe_allow_html=True)
with c3:
    st.markdown(
        f"<div style='font-size:10px;color:#3a6a8a;padding-top:5px;"
        f"font-family:Share Tech Mono,monospace'>"
        f"📅 {info.get('date', '—')} &nbsp;|&nbsp; "
        f"🕐 {info.get('time', '—')} &nbsp;|&nbsp; "
        f"📍 {info.get('field', '—')}</div>", unsafe_allow_html=True)
with c4:
    badge = ("<span class='badge-admin'>🔐 ADMIN</span>" if admin
             else "<span class='badge-viewer'><span class='live-dot'></span>LIVE</span>")
    st.markdown(f"<div style='padding-top:4px'>{badge}</div>", unsafe_allow_html=True)
with c5:
    if st.button("🚪 Exit", use_container_width=True, key="btn_exit"):
        logout();
        st.rerun()

st.markdown("<hr style='border:none;border-top:1px solid #0d2540;margin:2px 0 4px 0'>",
            unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════
#  ROW 1
# ════════════════════════════════════════════════════════════════════════════
r1a, r1b, r1c = st.columns([1, 1.3, 1], gap="small")

# ── Panel 1 : Production / Test Data ──────────────────────────────────────
with r1a:
    production_data = data.get("production", [])

    table_rows = ""
    for row in production_data:
        table_rows += (
            f"<tr>"
            f"<td>{row.get('Formation / Interval', '—')}</td>"
            f"<td>{row.get('well', '—')}</td>"
            f"<td>{row.get('API Gravity', '—')}</td>"
            f"<td>{row.get('Total Fluid (bbl)', '—')}</td>"
            f"<td>{row.get('Oil (bbl)', '—')}</td>"
            f"<td>{row.get('Water (bbl)', '—')}</td>"
            f"<td>{row.get('Perforated Intervals (m)', '—')}</td>"
            f"<td>{row.get('Remarks', '—')}</td>"
            f"</tr>"
        )

    if not table_rows:
        table_rows = "<tr><td colspan='8' style='text-align:center; color:#1a3a5a; padding:20px;'>No production data available</td></tr>"

    st.markdown(
        f'<div class="panel">'
        f'<div class="panel-title">1 ── Well Test / Production Data</div>'
        f'<div class="prod-table-container">'
        f'<table class="prod-table">'
        f'<thead>'
        f'<tr>'
        f'<th>Formation / Interval</th>'
        f'<th>Well</th>'
        f'<th>API Gravity</th>'
        f'<th>Total Fluid (bbl)</th>'
        f'<th>Oil (bbl)</th>'
        f'<th>Water (bbl)</th>'
        f'<th>Perforated Intervals (m)</th>'
        f'<th>Remarks</th>'
        f'</tr>'
        f'</thead>'
        f'<tbody>'
        f'{table_rows}'
        f'</tbody>'
        f'</table>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True)

# ── Panel 2 : Field Structural Map ───────────────────────────────────────
with r1b:
    if MAP_IMG.exists():
        content = f'<div class="img-frame"><img src="{img_b64(MAP_IMG)}" alt="map"/></div>'
    else:
        hint = "Upload via Admin Sidebar" if admin else "Waiting for upload"
        content = (f'<div class="img-placeholder"><span style="font-size:28px">🗺️</span>'
                   f'<span>Field Structural Map</span>'
                   f'<span style="font-size:9px;color:#0d2540">{hint}</span>'
                   f'<span style="font-size:8px;color:#0d2040">→ assets/map.png</span></div>')
    st.markdown(
        f'<div class="panel"><div class="panel-title">2 ── Field Structural Map</div>'
        f'{content}</div>', unsafe_allow_html=True)

# ── Panel 3 : Well Correlation ───────────────────────────────────────────
with r1c:
    if CORR_IMG.exists():
        content = f'<div class="img-frame"><img src="{img_b64(CORR_IMG)}" alt="corr"/></div>'
    else:
        hint = "Upload via Admin Sidebar" if admin else "Waiting for upload"
        content = (f'<div class="img-placeholder"><span style="font-size:28px">📈</span>'
                   f'<span>Well Correlation</span>'
                   f'<span style="font-size:9px;color:#0d2540">{hint}</span>'
                   f'<span style="font-size:8px;color:#0d2040">→ assets/corr.png</span></div>')
    st.markdown(
        f'<div class="panel"><div class="panel-title">3 ── Well Correlation</div>'
        f'{content}</div>', unsafe_allow_html=True)

st.markdown("<div style='height:3px'></div>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════
#  ROW 2
# ════════════════════════════════════════════════════════════════════════════
r2a, r2b, r2c = st.columns([1, 1.3, 1], gap="small")

# ── Panel 4 : Rig Status ─────────────────────────────────────────────────
with r2a:
    depth = int(info.get("depth", 0))
    target_d = int(info.get("targetDepth", 3200))
    depth_pct = round(depth / target_d * 100, 1) if target_d else 0
    issue = str(info.get("currentIssue", "None"))
    issue_cls = "warn" if issue.lower() not in ("none", "—", "") else "grn"
    rig_html = (f'<div class="rig-frame"><img src="{img_b64(RIG_IMG)}" alt="rig"/></div>'
                if RIG_IMG.exists() else
                '<div style="font-size:40px;text-align:center;padding:6px 0;opacity:.35">🏗️</div>')
    st.markdown(
        f'<div class="panel">'
        f'<div class="panel-title">4 ── Rig Status & Parameters</div>'
        f'<div style="display:grid;grid-template-columns:36% 64%;gap:0 7px;flex:1;min-height:0">'
        f'<div style="display:flex;flex-direction:column">{rig_html}'
        f'<div style="font-size:7.5px;text-align:center;color:#2ecc71;'
        f'font-family:Share Tech Mono,monospace;margin-top:2px;flex-shrink:0">'
        f'<span class="live-dot"></span>LIVE</div></div>'
        f'<div style="overflow:hidden"><table class="mini-table">'
        f'<tr><td class="lbl">Well</td><td class="val grn">{info.get("well", "—")}</td></tr>'
        f'<tr><td class="lbl">Operation</td><td class="val">{info.get("operation", "—")}</td></tr>'
        f'<tr><td class="lbl">ROP</td><td class="val">{info.get("rop", "—")}</td></tr>'
        f'<tr><td class="lbl">Target Form.</td><td class="val">{info.get("targetFormation", "—")}</td></tr>'
        f'<tr><td class="lbl">Target Depth</td><td class="val">{target_d:,} m</td></tr>'
        f'<tr><td class="lbl">Curr. Layer</td>'
        f'<td class="val" style="color:{layer_color}">Layer {active_layer}</td></tr>'
        f'<tr><td class="lbl">Curr. Depth</td><td class="val">{depth:,} m</td></tr>'
        f'<tr><td class="lbl">Issue</td><td class="val {issue_cls}">{issue}</td></tr>'
        f'</table></div></div>'
        f'<div class="depth-bar-bg" style="flex-shrink:0">'
        f'<div class="depth-bar-fill" style="width:{depth_pct}%"></div></div>'
        f'<div style="font-size:7.5px;color:#2a5a7a;text-align:center;'
        f'font-family:Share Tech Mono,monospace;flex-shrink:0">'
        f'{depth_pct}% of {target_d:,} m</div></div>',
        unsafe_allow_html=True)

# ── Panel 5 : Fuel Consumption ──────────────────────────────────────────
with r2b:
    total_rec = int(sum(f.get("received", 0) for f in fuel)) if fuel else 0
    total_used = int(sum(f.get("used", 0) for f in fuel)) if fuel else 0
    last_rem = int(fuel[-1].get("remaining", 0)) if fuel else 0

    stats_html = (
        f'<div class="fuel-stat-row">'
        f'<div class="fuel-stat-item">'
        f'<div class="fuel-stat-label">TOTAL REC.</div>'
        f'<div class="fuel-stat-value" style="color:#2ecc71">{total_rec:,} L</div></div>'
        f'<div class="fuel-stat-sep"></div>'
        f'<div class="fuel-stat-item">'
        f'<div class="fuel-stat-label">TOTAL USED</div>'
        f'<div class="fuel-stat-value" style="color:#ff6040">{total_used:,} L</div></div>'
        f'<div class="fuel-stat-sep"></div>'
        f'<div class="fuel-stat-item">'
        f'<div class="fuel-stat-label">REMAINING</div>'
        f'<div class="fuel-stat-value">{last_rem:,} L</div></div>'
        f'</div>'
    ) if fuel else ""

    panel_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@400;600;700&family=Share+Tech+Mono&display=swap');
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%; height: 284px; overflow: hidden;
    background: #071526;
  }}
  .panel {{
    background: #071526; border: 1px solid #0d2540;
    border-radius: 8px; padding: 4px 7px 4px 7px;
    height: 284px; overflow: hidden;
    position: relative; display: flex; flex-direction: column;
  }}
  .panel::before {{
    content:""; position:absolute; top:0; left:0; right:0; height:2px;
    background:linear-gradient(90deg,transparent,#1a5a9a,transparent);
  }}
  .panel-title {{
    font-family:'Rajdhani',sans-serif; font-size:9px; font-weight:700;
    color:#3a8abf; text-transform:uppercase; letter-spacing:1.2px;
    border-bottom:1px solid #0d2540; padding-bottom:2px; margin-bottom:3px;
    text-align:center; line-height:1; flex-shrink:0;
  }}
  .fuel-stat-row {{
    display:flex; justify-content:space-around; align-items:center;
    padding:3px 0 0 0; flex-shrink:0;
    border-top:1px solid #0a1d35; margin-top:2px;
  }}
  .fuel-stat-item {{ text-align:center; }}
  .fuel-stat-label {{
    font-size:7.5px; color:#2a5a7a;
    font-family:'Share Tech Mono',monospace; margin-bottom:1px;
  }}
  .fuel-stat-value {{
    font-size:11px; font-weight:700; color:#3aafff;
    font-family:'Rajdhani',sans-serif;
  }}
  .fuel-stat-sep {{ width:1px; height:26px; background:#0d2540; }}
</style>
</head>
<body>
<div class="panel">
  <div class="panel-title">5 ── Fuel Consumption</div>
  {build_fuel_chart_html(fuel)}
  {stats_html}
</div>
</body>
</html>"""

    components.html(panel_html, height=284, scrolling=False)

# ── Panel 6 : Project Information ────────────────────────────────────────
with r2c:
    rows_html = "".join(
        f'<div class="info-row"><span style="font-size:11px">{icon}</span>'
        f'<div><div class="info-label">{lbl}</div>'
        f'<div class="info-val" style="color:{color}">{val}</div></div></div>'
        for icon, lbl, val, color in [
            ("🏢", "Organization", info.get("org", "—"), "#e07830"),
            ("👥", "Division", info.get("division", "—"), "#e07830"),
            ("📋", "Contract", info.get("contract", "—"), "#c0c040"),
            ("👤", "Prepared By", info.get("prepared", "—"), "#c0c040"),
            ("🔍", "Supervised", info.get("supervised", "—"), "#c0c040"),
            ("🛡️", "Approved", info.get("approved", "—"), "#c0c040"),
        ]
    )
    layers_html = ""
    if layers:
        layers_html = (
            "<div style='font-size:7.5px;color:#1a3a5a;margin:4px 0 2px 0;"
            "font-family:Share Tech Mono,monospace;flex-shrink:0'>GEOLOGICAL LAYERS</div>"
        )
        for layer in layers:
            is_active = str(layer.get("layer", "")) == active_layer
            layers_html += (
                f'<div style="display:flex;align-items:center;gap:5px;padding:1px 0">'
                f'<div style="width:8px;height:8px;border-radius:2px;'
                f'background:{layer["color"]};flex-shrink:0"></div>'
                f'<span style="font-size:8.5px;'
                f'color:{"#8ab8d8" if is_active else "#2a5a7a"};'
                f'font-weight:{"700" if is_active else "400"}">'
                f'L{layer["layer"]} — {layer.get("name", "")}'
                f'{"  ◀ ACTIVE" if is_active else ""}</span></div>'
            )
    st.markdown(
        f'<div class="panel"><div class="panel-title">6 ── Project Information</div>'
        f'{rows_html}{layers_html}</div>',
        unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════
#  AUTO-REFRESH  (viewer only)
# ════════════════════════════════════════════════════════════════════════════
if not admin:
    time.sleep(15)
    st.rerun()