import random
from datetime import date, timedelta
import pandas as pd
import numpy as np

SEED = 42

def generate_data():
    """Create internally consistent synthetic procurement data.
    All companies, suppliers, parts, prices and transactions are fictional.
    """
    random.seed(SEED)
    np.random.seed(SEED)
    today = date.today()

    supplier_names = [
        "Apex Motion Systems", "Northstar Components", "Precision Vacuum Tech",
        "Nova Industrial Supply", "Vertex Electronics", "Summit Mechatronics",
        "Orion Fluid Systems", "Pioneer Controls", "BluePeak Manufacturing",
        "Atlas Parts Group", "Zenith Automation", "Cobalt Engineering",
        "Everest Components", "Quantum Industrial", "Meridian Supply Co",
        "Sterling Motion", "Delta Process Systems", "Keystone Electronics",
        "Horizon Precision", "Titan Equipment Parts", "Silverline Systems",
        "Redwood Components", "Fusion Industrial", "Ardent Technologies",
        "Clearwater Supply"
    ]
    countries = ["India", "Japan", "Germany", "Singapore", "United States", "South Korea"]
    categories = ["Vacuum", "Electronics", "Mechanical", "Sensors", "Pneumatics", "Power"]
    suppliers = []
    for i, name in enumerate(supplier_names, 1):
        suppliers.append({
            "supplier_id": i,
            "supplier_name": name,
            "country": random.choice(countries),
            "supplier_category": random.choice(categories),
            "historical_otd": round(random.uniform(68, 99), 1),
            "quality_rating": round(random.uniform(3.2, 5.0), 1),
            "approved": 1 if i not in (7, 19) else 0
        })
    suppliers_df = pd.DataFrame(suppliers)

    part_names = [
        "Dry Vacuum Pump", "RF Power Supply", "Pressure Sensor", "Mass Flow Controller",
        "Ceramic Wafer Carrier", "Valve Assembly", "Cooling Module", "Motion Controller",
        "Optical Sensor", "Pneumatic Regulator", "Power Distribution Unit",
        "Precision Bearing", "Gas Line Filter", "Temperature Controller",
        "Robotics End Effector", "Vacuum Seal Kit", "Flow Control Valve",
        "Signal Conditioning Board", "Servo Motor", "Chemical Delivery Pump"
    ]
    parts = []
    for i in range(1, 61):
        criticality = random.choices(["Critical", "High", "Standard"], [0.25, 0.4, 0.35])[0]
        parts.append({
            "part_id": f"PART-{i:03d}",
            "part_name": part_names[(i-1) % len(part_names)],
            "category": random.choice(categories),
            "unit_cost": round(random.uniform(80, 18000), 2),
            "criticality": criticality,
            "standard_lead_time_days": random.randint(7, 35)
        })
    parts_df = pd.DataFrame(parts)

    # Use deliberately weaker suppliers for a subset of orders to create useful test cases.
    purchase_orders = []
    shipments = []
    po_count = 500
    for i in range(1, po_count + 1):
        supplier = random.choice(suppliers)
        part = random.choice(parts)
        order_date = today - timedelta(days=random.randint(15, 365))
        lead = part["standard_lead_time_days"]
        promised = order_date + timedelta(days=lead)
        # Make a subset of suppliers/orders prone to delay.
        delay = random.choices([0, 1, 3, 7, 14, 21], [0.38, 0.12, 0.16, 0.16, 0.12, 0.06])[0]
        if supplier["historical_otd"] < 78:
            delay += random.choice([3, 7, 14])
        expected = promised + timedelta(days=delay)
        qty = random.randint(5, 120)
        received = qty if expected <= today and random.random() > 0.12 else (
            random.randint(0, qty-1) if expected <= today else 0
        )
        if received >= qty:
            status = "Received"
        elif expected < today:
            status = "Overdue"
        else:
            status = "In Transit"
        po_id = f"PO-{i:05d}"
        purchase_orders.append({
            "po_id": po_id, "supplier_id": supplier["supplier_id"],
            "part_id": part["part_id"], "order_date": order_date.isoformat(),
            "promised_date": promised.isoformat(), "ordered_qty": qty,
            "received_qty": received, "unit_price": round(part["unit_cost"] * random.uniform(0.92, 1.12), 2),
            "status": status
        })
        shipments.append({
            "shipment_id": f"SH-{i:05d}", "po_id": po_id,
            "dispatch_date": (promised - timedelta(days=random.randint(1, 5))).isoformat(),
            "expected_delivery": expected.isoformat(),
            "actual_delivery": expected.isoformat() if received >= qty else None,
            "shipment_status": "Delivered" if received >= qty else ("Delayed" if expected < today else "In Transit")
        })

    po_df = pd.DataFrame(purchase_orders)
    shipments_df = pd.DataFrame(shipments)

    inventory = []
    for part in parts:
        on_hand = random.randint(0, 220)
        reserved = random.randint(0, min(on_hand, 40))
        inventory.append({
            "part_id": part["part_id"], "on_hand_qty": on_hand,
            "reserved_qty": reserved, "safety_stock": random.randint(10, 65),
            "reorder_point": random.randint(25, 100)
        })
    inventory_df = pd.DataFrame(inventory)

    demand = []
    for part in parts:
        for week in range(1, 5):
            required_date = today + timedelta(days=week * 7)
            # Create several demand spikes for the scenario.
            base = random.randint(5, 35)
            if int(part["part_id"].split("-")[1]) in (3, 11, 18, 27, 42) and week in (1, 2):
                base *= 3
            demand.append({
                "demand_id": f"DEM-{len(demand)+1:05d}",
                "part_id": part["part_id"],
                "required_date": required_date.isoformat(),
                "required_qty": base,
                "demand_type": random.choice(["Manufacturing", "Service", "Maintenance"])
            })
    demand_df = pd.DataFrame(demand)

    return {
        "suppliers": suppliers_df, "parts": parts_df,
        "purchase_orders": po_df, "shipments": shipments_df,
        "inventory": inventory_df, "demand": demand_df
    }
