"""
Coal Transport Simulator — v3 Enhanced Dashboard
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

st.set_page_config(page_title="Coal Transport Simulator", layout="wide", page_icon="🚂")

st.markdown("""
<style>
html, body, [data-testid="stAppViewContainer"] { background: #f0f4f8; }
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
    border-right: 1px solid #334155;
}
[data-testid="stSidebar"] * { color: #cbd5e1 !important; }
[data-testid="stSidebar"] h2 { color: #f1f5f9 !important; font-size:16px; }
[data-testid="stSidebar"] .stButton>button {
    background: linear-gradient(135deg,#06b6d4,#0284c7);
    color: white !important; border:none; border-radius:8px; font-weight:600; padding:10px;
}
.kpi-grid { display:flex; gap:14px; flex-wrap:wrap; margin:12px 0 24px; }
.kpi-card {
    flex:1; min-width:150px; background:white; border-radius:14px;
    padding:18px 20px; box-shadow:0 2px 12px rgba(15,23,42,0.08);
    border-left:5px solid #06b6d4;
}
.kpi-label { font-size:11px; font-weight:600; color:#64748b;
             text-transform:uppercase; letter-spacing:.07em; margin-bottom:6px; }
.kpi-value { font-size:26px; font-weight:800; color:#0f172a; line-height:1; }
.kpi-unit  { font-size:13px; color:#94a3b8; margin-left:3px; }
.sec { font-size:20px; font-weight:700; color:#0f172a; margin:28px 0 14px; }
</style>
""", unsafe_allow_html=True)

# Header
c1, c2 = st.columns([0.08, 0.92])
with c1:
    st.markdown(
        "<div style='width:58px;height:58px;border-radius:14px;"
        "background:linear-gradient(135deg,#0284c7,#06b6d4);"
        "display:flex;align-items:center;justify-content:center;font-size:30px;'>🚂</div>",
        unsafe_allow_html=True)
with c2:
    st.markdown(
        "<h1 style='margin:0;font-size:26px;font-weight:800;color:#0f172a'>"
        "Coal Transport Simulator</h1>"
        "<p style='margin:0;color:#64748b;font-size:13px'>"
        "India rail & port logistics — route analytics, live map & simulation</p>",
        unsafe_allow_html=True)
st.divider()

# Sidebar
with st.sidebar:
    st.markdown("## 🗂 Navigation")
    page = st.radio("", ["Overview", "Map View", "Data Charts", "Simulation Charts"], index=0)
    st.markdown("---")
    st.markdown("### ⚙️ Controls")
    nodes_file  = st.file_uploader("Upload nodes.csv",  type=["csv"])
    routes_file = st.file_uploader("Upload routes.csv", type=["csv"])
    duration    = st.number_input("Duration (days)", 1, 365, 30)
    growth      = st.slider("Demand growth (%)", 0, 100, 10, step=5)
    autorun     = st.checkbox("Auto-run on upload", value=True)
    run_now     = st.button("▶ Run Simulation", use_container_width=True)
    st.markdown("---")
    st.caption("v3.0 · Coal Transport Simulator")

# Load data
def load_data(nf, rf):
    nodes = pd.read_csv(nf) if nf else pd.DataFrame({
        "node_id":["M01","M02","PORT1","PORT2","P01","P02"],
        "type":["mine","mine","port","port","plant","plant"],
        "daily_tonnage":[12000,9500,30000,25000,14000,12500],
        "latitude":[23.67,23.35,20.26,17.69,27.10,23.48],
        "longitude":[85.93,85.33,86.74,83.22,78.01,87.31],
        "state":["Jharkhand","Jharkhand","Odisha","AP","UP","WB"],
        "owner":["Coal India","Tata Steel","Paradip Port","Vizag Port","NTPC","DVC"],
    })
    routes = pd.read_csv(rf) if rf else pd.DataFrame({
        "route_id":["R01","R02","R03","R04"],
        "from":["M01","M02","PORT1","PORT2"],
        "to":["PORT1","PORT2","P01","P02"],
        "capacity_tpd":[8000,7000,9000,6000],
        "mode":["rail","rail","ship","ship"],
        "distance_km":[380,320,1200,600],
        "cost_per_ton":[210,195,145,98],
    })
    return nodes, routes

nodes_df, routes_df = load_data(nodes_file, routes_file)

# Run simulation
should_run = run_now or (autorun and nodes_file and routes_file)
results = None
if should_run:
    try:
        with st.spinner("Running simulation…"):
            results = simulate_coal_transport(
                nodes_df=nodes_df, routes_df=routes_df,
                days=int(duration), demand_growth_pct=int(growth))
        st.toast("✅ Simulation complete!", icon="✅")
    except Exception as e:
        st.error(f"Simulation error: {e}")

# Helpers
def make_arc(a_lat, a_lon, b_lat, b_lon, n=60, offset=0.13):
    a, b = np.array([a_lat, a_lon]), np.array([b_lat, b_lon])
    v = b - a
    perp = np.array([-v[1], v[0]])
    nm = np.linalg.norm(perp)
    if nm: perp /= nm
    ctrl = (a+b)/2 + perp * np.linalg.norm(v) * offset
    t = np.linspace(0, 1, n)
    return [(float((1-tt)**2*a[0]+2*(1-tt)*tt*ctrl[0]+tt**2*b[0]),
             float((1-tt)**2*a[1]+2*(1-tt)*tt*ctrl[1]+tt**2*b[1])) for tt in t]

def node_icon(nt):
    t = str(nt).lower()
    if "mine"  in t: return "industry","black"
    if "port"  in t: return "ship","purple"
    if "plant" in t or "power" in t: return "bolt","green"
    return "circle","blue"

def util_color(u):
    if u is None: return "#94a3b8"
    if u < 60:    return "#16a34a"
    if u < 85:    return "#f59e0b"
    return "#ef4444"

def mode_color(m):
    m = str(m).lower()
    if "rail" in m: return "#0284c7"
    if "ship" in m: return "#7c3aed"
    if "road" in m: return "#d97706"
    return "#64748b"

def kpi(label, value, unit="", color="#06b6d4"):
    return (f"<div class='kpi-card' style='border-left-color:{color}'>"
            f"<div class='kpi-label'>{label}</div>"
            f"<div class='kpi-value'>{value}<span class='kpi-unit'>{unit}</span></div></div>")

# ── OVERVIEW ─────────────────────────────────────────────────────────────────
if page == "Overview":
    st.markdown("<div class='sec'>📋 Overview</div>", unsafe_allow_html=True)

    n_mines  = len(nodes_df[nodes_df["type"]=="mine"])  if "type" in nodes_df.columns else "—"
    n_ports  = len(nodes_df[nodes_df["type"]=="port"])  if "type" in nodes_df.columns else "—"
    n_plants = len(nodes_df[nodes_df["type"]=="plant"]) if "type" in nodes_df.columns else "—"
    total_cap    = int(routes_df["capacity_tpd"].sum()) if "capacity_tpd" in routes_df.columns else 0
    total_supply = int(nodes_df[nodes_df["type"]=="mine"]["daily_tonnage"].sum()) if "type" in nodes_df.columns else 0

    st.markdown(
        f"<div class='kpi-grid'>"
        f"{kpi('Mines', n_mines, '', '#78716c')}"
        f"{kpi('Ports', n_ports, '', '#7c3aed')}"
        f"{kpi('Plants', n_plants, '', '#059669')}"
        f"{kpi('Routes', len(routes_df), '', '#0284c7')}"
        f"{kpi('Total Mine Supply', f'{total_supply:,}', 'tpd', '#0f172a')}"
        f"{kpi('Total Route Cap', f'{total_cap:,}', 'tpd', '#06b6d4')}"
        f"</div>", unsafe_allow_html=True)

    col1, col2 = st.columns([0.65, 0.35])
    with col1:
        st.markdown("**Nodes**")
        st.dataframe(nodes_df, use_container_width=True, hide_index=True, height=280)
        st.markdown("**Routes**")
        st.dataframe(routes_df, use_container_width=True, hide_index=True, height=260)
    with col2:
        st.markdown("**Download Templates**")
        st.download_button("⬇ nodes_template.csv", nodes_df.to_csv(index=False),
            file_name="nodes_template.csv", mime="text/csv", use_container_width=True)
        st.download_button("⬇ routes_template.csv", routes_df.to_csv(index=False),
            file_name="routes_template.csv", mime="text/csv", use_container_width=True)
        if "state" in nodes_df.columns:
            st.markdown("**Tonnage by State**")
            sc = nodes_df.groupby("state")["daily_tonnage"].sum().reset_index()
            sc.columns = ["State","Daily Tonnage"]
            st.dataframe(sc.sort_values("Daily Tonnage", ascending=False),
                         use_container_width=True, hide_index=True)

    if results:
        st.markdown("<div class='sec'>📊 Simulation KPIs</div>", unsafe_allow_html=True)
        d = results["daily_metrics"]
        total_carried   = int(d["carried_tons"].sum())
        total_shortfall = int(d["shortfall_tons"].sum())
        avg_util        = round(float(d["utilization_%"].mean()), 1)
        sim_days        = int(d["day"].max())
        efficiency      = round(total_carried / max(total_carried + total_shortfall, 1) * 100, 1)
        st.markdown(
            f"<div class='kpi-grid'>"
            f"{kpi('Total Carried', f'{total_carried:,}', 'tons', '#16a34a')}"
            f"{kpi('Total Shortfall', f'{total_shortfall:,}', 'tons', '#ef4444')}"
            f"{kpi('Avg Utilization', avg_util, '%', '#f59e0b')}"
            f"{kpi('Efficiency', efficiency, '%', '#0284c7')}"
            f"{kpi('Days Simulated', sim_days, '', '#7c3aed')}"
            f"</div>", unsafe_allow_html=True)
        st.download_button("⬇ Export simulation results (CSV)",
            d.to_csv(index=False).encode(), file_name="simulation_results.csv", mime="text/csv")
    else:
        st.info("Upload CSVs or click **▶ Run Simulation** to see KPIs.")

# ── MAP VIEW ──────────────────────────────────────────────────────────────────
elif page == "Map View":
    st.markdown("<div class='sec'>🗺 Map View</div>", unsafe_allow_html=True)
    if not HAS_MAP:
        st.warning("Run: `pip install folium streamlit-folium`")
    elif not {"latitude","longitude"}.issubset(nodes_df.columns):
        st.info("Add **latitude** and **longitude** to nodes.csv.")
    else:
        coord = {}
        for _, r in nodes_df.iterrows():
            try: coord[str(r["node_id"])] = (float(r["latitude"]), float(r["longitude"]), str(r.get("type","")))
            except: pass

        center = [nodes_df["latitude"].astype(float).mean(), nodes_df["longitude"].astype(float).mean()]
        fmap   = folium.Map(location=center, zoom_start=5, tiles="CartoDB positron")

        avg_util = {}
        if results and "route_metrics" in results and not results["route_metrics"].empty:
            avg_util = results["route_metrics"].groupby("route_id")["utilization_%"].mean().to_dict()

        has_mode = "mode" in routes_df.columns
        for _, r in routes_df.iterrows():
            a = coord.get(str(r["from"]))
            b = coord.get(str(r["to"]))
            if not a or not b: continue
            arc   = make_arc(a[0], a[1], b[0], b[1])
            util  = avg_util.get(r["route_id"])
            color = util_color(util) if results else (mode_color(r["mode"]) if has_mode else "#0284c7")
            dist  = f' | {int(r["distance_km"])} km' if "distance_km" in r else ""
            cost  = f' | ₹{r["cost_per_ton"]}/ton'   if "cost_per_ton"  in r else ""
            tip   = f'Route {r["route_id"]}: {r["from"]} → {r["to"]} | {r["capacity_tpd"]} tpd{dist}{cost}'
            if util is not None: tip += f' | util {util:.1f}%'
            folium.PolyLine(locations=arc, color=color, weight=3.5, opacity=0.85, tooltip=tip).add_to(fmap)

        for nid, (la, lo, ntype) in coord.items():
            icon_name, icon_color = node_icon(ntype)
            row = nodes_df[nodes_df["node_id"]==nid]
            popup_txt = f"<b>{nid}</b> ({ntype})"
            if not row.empty:
                for col, label in [("owner",""), ("state",""), ("daily_tonnage","tpd")]:
                    if col in row.columns:
                        val = row.iloc[0][col]
                        popup_txt += f"<br>{f'{int(val):,} {label}' if col=='daily_tonnage' else val}"
            folium.Marker([la, lo],
                popup=folium.Popup(popup_txt, max_width=200),
                icon=folium.Icon(color=icon_color, icon=icon_name, prefix="fa")).add_to(fmap)

        legend = (
            "<div style='position:fixed;bottom:30px;left:30px;z-index:999;background:white;"
            "padding:12px 16px;border-radius:10px;box-shadow:0 2px 10px rgba(0,0,0,.15);font-size:12px'>"
            + ("<b>Utilization</b><br>"
               "<span style='color:#16a34a'>●</span> &lt;60% &nbsp;"
               "<span style='color:#f59e0b'>●</span> 60–85% &nbsp;"
               "<span style='color:#ef4444'>●</span> &gt;85%" if results else
               "<b>Transport Mode</b><br>"
               "<span style='color:#0284c7'>●</span> Rail &nbsp;"
               "<span style='color:#7c3aed'>●</span> Ship &nbsp;"
               "<span style='color:#d97706'>●</span> Road")
            + "</div>")
        fmap.get_root().html.add_child(folium.Element(legend))
        st_folium(fmap, width=1060, height=640)

# ── DATA CHARTS ───────────────────────────────────────────────────────────────
elif page == "Data Charts":
    st.markdown("<div class='sec'>📈 Data Charts</div>", unsafe_allow_html=True)

    if {"node_id","type","daily_tonnage"}.issubset(nodes_df.columns):
        nd = nodes_df.copy()
        t1, t2 = st.tabs(["By Node", "By State & Type"])

        with t1:
            bar1 = alt.Chart(nd.sort_values("daily_tonnage", ascending=False)).mark_bar(
                cornerRadiusTopRight=5, cornerRadiusBottomRight=5).encode(
                x=alt.X("daily_tonnage:Q", title="Daily Tonnage (tons)"),
                y=alt.Y("node_id:N", sort="-x", title="Node"),
                color=alt.Color("type:N", scale=alt.Scale(
                    domain=["mine","port","plant"], range=["#78716c","#7c3aed","#059669"]), title="Type"),
                tooltip=["node_id","type","daily_tonnage"]
                        + (["state"] if "state" in nd.columns else [])
                        + (["owner"] if "owner" in nd.columns else [])
            ).properties(title="Node Daily Tonnage", height=520)
            st.altair_chart(bar1, use_container_width=True)

        with t2:
            if "state" in nd.columns:
                state_sum = nd.groupby("state", as_index=False)["daily_tonnage"].sum()
                bar_s = alt.Chart(state_sum.sort_values("daily_tonnage", ascending=False)).mark_bar(
                    cornerRadiusTopRight=5, cornerRadiusBottomRight=5, color="#0284c7").encode(
                    x=alt.X("daily_tonnage:Q", title="Total Daily Tonnage"),
                    y=alt.Y("state:N", sort="-x"),
                    tooltip=["state","daily_tonnage"]
                ).properties(title="Tonnage by State", height=340)
                st.altair_chart(bar_s, use_container_width=True)

            donut = alt.Chart(
                nd.groupby("type", as_index=False)["daily_tonnage"].sum()
            ).mark_arc(innerRadius=55, outerRadius=110).encode(
                theta="daily_tonnage:Q",
                color=alt.Color("type:N", scale=alt.Scale(
                    domain=["mine","port","plant"], range=["#78716c","#7c3aed","#059669"])),
                tooltip=["type","daily_tonnage"]
            ).properties(title="Share by Node Type", height=280)
            st.altair_chart(donut, use_container_width=True)

    st.divider()
    if {"route_id","from","to","capacity_tpd"}.issubset(routes_df.columns):
        rd = routes_df.copy()
        t3, t4 = st.tabs(["Route Capacity", "Cost & Distance"])

        with t3:
            bar3 = alt.Chart(rd.sort_values("capacity_tpd", ascending=False)).mark_bar(
                cornerRadiusTopRight=5, cornerRadiusBottomRight=5).encode(
                x=alt.X("capacity_tpd:Q", title="Capacity (tpd)"),
                y=alt.Y("route_id:N", sort="-x"),
                color=alt.Color("mode:N" if "mode" in rd.columns else alt.value("#0284c7"),
                    scale=alt.Scale(domain=["rail","ship","road"],
                                    range=["#0284c7","#7c3aed","#d97706"]), title="Mode"),
                tooltip=["route_id","from","to","capacity_tpd"]
                        + (["mode"] if "mode" in rd.columns else [])
            ).properties(title="Route Capacities by Mode", height=520)
            st.altair_chart(bar3, use_container_width=True)

        with t4:
            if "distance_km" in rd.columns and "cost_per_ton" in rd.columns:
                scatter = alt.Chart(rd).mark_circle(size=80, opacity=0.8).encode(
                    x=alt.X("distance_km:Q", title="Distance (km)"),
                    y=alt.Y("cost_per_ton:Q", title="Cost per Ton (₹)"),
                    color=alt.Color("mode:N" if "mode" in rd.columns else alt.value("#0284c7"),
                        scale=alt.Scale(domain=["rail","ship","road"],
                                        range=["#0284c7","#7c3aed","#d97706"])),
                    size=alt.Size("capacity_tpd:Q", title="Capacity (tpd)"),
                    tooltip=["route_id","from","to","distance_km","cost_per_ton","capacity_tpd"]
                ).properties(title="Distance vs Cost (bubble = capacity)", height=380)
                st.altair_chart(scatter, use_container_width=True)
            else:
                st.info("Add **distance_km** and **cost_per_ton** columns for this chart.")

# ── SIMULATION CHARTS ─────────────────────────────────────────────────────────
elif page == "Simulation Charts":
    st.markdown("<div class='sec'>📉 Simulation Charts</div>", unsafe_allow_html=True)
    if not results:
        st.info("Run the simulation from the sidebar to generate charts.")
    else:
        daily = results["daily_metrics"].copy()

        df_long = daily.melt(id_vars=["day"],
            value_vars=["demand_tons","carried_tons","supply_tons"],
            var_name="metric", value_name="tons")
        line1 = (alt.Chart(df_long).mark_line(strokeWidth=2.5).encode(
            x=alt.X("day:Q", title="Day"),
            y=alt.Y("tons:Q", title="Tons"),
            color=alt.Color("metric:N", scale=alt.Scale(
                domain=["demand_tons","carried_tons","supply_tons"],
                range=["#ef4444","#16a34a","#0284c7"]), title="Metric"),
            tooltip=["day","metric", alt.Tooltip("tons:Q", format=",")]
        ).properties(title="Daily Demand vs Supply vs Carried", height=360).interactive())
        st.altair_chart(line1, use_container_width=True)

        col1, col2 = st.columns(2)
        with col1:
            df_s = daily.melt(id_vars=["day"],
                value_vars=["shortfall_tons","surplus_tons"],
                var_name="metric", value_name="tons")
            area = (alt.Chart(df_s).mark_area(opacity=0.55).encode(
                x="day:Q", y="tons:Q",
                color=alt.Color("metric:N", scale=alt.Scale(
                    domain=["shortfall_tons","surplus_tons"],
                    range=["#ef4444","#16a34a"]), title=""),
                tooltip=["day","metric", alt.Tooltip("tons:Q", format=",")]
            ).properties(title="Shortfall vs Surplus", height=280).interactive())
            st.altair_chart(area, use_container_width=True)

        with col2:
            rule  = alt.Chart(pd.DataFrame({"y":[85]})).mark_rule(
                color="#ef4444", strokeDash=[6,3], strokeWidth=1.5).encode(y="y:Q")
            line3 = (alt.Chart(daily).mark_line(strokeWidth=2, color="#0284c7").encode(
                x="day:Q",
                y=alt.Y("utilization_%:Q", title="Utilization (%)", scale=alt.Scale(domain=[0,110])),
                tooltip=["day", alt.Tooltip("utilization_%:Q", format=".1f")]
            ).properties(title="Utilization % (85% threshold)", height=280) + rule).interactive()
            st.altair_chart(line3, use_container_width=True)

        if "route_metrics" in results and not results["route_metrics"].empty:
            st.markdown("**Route-level Performance**")
            rm = (results["route_metrics"].groupby("route_id")["utilization_%"]
                  .agg(["mean","max","min"]).reset_index()
                  .rename(columns={"mean":"Avg %","max":"Peak %","min":"Min %"}))
            for col in ["Avg %","Peak %","Min %"]:
                rm[col] = rm[col].round(1)
            st.dataframe(rm, use_container_width=True, hide_index=True)

        st.download_button("⬇ Export simulation data (CSV)",
            daily.to_csv(index=False).encode(),
            file_name="simulation_daily.csv", mime="text/csv")

st.markdown("<div style='height:36px'></div>", unsafe_allow_html=True)
