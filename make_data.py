from pathlib import Path
from inventory_data import INVENTORY, SUPPLIERS

Path("data").mkdir(exist_ok=True)

lines = ["# Factory Inventory, Spare Parts, and Suppliers Guide", "",
         "## 1. Inventory Items, Stock Levels, and Costs"]
for sku, d in INVENTORY.items():
    s = (f"- Item {sku} ({d['name']}): Current stock is {d['stock']} units. "
         f"Minimum reorder level is {d['min_level']} units. Unit cost is {d['unit_cost']} EGP. "
         f"Safety buffer is {d['buffer']} units. Primary supplier is {d['primary_supplier']} "
         f"(lead time: {d['primary_lead_days']} days).")
    if d["backup_supplier"]:
        s += (f" Backup supplier is {d['backup_supplier']} (lead time: {d['backup_lead_days']} days, "
              f"unit cost {d['backup_unit_cost']} EGP).")
    lines.append(s)
e = {k: v["email"] for k, v in SUPPLIERS.items()}
lines += ["", "## 2. Suppliers Directory and Notes",
    f"- Nile Steel Parts: Contact email {e['Nile Steel Parts']}. Standard delivery in 4 to 5 days; prefers orders in multiples of 5 units or meters.",
    f"- Delta Seals Co.: Contact email {e['Delta Seals Co.']}. May delay by 1 to 2 days during end-of-month dispatch peaks.",
    f"- Cairo Industrial Supply: Contact email {e['Cairo Industrial Supply']}. Fast local supplier for urgent backup replenishment.",
    f"- Misr Fluids & Oils: Contact email {e['Misr Fluids & Oils']}. Reliable 3-day delivery; volume discount applies when ordering 10 or more drums.",
    f"- Automation Hub: Contact email {e['Automation Hub']}. Longer lead time on electrical sensors; place reorder early when stock approaches threshold.",
    "", "## 3. Replenishment and Purchase Draft Policy",
    "- An item needs restocking when current stock is below the minimum reorder level.",
    "- Recommended order quantity to reach a safe level is: (minimum_reorder_level - current_stock) + safety_buffer.",
    "- Estimated order cost is: recommended_order_quantity * unit_cost.",
    "- Whenever a supplier email draft is prepared, include the item SKU, item name, supplier name and email, order quantity, and estimated total cost.",
    ""]
Path("data/inventory_supply.md").write_text("\n".join(lines), encoding="utf-8")

details = {
    "SKU-201": (40, "normal", "Pipeline Assembly Line", "quarterly pipeline inspection"),
    "SKU-202": (12, "critical", "Hydraulic Press H1 and H2", "monthly seal replacement"),
    "SKU-203": (8, "normal", "CNC Lathes L1 to L4", "coolant change every 3 weeks"),
    "SKU-204": (10, "critical", "Conveyor Line C1 and Packaging Unit P2", "sensor check every 2 months"),
    "SKU-205": (30, "normal", "Conveyor Line C1", "belt inspection every 6 months"),
    "SKU-206": (14, "normal", "Motor Bank M1 to M6", "bearing lubrication monthly"),
    "SKU-207": (6, "critical", "Hydraulic Press H1 and H2", "filter change every 6 weeks"),
    "SKU-208": (9, "critical", "Robotic Welding Cell W1", "calibration every 2 months"),
    "SKU-209": (15, "normal", "Motor Bank M1 to M6 and Conveyor Line C1", "greasing every 2 weeks"),
    "SKU-210": (25, "normal", "Cooling Water Circuit", "annual pipe inspection"),
}
lines = ["# Item Operational Details\n"]
for sku, (usage, crit, machines, maint) in details.items():
    name = INVENTORY[sku]["name"]
    assert INVENTORY[sku]["criticality"] == crit, f"criticality mismatch for {sku}"
    lines += [f"## {sku} - {name}",
              f"- Monthly consumption of {sku} ({name}) is about {usage} units.",
              f"- Criticality of {sku} ({name}) is {crit}.",
              f"- {sku} ({name}) is used by: {machines}.",
              f"- Maintenance schedule for {sku} ({name}): {maint}."]
    if crit == "critical":
        lines.append(f"- A stockout of {sku} ({name}) can stop production, so it must never fall below its safety buffer.")
    lines.append("")
Path("data/item_details.md").write_text("\n".join(lines), encoding="utf-8")

