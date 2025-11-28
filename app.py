"""
Coal Transport Simulator — Modern Dashboard
Features:
- Left navigation (Overview, Map View, Data Charts, Simulation)
- Altair line charts for simulation outputs
- Folium map with curved route lines and domain-specific icons (mine/port/plant)
- Clean modern CSS and header
"""
import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
from backend.simulator import simulate_coal_transport

# Map libs (optional)
try:
    import folium
    from streamlit_folium import st_folium
    HAS_MAP = True
except Exception:
    HAS_MAP = False

# ---------------- Page config & styling ----------------
st.set_page_config(page_title="Coal Transport Simulator", layout="wide")
# small CSS for modern look
st.markdown(
    """
    <style>
    /* minimal modern style */
    body { background: #f6f9fb; }
    .header { display:flex; align-items:center; gap:12px; }
    .logo { height:48px; border-radius:8px; }
    .title { font-size:22px; margin:0; color:#0f172a; }
    .subtitle { color:#475569; margin:0; font-size:13px; }
    .card { background:white; padding:16px; border-radius:12px; box-shadow: 0 6px 20px rgba(15,23,42,0.06); }
    .nav-note { color:#64748b; font-size:13px; margin-top:8px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# header area with logo (using local file path present in your session)
# developer-provided local image path used as logo:
LOGO_PATH = "/mnt/data/070d6756-1b1d-45ad-8fa5-c8965e269380.png"

header_cols = st.columns([0.16, 0.84])
with header_cols[0]:
    # show logo if file exists
    try:
        st.image(LOGO_PATH, width=64, caption=None)
    except Exception:
        # fallback icon
        st.markdown("<div style='width:64px;height:64px;border-radius:8px;background:#06b6d4'></div>", unsafe_allow_html=True)

with header_cols[1]:
    st.markdown("<div class='header'>"
                "<div><h1 class='title'>Coal Transport Simulator</h1>"
                "<div class='subtitle'>Modern dashboard — routes, maps, and analytics</div></div>"
                "</div>", unsafe_allow_html=True)

# ---------------- Left navigation ----------------
with st.sidebar:
    st.markdown("## Navigation")
    page = st.radio("", ["Overview", "Map View", "Data Charts", "Simulation Charts"], index=0)
    st.markdown("---")
    st.markdown("### Controls")
    nodes_file = st.file_uploader("Upload nodes.csv", type=["csv"])
    routes_file = st.file_uploader("Upload routes.csv", type=["csv"])
    duration = st.number_input("Duration (days)", min_value=1, max_value=365, value=30)
    growth = st.slider("Demand growth (%)", 0, 100, 10, step=5)
    autorun = st.checkbox("Auto-run on upload", value=True)
    run_now = st.button("Run simulation")

# ---------------- Load CSVs or fallback ----------------
def load_data(nodes_file, routes_file):
    if nodes_file is not None:
        nodes = pd.read_csv(nodes_file)
    else:
        nodes = pd.DataFrame({
            "node_id": ["M1", "M2", "PORT1", "P1"],
            "type": ["mine", "mine", "port", "plant"],
            "daily_tonnage": [6000, 5000, 4000, 8000],
            "latitude": [23.35, 21.15, 19.07, 25.60],
            "longitude": [85.33, 79.09, 72.87, 85.12]
        })
    if routes_file is not None:
        routes = pd.read_csv(routes_file)
    else:
        routes = pd.DataFrame({
            "route_id": ["R1", "R2"],
            "from": ["M1", "PORT1"],
            "to": ["PORT1", "P1"],
            "capacity_tpd": [3000, 4000]
        })
    return nodes, routes

nodes_df, routes_df = load_data(nodes_file, routes_file)

# ---------------- Decide whether to run ----------------
should_run = run_now or (autorun and nodes_file is not None and routes_file is not None)

results = None
if should_run:
    try:
        with st.spinner("Running simulation..."):
            results = simulate_coal_transport(nodes_df=nodes_df, routes_df=routes_df,
                                              days=int(duration), demand_growth_pct=int(growth))
    except Exception as e:
        st.error(f"Simulation error: {e}")

# ---------------- Helper: curved arc between two lat/lon ----------------
def make_arc(a_lat, a_lon, b_lat, b_lon, n_points=50, offset=0.12):
    """
    Returns list of (lat, lon) points forming a simple bezier-like arc between two points.
    offset controls curvature magnitude (0..0.5). n_points controls resolution.
    """
    # convert to radians for simple equirectangular interpolation
    a = np.array([a_lat, a_lon], dtype=float)
    b = np.array([b_lat, b_lon], dtype=float)
    # midpoint
    m = (a + b) / 2.0
    # perpendicular vector (swap and negate)
    v = b - a
    perp = np.array([-v[1], v[0]])
    if np.all(perp == 0):
        perp = np.array([0.0, 0.0])
    perp = perp / (np.linalg.norm(perp) + 1e-9)
    # scale by distance and offset
    dist = np.linalg.norm(v)
    control = m + perp * dist * offset
    # generate quadratic bezier points: B(t) = (1-t)^2 a + 2(1-t)t control + t^2 b
    t = np.linspace(0, 1, n_points)
    points = []
    for tt in t:
        p = (1-tt)**2 * a + 2*(1-tt)*tt * control + tt**2 * b
        points.append((float(p[0]), float(p[1])))
    return points

# ---------------- Map helpers: icon selection ----------------
def node_icon(node_type):
    t = str(node_type).lower()
    if "mine" in t:
        return ("industry", "black")   # mine -> industry icon (FontAwesome)
    if "port" in t:
        return ("ship", "purple")
    if "plant" in t or "power" in t:
        return ("bolt", "green")
    return ("circle", "blue")

# ---------------- Render pages ----------------
container = st.container()

if page == "Overview":
    container.markdown("## Overview")
    col1, col2 = container.columns([0.65, 0.35])
    with col1:
        container.markdown("### Inputs")
        container.dataframe(nodes_df, use_container_width=True)
        container.dataframe(routes_df, use_container_width=True)
    with col2:
        container.markdown("### Quick Actions")
        container.download_button("Download nodes template",
                                  "node_id,type,daily_tonnage,latitude,longitude\nM1,mine,6000,23.35,85.33\n".encode(),
                                  file_name="nodes_template.csv", mime="text/csv")
        container.download_button("Download routes template",
                                  "route_id,from,to,capacity_tpd\nR1,M1,PORT1,3000\n".encode(),
                                  file_name="routes_template.csv", mime="text/csv")
        if results:
            container.markdown("### Summary")
            container.json(results["summary"])
            container.markdown("### KPIs")
            daily = results["daily_metrics"]
            kpis = {
                "Total carried (tons)": float(daily["carried_tons"].sum()),
                "Total shortfall (tons)": float(daily["shortfall_tons"].sum()),
                "Avg utilization (%)": float(daily["utilization_%"].mean()),
                "Days": int(daily["day"].max()),
            }
            container.table(pd.DataFrame(list(kpis.items()), columns=["KPI", "Value"]))
        else:
            container.info("Run a simulation (or enable Auto-run) to get summary & KPIs.")

elif page == "Map View":
    container.markdown("## Map View — curved routes & icons")
    if not HAS_MAP:
        container.warning("Map support not installed. Run: python -m pip install folium streamlit-folium")
    else:
        if not {"latitude", "longitude"}.issubset(nodes_df.columns):
            container.info("Add latitude and longitude columns to nodes.csv to see the map.")
        else:
            # build coordinate lookup
            coord = {}
            for _, r in nodes_df.iterrows():
                try:
                    coord[str(r["node_id"])] = (float(r["latitude"]), float(r["longitude"]), str(r.get("type", "")))
                except Exception:
                    pass

            center = [nodes_df["latitude"].astype(float).mean(), nodes_df["longitude"].astype(float).mean()]
            fmap = folium.Map(location=center, zoom_start=5, tiles="CartoDB positron")

            # landmarks (icons) - add a few important ports/rail hubs
            LANDMARKS = [
                ("Mundra Port", 22.74, 69.70, "port"),
                ("Nhava Sheva (JNPT)", 18.95, 72.95, "port"),
                ("Howrah Jn", 22.58, 88.34, "rail"),
            ]
            for name, la, lo, kind in LANDMARKS:
                folium.Marker([la, lo], popup=f"{name} ({kind})",
                              icon=folium.Icon(color="purple" if kind == "port" else "orange",
                                               icon="info-sign")).add_to(fmap)

            # nodes with icons
            for nid, (la, lo, ntype) in coord.items():
                icon_name, icon_color = node_icon(ntype)
                folium.Marker([la, lo],
                              popup=f"{nid} ({ntype})",
                              icon=folium.Icon(color=icon_color, icon=icon_name, prefix="fa")
                              ).add_to(fmap)

            # draw curved route lines: color by avg utilization if simulation ran
            avg_util = {}
            if results and "route_metrics" in results and not results["route_metrics"].empty:
                avg_util = results["route_metrics"].groupby("route_id")["utilization_%"].mean().to_dict()

            def color_for_util(u):
                if u is None:
                    return "#808080"
                if u < 60:
                    return "#16a34a"  # green
                if u < 85:
                    return "#f59e0b"  # orange
                return "#ef4444"    # red

            for _, r in routes_df.iterrows():
                a = coord.get(str(r["from"]))
                b = coord.get(str(r["to"]))
                if not a or not b:
                    continue
                arc = make_arc(a[0], a[1], b[0], b[1], n_points=80, offset=0.12)
                util = avg_util.get(r["route_id"])
                folium.PolyLine(locations=arc, color=color_for_util(util), weight=4,
                                tooltip=f'Route {r["route_id"]}: {r["from"]} → {r["to"]} | cap {r["capacity_tpd"]} tpd'
                                        + (f' | avg util {util:.1f}%' if util is not None else '')).add_to(fmap)

            st_folium(fmap, width=1000, height=600)

elif page == "Data Charts":
    container.markdown("## Data Charts — raw CSV visualizations")
    # Nodes visuals
    req_nodes = {"node_id", "type", "daily_tonnage"}
    if req_nodes.issubset(nodes_df.columns):
        nd = nodes_df.copy()
        nd = nd.sort_values("daily_tonnage", ascending=False)
        # bar chart: top nodes by daily_tonnage
        bar1 = alt.Chart(nd).mark_bar().encode(
            x=alt.X("daily_tonnage:Q", title="Daily tonnage"),
            y=alt.Y("node_id:N", sort='-x', title="Node"),
            color=alt.Color("type:N", legend=alt.Legend(title="Type"))
        ).properties(height=400, width=700)
        st.altair_chart(bar1, use_container_width=True)

        # grouped by type
        type_sum = nd.groupby("type", as_index=False)["daily_tonnage"].sum()
        bar2 = alt.Chart(type_sum).mark_bar().encode(
            x=alt.X("type:N", title="Type"),
            y=alt.Y("daily_tonnage:Q", title="Total daily tonnage"),
            tooltip=["type", "daily_tonnage"]
        ).properties(height=300, width=400)
        st.altair_chart(bar2, use_container_width=True)
    else:
        container.warning(f"nodes.csv missing columns: {req_nodes - set(nodes_df.columns)}")

    st.markdown("---")
    # Routes visuals
    req_routes = {"route_id", "from", "to", "capacity_tpd"}
    if req_routes.issubset(routes_df.columns):
        rd = routes_df.copy().sort_values("capacity_tpd", ascending=False)
        bar3 = alt.Chart(rd).mark_bar().encode(
            x=alt.X("capacity_tpd:Q", title="Capacity (tpd)"),
            y=alt.Y("route_id:N", sort='-x', title="Route"),
            tooltip=["route_id", "from", "to", "capacity_tpd"]
        ).properties(height=450, width=700)
        st.altair_chart(bar3, use_container_width=True)

        cap_by_from = rd.groupby("from", as_index=False)["capacity_tpd"].sum()
        bar4 = alt.Chart(cap_by_from).mark_bar().encode(
            x=alt.X("from:N", title="Origin"),
            y=alt.Y("capacity_tpd:Q", title="Total capacity"),
            tooltip=["from", "capacity_tpd"]
        ).properties(height=300)
        st.altair_chart(bar4, use_container_width=True)
    else:
        container.warning(f"routes.csv missing columns: {req_routes - set(routes_df.columns)}")

elif page == "Simulation Charts":
    container.markdown("## Simulation Charts — Altair line charts")
    if results:
        daily = results["daily_metrics"].copy()
        # prepare long form for multi-line chart
        df_long = daily.melt(id_vars=["day"], value_vars=["demand_tons", "carried_tons", "supply_tons"],
                             var_name="metric", value_name="tons")
        line1 = alt.Chart(df_long).mark_line(point=True).encode(
            x=alt.X("day:Q", title="Day"),
            y=alt.Y("tons:Q", title="Tons"),
            color=alt.Color("metric:N", title="Metric"),
            tooltip=["day", "metric", "tons"]
        ).properties(height=400)
        st.altair_chart(line1, use_container_width=True)

        # shortfall + surplus
        df_short = daily.melt(id_vars=["day"], value_vars=["shortfall_tons", "surplus_tons"],
                              var_name="metric", value_name="tons")
        line2 = alt.Chart(df_short).mark_line(point=True).encode(
            x="day:Q", y="tons:Q", color="metric:N", tooltip=["day", "metric", "tons"]
        ).properties(height=300)
        st.altair_chart(line2, use_container_width=True)

        # utilization
        line3 = alt.Chart(daily).mark_line(point=True).encode(
            x="day:Q", y=alt.Y("utilization_%:Q", title="Utilization (%)"),
            tooltip=["day", "utilization_%"]
        ).properties(height=250)
        st.altair_chart(line3, use_container_width=True)
    else:
        container.info("Run the simulation to generate charts.")

# footer spacing
st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
