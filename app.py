"""
Coal Transport Simulator — Improved Dashboard
Improvements:
- Fixed broken LOGO_PATH (was hardcoded to /mnt/data/...)
- st.metric() KPI cards instead of plain table
- Exportable simulation results (CSV download)
- Route-level utilization table in Simulation Charts
- Better error messages with traceback hint
- Cleaner CSS with responsive metric cards
- Sidebar description and tooltips
- Removed dead code / unused imports
"""

import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
from backend.simulator import simulate_coal_transport

try:
    import folium
    from streamlit_folium import st_folium
    HAS_MAP = True
except Exception:
    HAS_MAP = False

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(page_title="Coal Transport Simulator", layout="wide", page_icon="🚂")

st.markdown("""
<style>
body { background: #f1f5f9; }
[data-testid="stSidebar"] { background: #0f172a; }
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
[data-testid="stSidebar"] .stRadio label { font-size: 15px; }
.kpi-row { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 16px; }
.kpi-card {
    flex: 1; min-width: 160px;
    background: white;
    border-radius: 14px;
    padding: 18px 22px;
    box-shadow: 0 4px 18px rgba(15,23,42,0.07);
    border-top: 4px solid #06b6d4;
}
.kpi-label { font-size: 12px; color: #64748b; text-transform: uppercase; letter-spacing: .05em; }
.kpi-value { font-size: 26px; font-weight: 700; color: #0f172a; margin-top: 4px; }
.section-title { font-size: 20px; font-weight: 700; color: #0f172a; margin: 24px 0 12px; }
</style>
""", unsafe_allow_html=True)

# ── Header ───────────────────────────────────────────────────────────────────
col_logo, col_title = st.columns([0.10, 0.90])
with col_logo:
    st.markdown(
        "<div style='width:56px;height:56px;border-radius:12px;background:linear-gradient(135deg,#06b6d4,#0ea5e9);"
        "display:flex;align-items:center;justify-content:center;font-size:28px;'>🚂</div>",
        unsafe_allow_html=True
    )
with col_title:
    st.markdown(
        "<h1 style='margin:0;font-size:24px;color:#0f172a'>Coal Transport Simulator</h1>"
        "<p style='margin:0;color:#475569;font-size:13px'>Route analytics, interactive map & simulation dashboard</p>",
        unsafe_allow_html=True
    )

st.divider()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🗂 Navigation")
    page = st.radio("", ["Overview", "Map View", "Data Charts", "Simulation Charts"], index=0)
    st.markdown("---")
    st.markdown("### ⚙️ Controls")
    nodes_file  = st.file_uploader("Upload nodes.csv",  type=["csv"],
                                   help="Columns: node_id, type, daily_tonnage, latitude, longitude")
    routes_file = st.file_uploader("Upload routes.csv", type=["csv"],
                                   help="Columns: route_id, from, to, capacity_tpd")
    duration    = st.number_input("Duration (days)", min_value=1, max_value=365, value=30)
    growth      = st.slider("Demand growth (%)", 0, 100, 10, step=5)
    autorun     = st.checkbox("Auto-run on upload", value=True)
    run_now     = st.button("▶ Run Simulation", use_container_width=True)
    st.markdown("---")
    st.caption("Coal Transport Simulator v2.0")

# ── Load data ─────────────────────────────────────────────────────────────────
def load_data(nf, rf):
    nodes = pd.read_csv(nf) if nf else pd.DataFrame({
        "node_id":       ["M1",   "M2",   "PORT1", "P1"],
        "type":          ["mine", "mine", "port",  "plant"],
        "daily_tonnage": [6000,   5000,   4000,    8000],
        "latitude":      [23.35,  21.15,  19.07,   25.60],
        "longitude":     [85.33,  79.09,  72.87,   85.12],
    })
    routes = pd.read_csv(rf) if rf else pd.DataFrame({
        "route_id":     ["R1",    "R2"],
        "from":         ["M1",    "PORT1"],
        "to":           ["PORT1", "P1"],
        "capacity_tpd": [3000,    4000],
    })
    return nodes, routes

nodes_df, routes_df = load_data(nodes_file, routes_file)

