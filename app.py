import streamlit as st
import pandas as pd
import plotly.express as px
from procureiq.database import initialize_database, query_df
from procureiq.analytics import procurement_kpis, overdue_pos, supplier_performance, shortage_analysis, excess_inventory
from procureiq.agents import run_multi_agent_workflow

st.set_page_config(page_title="ProcureIQ | Procurement Intelligence", page_icon="📦", layout="wide")
initialize_database()

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {background: rgba(128,128,128,.08); padding: 14px; border-radius: 12px;}
.small-muted {color: #8b949e; font-size: .85rem;}
</style>
""", unsafe_allow_html=True)

st.sidebar.title("📦 ProcureIQ")
st.sidebar.caption("Procurement Intelligence Platform")
page = st.sidebar.radio("Navigation", ["Overview", "Supplier Intelligence", "Inventory & Shortages", "AI Buyer Assistant", "Data Explorer"])
st.sidebar.divider()
st.sidebar.caption("Synthetic demonstration data. Not affiliated with Applied Materials.")
if st.sidebar.button("Regenerate demo data"):
    initialize_database(force_reset=True)
    st.rerun()

st.title("ProcureIQ")
st.caption("Semiconductor spare-parts procurement & supply continuity intelligence")
st.info("Demonstration prototype using synthetic data. It is not an Applied Materials internal system or dataset.")

if page == "Overview":
    k = procurement_kpis()
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Purchase orders", f"{int(k['total_pos']):,}")
    c2.metric("Overdue POs", f"{int(k['overdue_pos']):,}")
    c3.metric("Supplier OTD", f"{k['otd_pct']}%")
    c4.metric("At-risk parts", f"{k['at_risk_parts']:,}")
    st.subheader("Procurement health")
    left,right = st.columns(2)
    with left:
        suppliers = supplier_performance().dropna(subset=["otd_pct"]).sort_values("otd_pct")
        fig = px.bar(suppliers.head(12), x="otd_pct", y="supplier_name", orientation="h",
                     title="Lowest supplier on-time delivery", labels={"otd_pct":"OTD %","supplier_name":"Supplier"})
        st.plotly_chart(fig, use_container_width=True)
    with right:
        risk = shortage_analysis()
        counts = risk["risk_level"].value_counts().reindex(["Critical","High","Medium","Low"]).fillna(0).reset_index()
        counts.columns = ["Risk level","Parts"]
        fig = px.bar(counts, x="Risk level", y="Parts", color="Risk level", title="Component risk distribution")
        st.plotly_chart(fig, use_container_width=True)
    st.subheader("Priority exceptions")
    st.dataframe(overdue_pos().head(15), use_container_width=True, hide_index=True)
    st.caption(f"Illustrative open PO value: {k['total_po_value']:,.2f} (dataset currency units; not actual company spend).")

elif page == "Supplier Intelligence":
    st.subheader("Supplier performance scorecard")
    df = supplier_performance()
    st.dataframe(df, use_container_width=True, hide_index=True)
    valid = df.dropna(subset=["otd_pct"])
    if not valid.empty:
        fig = px.scatter(valid, x="avg_lead_time", y="otd_pct", size="total_pos",
                         color="approved", hover_name="supplier_name",
                         title="Supplier delivery performance vs. average lead time",
                         labels={"avg_lead_time":"Average lead time (days)","otd_pct":"OTD %","approved":"Approved supplier"})
        st.plotly_chart(fig, use_container_width=True)
    st.markdown("**Interpretation:** OTD is calculated only from fully received orders with a recorded actual delivery date. Suppliers with no completed orders have no calculated OTD.")

elif page == "Inventory & Shortages":
    st.subheader("Projected inventory risk")
    df = shortage_analysis()
    f1,f2 = st.columns(2)
    with f1:
        level = st.multiselect("Risk level", ["Critical","High","Medium","Low"], default=["Critical","High"])
    with f2:
        criticality = st.multiselect("Part criticality", ["Critical","High","Standard"], default=["Critical","High","Standard"])
    filtered = df[df.risk_level.isin(level) & df.criticality.isin(criticality)]
    st.dataframe(filtered[["part_id","part_name","criticality","available_qty","incoming_qty","next_30_day_demand","projected_balance","safety_stock","shortage_vs_safety_stock","risk_score","risk_level"]], use_container_width=True, hide_index=True)
    st.subheader("Excess inventory candidates")
    ex = excess_inventory()
    st.dataframe(ex.sort_values("coverage_days", ascending=False).head(15), use_container_width=True, hide_index=True)
    st.caption("Projected balance = available stock + all open PO quantity − next-30-day demand. This MVP does not time-phase every receipt against each demand date; validate dates before making a real purchasing decision.")

elif page == "AI Buyer Assistant":
    st.subheader("Multi-agent procurement investigation")
    st.write("Run a coordinated investigation across shortage, supplier, action-planning and buyer-assistant agents.")
    if st.button("Run AI investigation", type="primary"):
        with st.spinner("Agents are investigating procurement exceptions..."):
            result = run_multi_agent_workflow()
        st.session_state["agent_result"] = result
    result = st.session_state.get("agent_result")
    if result:
        a,b = st.columns(2)
        with a:
            st.markdown("### 1. Shortage Detection Agent")
            st.write(result["shortage"]["summary"])
            st.dataframe(pd.DataFrame(result["shortage"]["findings"]), use_container_width=True, hide_index=True)
        with b:
            st.markdown("### 2. Supplier Intelligence Agent")
            st.write(result["supplier"]["summary"])
            st.dataframe(pd.DataFrame(result["supplier"]["weak_suppliers"]), use_container_width=True, hide_index=True)
        st.markdown("### 3. Procurement Action Planner")
        st.write(result["plan"]["summary"])
        st.dataframe(pd.DataFrame(result["plan"]["actions"]), use_container_width=True, hide_index=True)
        st.markdown("### 4. Buyer Assistant")
        st.markdown(result["assistant"]["summary"])
        st.warning("AI output is decision support only. Verify quantities, dates, supplier approvals and contractual constraints before taking action.")
    else:
        st.info("Select **Run AI investigation** to execute the four-agent workflow. Without a Gemini API key, the system uses deterministic agent logic and still works end-to-end.")

elif page == "Data Explorer":
    st.subheader("Underlying procurement data")
    tables = ["suppliers","parts","purchase_orders","shipments","inventory","demand"]
    selected = st.selectbox("Choose a table", tables)
    data = query_df(f"SELECT * FROM {selected} LIMIT 500")
    st.write(f"Showing up to 500 records from `{selected}`.")
    st.dataframe(data, use_container_width=True, hide_index=True)
    st.download_button("Download this table as CSV", data.to_csv(index=False).encode("utf-8"),
                       file_name=f"{selected}.csv", mime="text/csv")

st.divider()
st.caption("ProcureIQ • Portfolio prototype • Synthetic data • Buyer approval required for all actions")