Path("data/purchasing_policy.md").write_text("""# Purchasing Policy

## Approval Limits
- Purchase orders below 5,000 EGP are approved by the Warehouse Supervisor.
- Purchase orders from 5,000 EGP up to 20,000 EGP are approved by the Procurement Manager.
- Purchase orders above 20,000 EGP are approved by the Plant Manager.

## Quotations
- A purchase order above 15,000 EGP requires at least two supplier quotations, unless the order is urgent.

## Urgent Orders
- An order is urgent when a critical item is at or below its safety buffer.
- For urgent orders of critical items, the backup supplier may be used even if its unit cost is higher.
- A price premium of up to 10 percent over the primary supplier price is allowed for urgent orders without extra approval.
- A price premium above 10 percent for an urgent order requires Procurement Manager approval.

## Supplier Selection Rules
- For normal items, the primary supplier is preferred unless its on-time delivery rate is below 80 percent.
- At month end (last 3 days of the month), Delta Seals Co. orders should be planned with 2 extra days of lead time.
- Nile Steel Parts orders must be placed in multiples of 5 units or meters, so quantities are rounded up.
- Misr Fluids & Oils gives a 5 percent volume discount when ordering 10 or more drums.
""", encoding="utf-8")

Path("data/supplier_performance.md").write_text("""# Supplier Performance Report (last 6 months)

## Nile Steel Parts
- Nile Steel Parts delivered 92 percent of orders on time.
- Nile Steel Parts average delay is 1 day when late.
- Nile Steel Parts had no quality complaints in the last 6 months.

## Delta Seals Co.
- Delta Seals Co. delivered 85 percent of orders on time overall.
- Delta Seals Co. delivered only 70 percent of month-end orders on time, with delays of 1 to 2 days.
- Delta Seals Co. had a 2 percent quality rejection rate.

## Cairo Industrial Supply
- Cairo Industrial Supply delivered 95 percent of orders on time, usually within 2 days.
- Cairo Industrial Supply had a 6 percent quality rejection rate, the highest among suppliers.
- Cairo Industrial Supply prices are about 6 to 8 percent higher than primary suppliers.

## Misr Fluids & Oils
- Misr Fluids & Oils delivered 97 percent of orders on time.
- Misr Fluids & Oils had no quality complaints in the last 6 months.

## Automation Hub
- Automation Hub delivered only 70 percent of sensor orders on time.
- Automation Hub average delay on electrical sensors is 2 days.
- Automation Hub had a 3 percent quality rejection rate on limit switches.
""", encoding="utf-8")

Path("data/emergency_procedures.md").write_text("""# Emergency Procedures for Critical Items

## When a critical item reaches its safety buffer
- Notify the Procurement Manager immediately when a critical item reaches its safety buffer.
- Place an urgent order with the backup supplier if one exists for that item.
- Ask the primary supplier for a confirmed delivery date in the same day.

## When a critical item reaches zero stock
- Notify the Production Manager and the Plant Manager when a critical item reaches zero stock.
- Halt the affected machine only if no delivery can arrive within 24 hours.
- Borrow the part from an idle machine when the item is a Limit Switch IP67 or a Proximity Sensor M18.

## When no backup supplier exists
- If a critical item has no backup supplier, contact the primary supplier by phone and request priority dispatch.
- Procurement should then qualify a new backup supplier within 30 days.
""", encoding="utf-8")

history = [
    ("2026-06-10", "SKU-204", 20, "Automation Hub", 6, 8),
    ("2026-07-02", "SKU-202", 15, "Delta Seals Co.", 5, 5),
    ("2026-07-29", "SKU-202", 12, "Delta Seals Co.", 5, 7),
    ("2026-08-05", "SKU-201", 60, "Nile Steel Parts", 4, 4),
    ("2026-08-18", "SKU-208", 10, "Automation Hub", 6, 9),
    ("2026-09-03", "SKU-203", 12, "Misr Fluids & Oils", 3, 3),
    ("2026-09-14", "SKU-207", 10, "Cairo Industrial Supply", 2, 2),
    ("2026-09-29", "SKU-206", 20, "Delta Seals Co.", 5, 7),
    ("2026-10-08", "SKU-210", 45, "Nile Steel Parts", 4, 5),
    ("2026-10-21", "SKU-204", 15, "Delta Seals Co.", 4, 4),
]
lines = ["# Purchase History\n"]
for date, sku, qty, sup, promised, actual in history:
    status = "on time" if actual <= promised else f"late by {actual - promised} days"
    lines.append(f"- On {date}, an order of {qty} units of {sku} ({INVENTORY[sku]['name']}) was placed with {sup}. "
                 f"Promised delivery was {promised} days and actual delivery took {actual} days ({status}).")
Path("data/purchase_history.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("Data files:", sorted(p.name for p in Path("data").glob("*.md")))
