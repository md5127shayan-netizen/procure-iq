# ProcureIQ — Procurement Intelligence MVP

**Portfolio prototype:** Semiconductor spare-parts procurement and supply-continuity intelligence.

ProcureIQ combines procurement analytics with a coordinated four-agent investigation workflow:
1. Shortage Detection Agent
2. Supplier Intelligence Agent
3. Procurement Action Planner
4. Buyer Assistant

## Important transparency note

This is an independent portfolio prototype inspired by publicly described procurement and supply-chain challenges in semiconductor equipment and services. All supplier names, purchase orders, component records, quantities, prices, delivery histories and dashboard metrics are synthetic. This is not an Applied Materials product, internal system, or representation of its actual supplier network or operations.

## Features

- Synthetic dataset generation for suppliers, parts, purchase orders, shipments, inventory and demand.
- SQLite relational database with foreign keys.
- SQL-based procurement KPIs and supplier performance.
- Projected inventory and shortage-risk analysis.
- Excess inventory candidate analysis.
- Streamlit dashboard with five navigation areas.
- LangGraph StateGraph orchestration for a four-agent procurement investigation.
- Optional Gemini-generated narrative; deterministic workflow works without an API key.
- SQL examples and a basic analytics test.

## Run on macOS (including Apple Silicon)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Alternatively, double-click `run_mac.command` (you may need to allow it in macOS security settings).

Open the local URL printed by Streamlit, usually `http://localhost:8501`.

## Optional Gemini setup

1. Copy `.env.example` to `.env`.
2. Add your Gemini API key to `GEMINI_API_KEY`.
3. Restart Streamlit.

The app runs without an API key. Without one, the buyer assistant uses deterministic summaries and rules-based action recommendations. With one, Gemini improves the narrative using the structured agent findings. The database calculations remain deterministic.

## Regenerate synthetic data

Use the **Regenerate demo data** button in the sidebar. This recreates the SQLite database from the seeded generator. The data is reproducible for a given generation date, with date-relative order and demand dates.

## Data model

- `suppliers`: supplier master and illustrative historical indicators.
- `parts`: component master, unit cost, criticality and standard lead time.
- `purchase_orders`: ordered/received quantities, dates and prices.
- `shipments`: dispatch and delivery milestones.
- `inventory`: on-hand, reserved and safety stock.
- `demand`: dated requirements for the next four weeks.

## Metric definitions and assumptions

- **OTD:** Fully received orders delivered on or before the promised date divided by fully received orders with recorded actual delivery dates.
- **Available quantity:** On-hand quantity less reserved quantity, floored at zero.
- **Projected balance:** Available quantity plus open PO quantity minus aggregated demand over the next 30 days.
- **Shortage vs safety stock:** Safety stock less projected balance, floored at zero.
- **Shortage vs zero:** Negative projected balance expressed as a positive quantity.

The MVP's projected balance aggregates all open PO quantities and next-30-day demand. It does not fully time-phase every receipt against each demand date, and it does not model partial shipment schedules, supplier capacity constraints, approved-source qualification evidence, or multi-echelon inventory transfers. These are deliberate scope limits; do not use this prototype for real purchasing decisions.

## Project structure

```text
ProcureIQ/
├── app.py
├── procureiq/
│   ├── config.py
│   ├── data_generator.py
│   ├── database.py
│   ├── analytics.py
│   └── agents.py
├── tests/
│   └── test_analytics.py
├── sql_examples.sql
├── requirements.txt
├── .env.example
└── README.md
```

## GitHub

Repository: https://github.com/md5127shayan-netizen/procure-iq

Do not commit `.env`, API keys, database files or virtual environments.

## Interview demo flow (3–5 minutes)

1. Show procurement overview and explain OTD / overdue PO KPIs.
2. Open Supplier Intelligence and identify a weak supplier.
3. Open Inventory & Shortages and filter critical/high-risk parts.
4. Run the four-agent workflow and explain the evidence passed between agents.
5. Show a recommended action and explain why a buyer must approve it.

## Next improvements

- Time-phased inventory projections by requirement date.
- Power BI report connected to exported CSV or PostgreSQL.
- Unit tests for metric calculations and edge cases.
- Scenario controls to inject a specific supplier delay or demand spike.
- Conditional routing and parallel agent execution for more advanced investigation workflows.
- Agent audit log and recommendation confidence / evidence references.