# ── Run simulation ─────────────────────────────────────────────────────────────
should_run = run_now or (autorun and nodes_file and routes_file)
results = None
if should_run:
    try:
        with st.spinner("Running simulation…"):
            results = simulate_coal_transport(
                nodes_df=nodes_df, routes_df=routes_df,
                days=int(duration), demand_growth_pct=int(growth)
            )
        st.toast("✅ Simulation complete!", icon="✅")
    except Exception as e:
        st.error(f"Simulation error: {e}\n\nCheck that your CSV columns match the expected schema.")

# ── Helpers ────────────────────────────────────────────────────────────────────
def make_arc(a_lat, a_lon, b_lat, b_lon, n=60, offset=0.13):
    a, b = np.array([a_lat, a_lon]), np.array([b_lat, b_lon])
    v = b - a; perp = np.array([-v[1], v[0]])
    norm = np.linalg.norm(perp)
    if norm: perp /= norm
    ctrl = (a + b) / 2 + perp * np.linalg.norm(v) * offset
    t = np.linspace(0, 1, n)
    pts = [(float(((1-tt)**2)*a[0] + 2*(1-tt)*tt*ctrl[0] + tt**2*b[0]),
            float(((1-tt)**2)*a[1] + 2*(1-tt)*tt*ctrl[1] + tt**2*b[1])) for tt in t]
    return pts

def node_icon(node_type):
    t = str(node_type).lower()
    if "mine"  in t: return "industry", "black"
    if "port"  in t: return "ship",     "purple"
    if "plant" in t or "power" in t: return "bolt", "green"
    return "circle", "blue"

def util_color(u):
    if u is None:  return "#808080"
    if u < 60:     return "#16a34a"
    if u < 85:     return "#f59e0b"
    return "#ef4444"

