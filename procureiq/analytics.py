import pandas as pd
from .database import query_df

def procurement_kpis():
    po = query_df("""
      SELECT COUNT(*) total_pos,
             SUM(CASE WHEN status='Overdue' THEN 1 ELSE 0 END) overdue_pos,
             SUM(CASE WHEN status='In Transit' THEN 1 ELSE 0 END) in_transit,
             SUM(ordered_qty * unit_price) total_po_value
      FROM purchase_orders
    """).iloc[0].to_dict()
    delivered = query_df("""
      SELECT COUNT(*) delivered,
             SUM(CASE WHEN date(s.actual_delivery) <= date(p.promised_date) THEN 1 ELSE 0 END) on_time
      FROM purchase_orders p JOIN shipments s ON p.po_id=s.po_id
      WHERE p.received_qty >= p.ordered_qty AND s.actual_delivery IS NOT NULL
    """).iloc[0]
    otd = (100 * delivered["on_time"] / delivered["delivered"]) if delivered["delivered"] else 0
    shortage = shortage_analysis()
    po.update({"otd_pct": round(float(otd), 1), "at_risk_parts": int((shortage["risk_level"].isin(["High","Critical"])).sum())})
    return po

def overdue_pos():
    return query_df("""
      SELECT p.po_id, s.supplier_name, a.part_name, p.ordered_qty, p.received_qty,
             p.promised_date, sh.expected_delivery,
             CAST(julianday('now') - julianday(p.promised_date) AS INTEGER) days_past_promise,
             p.status
      FROM purchase_orders p
      JOIN suppliers s ON p.supplier_id=s.supplier_id
      JOIN parts a ON p.part_id=a.part_id
      JOIN shipments sh ON p.po_id=sh.po_id
      WHERE p.received_qty < p.ordered_qty AND date(p.promised_date) < date('now')
      ORDER BY days_past_promise DESC
    """)

def supplier_performance():
    return query_df("""
      SELECT s.supplier_id, s.supplier_name, s.country,
             COUNT(p.po_id) total_pos,
             ROUND(100.0 * SUM(CASE WHEN p.received_qty >= p.ordered_qty
                  AND date(sh.actual_delivery) <= date(p.promised_date) THEN 1 ELSE 0 END)
                  / NULLIF(SUM(CASE WHEN p.received_qty >= p.ordered_qty THEN 1 ELSE 0 END),0),1) otd_pct,
             ROUND(AVG(CASE WHEN sh.actual_delivery IS NOT NULL
                  THEN julianday(sh.actual_delivery)-julianday(p.order_date) END),1) avg_lead_time,
             s.quality_rating, s.approved
      FROM suppliers s
      LEFT JOIN purchase_orders p ON s.supplier_id=p.supplier_id
      LEFT JOIN shipments sh ON p.po_id=sh.po_id
      GROUP BY s.supplier_id, s.supplier_name, s.country, s.quality_rating, s.approved
      ORDER BY otd_pct ASC
    """)

def shortage_analysis():
    inv = query_df("""
      SELECT i.part_id, p.part_name, p.criticality, p.unit_cost,
             i.on_hand_qty, i.reserved_qty, i.safety_stock,
             MAX(i.on_hand_qty-i.reserved_qty,0) available_qty
      FROM inventory i JOIN parts p ON i.part_id=p.part_id
    """)
    dem = query_df("""
      SELECT part_id, SUM(required_qty) next_30_day_demand,
             MIN(required_date) next_required_date
      FROM demand WHERE date(required_date) <= date('now','+30 day')
      GROUP BY part_id
    """)
    incoming = query_df("""
      SELECT part_id, SUM(ordered_qty-received_qty) incoming_qty,
             MIN(promised_date) next_incoming_date
      FROM purchase_orders
      WHERE received_qty < ordered_qty
      GROUP BY part_id
    """)
    df = inv.merge(dem, on="part_id", how="left").merge(incoming, on="part_id", how="left")
    for col in ["next_30_day_demand","incoming_qty"]:
        df[col] = df[col].fillna(0)
    df["projected_balance"] = df["available_qty"] + df["incoming_qty"] - df["next_30_day_demand"]
    df["shortage_vs_safety_stock"] = (df["safety_stock"] - df["projected_balance"]).clip(lower=0)
    df["shortage_vs_zero"] = (0 - df["projected_balance"]).clip(lower=0)
    df["inventory_value"] = df["available_qty"] * df["unit_cost"]
    df["risk_score"] = (
        (df["shortage_vs_safety_stock"] > 0).astype(int) * 30
        + (df["projected_balance"] < 0).astype(int) * 30
        + df["criticality"].map({"Critical":20,"High":12,"Standard":5}).fillna(5)
        + (df["next_30_day_demand"] > df["available_qty"]).astype(int) * 20
    ).clip(0,100)
    df["risk_level"] = pd.cut(df["risk_score"], [-1,29,59,79,100], labels=["Low","Medium","High","Critical"]).astype(str)
    return df.sort_values(["risk_score","shortage_vs_safety_stock"], ascending=False)

def excess_inventory():
    df = query_df("""
      SELECT i.part_id, p.part_name, p.unit_cost, i.on_hand_qty, i.reserved_qty,
             MAX(i.on_hand_qty-i.reserved_qty,0) available_qty,
             COALESCE(SUM(d.required_qty),0) next_30_day_demand
      FROM inventory i JOIN parts p ON i.part_id=p.part_id
      LEFT JOIN demand d ON i.part_id=d.part_id AND date(d.required_date)<=date('now','+30 day')
      GROUP BY i.part_id, p.part_name, p.unit_cost, i.on_hand_qty, i.reserved_qty
    """)
    df["coverage_days"] = df.apply(lambda r: (r.available_qty / (r.next_30_day_demand/30)) if r.next_30_day_demand else 999, axis=1)
    df["inventory_value"] = df["available_qty"] * df["unit_cost"]
    return df.sort_values("coverage_days", ascending=False)

def part_context(part_id):
    shortage = shortage_analysis()
    row = shortage[shortage.part_id == part_id]
    if row.empty:
        return {}
    return row.iloc[0].to_dict()
