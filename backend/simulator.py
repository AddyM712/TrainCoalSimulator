import pandas as pd

def simulate_coal_transport(nodes_df: pd.DataFrame,
                            routes_df: pd.DataFrame,
                            days: int = 30,
                            demand_growth_pct: int = 0):
    """
    Aggregate simulation + simple per-route allocation:
    - Supply = sum mines daily_tonnage
    - Base demand = sum plants daily_tonnage
    - Demand grows linearly to (1 + demand_growth_pct/100) by last day
    - Each day, carried tons are limited by min(total_route_capacity, supply, demand)
    - Carried is split across routes proportional to route capacity
    """

    required_nodes = {"node_id", "type", "daily_tonnage"}
    required_routes = {"route_id", "from", "to", "capacity_tpd"}
    if not required_nodes.issubset(nodes_df.columns):
        missing = required_nodes - set(nodes_df.columns)
        raise ValueError(f"nodes.csv missing columns: {missing}")
    if not required_routes.issubset(routes_df.columns):
        missing = required_routes - set(routes_df.columns)
        raise ValueError(f"routes.csv missing columns: {missing}")

    mines = nodes_df[nodes_df["type"].str.lower() == "mine"].copy()
    plants = nodes_df[nodes_df["type"].str.lower() == "plant"].copy()

    daily_supply = float(mines["daily_tonnage"].sum())
    base_demand = float(plants["daily_tonnage"].sum())
    total_capacity = float(routes_df["capacity_tpd"].sum())

    growth_factor = 1 + (demand_growth_pct / 100.0)

    # Capacity shares per route
    routes_df = routes_df.copy()
    if total_capacity > 0:
        routes_df["capacity_share"] = routes_df["capacity_tpd"] / total_capacity
    else:
        routes_df["capacity_share"] = 0.0

    daily_rows, route_rows = [], []
    carried_total, shortfall_total = 0.0, 0.0

    for d in range(1, days + 1):
        ramp = 1.0 + (d - 1) * (growth_factor - 1.0) / max(days - 1, 1)
        demand_today = base_demand * ramp
        supply_today = daily_supply

        transport_ceiling = min(total_capacity, supply_today)
        carried_today = min(transport_ceiling, demand_today)
        shortfall_today = max(demand_today - carried_today, 0.0)
        surplus_today = max(supply_today - carried_today, 0.0)
        util_today = (carried_today / total_capacity * 100.0) if total_capacity else 0.0

        carried_total += carried_today
        shortfall_total += shortfall_today

        daily_rows.append({
            "day": d,
            "demand_tons": demand_today,
            "supply_tons": supply_today,
            "carried_tons": carried_today,
            "shortfall_tons": shortfall_today,
            "surplus_tons": surplus_today,
            "utilization_%": util_today,
        })

        # allocate proportionally by capacity
        if carried_today > 0 and total_capacity > 0:
            for _, r in routes_df.iterrows():
                route_flow = carried_today * float(r["capacity_share"])
                route_rows.append({
                    "day": d,
                    "route_id": r["route_id"],
                    "from": r["from"],
                    "to": r["to"],
                    "capacity_tpd": float(r["capacity_tpd"]),
                    "carried_tons": route_flow,
                    "utilization_%": (route_flow / float(r["capacity_tpd"]) * 100.0) if r["capacity_tpd"] else 0.0
                })
        else:
            for _, r in routes_df.iterrows():
                route_rows.append({
                    "day": d,
                    "route_id": r["route_id"],
                    "from": r["from"],
                    "to": r["to"],
                    "capacity_tpd": float(r["capacity_tpd"]),
                    "carried_tons": 0.0,
                    "utilization_%": 0.0
                })

    daily_metrics = pd.DataFrame(daily_rows)
    route_metrics = pd.DataFrame(route_rows)

    summary = {
        "days": int(days),
        "demand_growth_%": int(demand_growth_pct),
        "total_demand_tons": float(daily_metrics["demand_tons"].sum()),
        "total_carried_tons": float(carried_total),
        "total_shortfall_tons": float(shortfall_total),
        "avg_utilization_%": float(daily_metrics["utilization_%"].mean()) if not daily_metrics.empty else 0.0,
        "total_route_capacity_tpd": float(total_capacity),
        "daily_supply_tpd": float(daily_supply),
        "base_demand_tpd": float(base_demand),
    }

    return {
        "summary": summary,
        "daily_metrics": daily_metrics,
        "route_metrics": route_metrics
    }