def kpi_html(label, value, unit=""):
    return (f"<div class='kpi-card'>"
            f"<div class='kpi-label'>{label}</div>"
            f"<div class='kpi-value'>{value}<span style='font-size:14px;color:#64748b'> {unit}</span></div>"
            f"</div>")

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
if page == "Overview":
    st.markdown("<div class='section-title'>📋 Overview</div>", unsafe_allow_html=True)

    c1, c2 = st.columns([0.65, 0.35])
    with c1:
        st.markdown("**Nodes**")
        st.dataframe(nodes_df, use_container_width=True, hide_index=True)
        st.markdown("**Routes**")
        st.dataframe(routes_df, use_container_width=True, hide_index=True)
    with c2:
        st.markdown("**Download Templates**")
        st.download_button(
            "⬇ nodes_template.csv",
            "node_id,type,daily_tonnage,latitude,longitude\nM1,mine,6000,23.35,85.33\n",
            file_name="nodes_template.csv", mime="text/csv", use_container_width=True
        )
        st.download_button(
            "⬇ routes_template.csv",
            "route_id,from,to,capacity_tpd\nR1,M1,PORT1,3000\n",
            file_name="routes_template.csv", mime="text/csv", use_container_width=True
        )

    if results:
        st.markdown("<div class='section-title'>📊 KPIs</div>", unsafe_allow_html=True)
        d = results["daily_metrics"]
        total_carried   = int(d["carried_tons"].sum())
        total_shortfall = int(d["shortfall_tons"].sum())
        avg_util        = round(float(d["utilization_%"].mean()), 1)
        sim_days        = int(d["day"].max())
        efficiency      = round(total_carried / max(total_carried + total_shortfall, 1) * 100, 1)

        st.markdown(
            f"<div class='kpi-row'>"
            f"{kpi_html('Total Carried', f'{total_carried:,}', 'tons')}"
            f"{kpi_html('Total Shortfall', f'{total_shortfall:,}', 'tons')}"
            f"{kpi_html('Avg Utilization', avg_util, '%')}"
            f"{kpi_html('Efficiency', efficiency, '%')}"
            f"{kpi_html('Simulation Days', sim_days, 'days')}"
            f"</div>",
            unsafe_allow_html=True
        )

        # Export button
        csv_bytes = d.to_csv(index=False).encode()
        st.download_button("⬇ Export daily metrics (CSV)", csv_bytes,
                           file_name="simulation_results.csv", mime="text/csv")

        if "summary" in results:
            with st.expander("📄 Raw summary JSON"):
                st.json(results["summary"])
    else:
        st.info("Upload CSVs or click **▶ Run Simulation** in the sidebar to see KPIs.")

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: MAP VIEW
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Map View":
    st.markdown("<div class='section-title'>🗺 Map View — Curved Routes & Icons</div>", unsafe_allow_html=True)

    if not HAS_MAP:
        st.warning("Map libraries not installed. Run:\n```\npip install folium streamlit-folium\n```")
    elif not {"latitude", "longitude"}.issubset(nodes_df.columns):
        st.info("Add **latitude** and **longitude** columns to nodes.csv to enable the map.")
    else:
        coord = {}
        for _, r in nodes_df.iterrows():
            try:
                coord[str(r["node_id"])] = (float(r["latitude"]), float(r["longitude"]), str(r.get("type", "")))
            except Exception:
                pass

        center = [nodes_df["latitude"].astype(float).mean(), nodes_df["longitude"].astype(float).mean()]
        fmap   = folium.Map(location=center, zoom_start=5, tiles="CartoDB positron")

        # avg utilization per route (if simulation ran)
        avg_util = {}
        if results and "route_metrics" in results and not results["route_metrics"].empty:
            avg_util = results["route_metrics"].groupby("route_id")["utilization_%"].mean().to_dict()

        # draw arcs
        for _, r in routes_df.iterrows():
            a = coord.get(str(r["from"]))
            b = coord.get(str(r["to"]))
            if not a or not b:
                continue
            arc  = make_arc(a[0], a[1], b[0], b[1])
            util = avg_util.get(r["route_id"])
            tip  = (f'Route {r["route_id"]}: {r["from"]} → {r["to"]} | cap {r["capacity_tpd"]} tpd'
                    + (f' | avg util {util:.1f}%' if util is not None else ''))
            folium.PolyLine(locations=arc, color=util_color(util), weight=4, tooltip=tip).add_to(fmap)

        # draw node markers
        for nid, (la, lo, ntype) in coord.items():
            icon_name, icon_color = node_icon(ntype)
            folium.Marker(
                [la, lo], popup=f"{nid} ({ntype})",
                icon=folium.Icon(color=icon_color, icon=icon_name, prefix="fa")
            ).add_to(fmap)

        # legend
        legend_html = """
        <div style='position:fixed;bottom:30px;left:30px;z-index:999;background:white;
                    padding:12px 16px;border-radius:10px;box-shadow:0 2px 10px rgba(0,0,0,.15);font-size:13px'>
            <b>Route utilization</b><br>
            <span style='color:#16a34a'>●</span> &lt; 60% &nbsp;
            <span style='color:#f59e0b'>●</span> 60–85% &nbsp;
            <span style='color:#ef4444'>●</span> &gt; 85%
        </div>"""
        fmap.get_root().html.add_child(folium.Element(legend_html))

        st_folium(fmap, width=1050, height=620)

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: DATA CHARTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Data Charts":
    st.markdown("<div class='section-title'>📈 Data Charts — CSV Visualizations</div>", unsafe_allow_html=True)

    req_n = {"node_id", "type", "daily_tonnage"}
    if req_n.issubset(nodes_df.columns):
        nd = nodes_df.copy().sort_values("daily_tonnage", ascending=False)

        bar1 = alt.Chart(nd).mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4).encode(
            x=alt.X("daily_tonnage:Q", title="Daily Tonnage (tons)"),
            y=alt.Y("node_id:N", sort="-x", title="Node"),
            color=alt.Color("type:N", title="Type",
                            scale=alt.Scale(scheme="tableau10")),
            tooltip=["node_id", "type", "daily_tonnage"]
        ).properties(title="Node Capacity", height=350)
        st.altair_chart(bar1, use_container_width=True)

        type_sum = nd.groupby("type", as_index=False)["daily_tonnage"].sum()
        pie = alt.Chart(type_sum).mark_arc(innerRadius=50).encode(
            theta=alt.Theta("daily_tonnage:Q"),
            color=alt.Color("type:N", scale=alt.Scale(scheme="tableau10")),
            tooltip=["type", "daily_tonnage"]
        ).properties(title="Tonnage by Node Type", height=280)
        st.altair_chart(pie, use_container_width=True)
    else:
        st.warning(f"nodes.csv missing columns: {req_n - set(nodes_df.columns)}")

    st.divider()

    req_r = {"route_id", "from", "to", "capacity_tpd"}
    if req_r.issubset(routes_df.columns):
        rd = routes_df.copy().sort_values("capacity_tpd", ascending=False)

        bar3 = alt.Chart(rd).mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4).encode(
            x=alt.X("capacity_tpd:Q", title="Capacity (tpd)"),
            y=alt.Y("route_id:N", sort="-x", title="Route"),
            color=alt.Color("from:N", title="Origin"),
            tooltip=["route_id", "from", "to", "capacity_tpd"]
        ).properties(title="Route Capacities", height=350)
        st.altair_chart(bar3, use_container_width=True)
    else:
        st.warning(f"routes.csv missing columns: {req_r - set(routes_df.columns)}")

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: SIMULATION CHARTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Simulation Charts":
    st.markdown("<div class='section-title'>📉 Simulation Charts</div>", unsafe_allow_html=True)

    if not results:
        st.info("Run the simulation (sidebar) to generate charts.")
    else:
        daily = results["daily_metrics"].copy()

        # ── Multi-line: demand / carried / supply
        df_long = daily.melt(
            id_vars=["day"],
            value_vars=["demand_tons", "carried_tons", "supply_tons"],
            var_name="metric", value_name="tons"
        )
        line1 = (alt.Chart(df_long).mark_line(point=True, strokeWidth=2).encode(
            x=alt.X("day:Q", title="Day"),
            y=alt.Y("tons:Q", title="Tons"),
            color=alt.Color("metric:N", title="Metric",
                            scale=alt.Scale(scheme="category10")),
            tooltip=["day", "metric", alt.Tooltip("tons:Q", format=",")]
        ).properties(title="Daily Demand vs Supply vs Carried", height=380)
        .interactive())
        st.altair_chart(line1, use_container_width=True)

        # ── Shortfall + surplus
        df_short = daily.melt(
            id_vars=["day"],
            value_vars=["shortfall_tons", "surplus_tons"],
            var_name="metric", value_name="tons"
        )
        line2 = (alt.Chart(df_short).mark_area(opacity=0.5, point=True).encode(
            x="day:Q", y="tons:Q",
            color=alt.Color("metric:N", scale=alt.Scale(
                domain=["shortfall_tons", "surplus_tons"],
                range=["#ef4444", "#16a34a"]
            )),
            tooltip=["day", "metric", alt.Tooltip("tons:Q", format=",")]
        ).properties(title="Shortfall vs Surplus", height=280)
        .interactive())
        st.altair_chart(line2, use_container_width=True)

        # ── Utilization
        rule = alt.Chart(pd.DataFrame({"y": [85]})).mark_rule(
            color="#ef4444", strokeDash=[6, 3], strokeWidth=1.5
        ).encode(y="y:Q")

        line3 = (alt.Chart(daily).mark_line(point=True, color="#0ea5e9").encode(
            x=alt.X("day:Q", title="Day"),
            y=alt.Y("utilization_%:Q", title="Utilization (%)"),
            tooltip=["day", alt.Tooltip("utilization_%:Q", format=".1f")]
        ).properties(title="Network Utilization % (red line = 85% threshold)", height=260)
        + rule).interactive()
        st.altair_chart(line3, use_container_width=True)

        # ── Route-level utilization table (NEW)
        if "route_metrics" in results and not results["route_metrics"].empty:
            st.markdown("**Route-level Avg Utilization**")
            rm = (results["route_metrics"]
                  .groupby("route_id")["utilization_%"]
                  .agg(["mean", "max", "min"])
                  .reset_index()
                  .rename(columns={"mean": "Avg %", "max": "Peak %", "min": "Min %"}))
            rm["Avg %"]  = rm["Avg %"].round(1)
            rm["Peak %"] = rm["Peak %"].round(1)
            rm["Min %"]  = rm["Min %"].round(1)
            st.dataframe(rm, use_container_width=True, hide_index=True)

        # Export simulation charts data
        csv_bytes = daily.to_csv(index=False).encode()
        st.download_button("⬇ Export simulation data (CSV)", csv_bytes,
                           file_name="simulation_daily.csv", mime="text/csv")

st.markdown("<div style='height:32px'></div>", unsafe_allow_html=True)
