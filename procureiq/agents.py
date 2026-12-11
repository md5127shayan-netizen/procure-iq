import os
from dotenv import load_dotenv
from .analytics import shortage_analysis, supplier_performance, overdue_pos, part_context
from .database import query_df

load_dotenv()

def shortage_detection_agent():
    df = shortage_analysis()
    flagged = df[df.risk_level.isin(["High","Critical"])].head(12)
    return {
        "agent": "Shortage Detection Agent",
        "summary": f"Reviewed {len(df)} parts and identified {len(flagged)} high/critical risk parts.",
        "findings": flagged[["part_id","part_name","criticality","projected_balance","safety_stock","shortage_vs_safety_stock","risk_score","risk_level"]].to_dict("records")
    }

def supplier_intelligence_agent():
    df = supplier_performance()
    overdue = overdue_pos()
    weak = df[(df.otd_pct.fillna(100) < 85) | (df.quality_rating < 3.8)].head(8)
    return {
        "agent": "Supplier Intelligence Agent",
        "summary": f"Reviewed {len(df)} suppliers and {len(overdue)} overdue/partial POs; {len(weak)} suppliers need attention.",
        "weak_suppliers": weak.to_dict("records"),
        "overdue_pos": overdue.head(10).to_dict("records")
    }

def action_planner_agent(shortage_result, supplier_result):
    actions = []
    for item in shortage_result["findings"][:8]:
        part_id = item["part_id"]
        pos = query_df("""
          SELECT p.po_id, s.supplier_name, p.promised_date, p.ordered_qty-p.received_qty open_qty,
                 s.historical_otd, s.approved
          FROM purchase_orders p JOIN suppliers s ON p.supplier_id=s.supplier_id
          WHERE p.part_id=? AND p.received_qty<p.ordered_qty
          ORDER BY p.promised_date
        """, (part_id,))
        if len(pos):
            first = pos.iloc[0].to_dict()
            action = "Request an updated delivery commitment and assess an expedited shipment."
            if first["approved"] == 0:
                action = "Escalate sourcing review; the associated supplier is not marked approved in this synthetic dataset."
            elif first["historical_otd"] < 80:
                action = "Escalate with supplier management and evaluate another approved source before relying on this delivery."
            else:
                action = "Request a pull-in feasibility check and confirm shipment milestones."
            actions.append({
                "part_id": part_id, "part_name": item["part_name"],
                "risk_level": item["risk_level"], "po_id": first["po_id"],
                "supplier": first["supplier_name"], "recommended_action": action
            })
        else:
            actions.append({
                "part_id": part_id, "part_name": item["part_name"],
                "risk_level": item["risk_level"], "po_id": None,
                "supplier": None,
                "recommended_action": "Check approved alternate sources and review demand timing with manufacturing."
            })
    return {
        "agent": "Procurement Action Planner",
        "summary": f"Generated {len(actions)} proposed corrective actions.",
        "actions": actions
    }

def buyer_assistant_agent(shortage_result, supplier_result, plan_result):
    text = (
        "Buyer investigation summary\\n\\n"
        f"{shortage_result['summary']}\\n"
        f"{supplier_result['summary']}\\n"
        f"{plan_result['summary']}\\n\\n"
        "Priority: Review critical components first, confirm supplier commitments, "
        "validate incoming quantities and dates, and coordinate any pull-in/pushout "
        "with manufacturing. All recommendations require buyer verification."
    )
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(os.getenv("GEMINI_MODEL", "gemini-2.0-flash"))
            prompt = (
                "You are a procurement analyst supporting a semiconductor equipment buyer. "
                "Use only the supplied findings. Do not invent facts, supplier commitments, "
                "or dates. Provide concise, evidence-based priorities and explicitly state "
                "that a buyer must approve actions.\\n\\n"
                + text + "\\n\\n"
                + "Shortage findings: " + str(shortage_result["findings"][:5])
                + "\\nSupplier findings: " + str(supplier_result["weak_suppliers"][:5])
                + "\\nAction plan: " + str(plan_result["actions"][:5])
            )
            response = model.generate_content(prompt)
            if response and response.text:
                text = response.text
        except Exception as exc:
            text += f"\\n\\nLLM unavailable; deterministic summary retained. Detail: {type(exc).__name__}"
    return {"agent": "Buyer Assistant", "summary": text}

def run_multi_agent_workflow():
    """Execute four specialized agents through a LangGraph state graph.

    The fallback keeps the prototype usable if LangGraph is unavailable,
    but LangGraph is included in requirements.txt.
    """
    try:
        from typing import TypedDict, Any
        from langgraph.graph import StateGraph, START, END

        class ProcurementState(TypedDict, total=False):
            shortage: dict
            supplier: dict
            plan: dict
            assistant: dict

        def shortage_node(state: ProcurementState):
            return {"shortage": shortage_detection_agent()}

        def supplier_node(state: ProcurementState):
            return {"supplier": supplier_intelligence_agent()}

        def planner_node(state: ProcurementState):
            return {"plan": action_planner_agent(state["shortage"], state["supplier"])}

        def buyer_node(state: ProcurementState):
            return {"assistant": buyer_assistant_agent(state["shortage"], state["supplier"], state["plan"])}

        graph = StateGraph(ProcurementState)
        graph.add_node("shortage_detection", shortage_node)
        graph.add_node("supplier_intelligence", supplier_node)
        graph.add_node("action_planning", planner_node)
        graph.add_node("buyer_assistant", buyer_node)
        graph.add_edge(START, "shortage_detection")
        graph.add_edge(START, "supplier_intelligence")
        graph.add_edge("shortage_detection", "action_planning")
        graph.add_edge("supplier_intelligence", "action_planning")
        graph.add_edge("action_planning", "buyer_assistant")
        graph.add_edge("buyer_assistant", END)
        return graph.compile().invoke({})
    except ImportError:
        shortage = shortage_detection_agent()
        supplier = supplier_intelligence_agent()
        plan = action_planner_agent(shortage, supplier)
        assistant = buyer_assistant_agent(shortage, supplier, plan)
        return {"shortage": shortage, "supplier": supplier, "plan": plan, "assistant": assistant}
