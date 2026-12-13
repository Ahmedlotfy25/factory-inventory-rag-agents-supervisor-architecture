import os
import calendar
from datetime import date
from pathlib import Path
from langchain_core.tools import tool
from inventory_data import INVENTORY, SUPPLIERS, MONTHLY_USE

DATA_DIR = Path("data")


def _sku(sku: str) -> str:
    s = str(sku).strip().upper()
    return s if s.startswith("SKU-") else f"SKU-{s}"


def _today() -> date:
    v = os.environ.get("PROCUREMENT_TODAY")  # for testing: "2026-12-30"
    return date.fromisoformat(v) if v else date.today()


def _is_month_end() -> bool:
    t = _today()
    return t.day > calendar.monthrange(t.year, t.month)[1] - 3


def _history_lines():
    f = DATA_DIR / "purchase_history.md"
    if not f.exists():
        return []
    return [l[2:].strip() for l in f.read_text(encoding="utf-8").splitlines() if l.startswith("- ")]


def _ask(doc_type: str, question: str) -> str:
    from ollama_server import ensure_ollama
    ensure_ollama()
    from query import ENGINES
    return str(ENGINES[doc_type].query(question))


def _cover_days(sku: str) -> float:
    return INVENTORY[sku]["stock"] / (MONTHLY_USE[sku] / 30)


def _status(d: dict) -> str:
    if d["criticality"] == "critical" and d["stock"] <= d["buffer"]:
        return "URGENT"
    return "RESTOCK" if d["stock"] < d["min_level"] else "OK"


def _plan(sku: str):
    d = INVENTORY.get(sku)
    if not d:
        return None
    p = {"sku": sku, "d": d, "needs": d["stock"] < d["min_level"], "warnings": [], "actions": []}
    if not p["needs"]:
        return p

    urgent = d["criticality"] == "critical" and d["stock"] <= d["buffer"]
    p["urgent"] = urgent
    qty = (d["min_level"] - d["stock"]) + d["buffer"]
    base_qty = qty

    prim = d["primary_supplier"]
    prim_ot = SUPPLIERS[prim]["on_time_pct"]
    has_backup = bool(d["backup_supplier"])
    if urgent and has_backup:
        role, reason = "backup", "item is URGENT, backup supplier allowed"
    elif prim_ot < 80 and has_backup:
        role, reason = "backup", f"primary is below 80% on-time ({prim_ot}%)"
    else:
        role, reason = "primary", "primary supplier preferred"
    if role == "backup":
        sup, lead, unit = d["backup_supplier"], d["backup_lead_days"], d["backup_unit_cost"]
    else:
        sup, lead, unit = prim, d["primary_lead_days"], d["unit_cost"]

    if sup == "Nile Steel Parts" and qty % 5:
        qty = -(-qty // 5) * 5
        p["warnings"].append(f"quantity rounded up from {base_qty} to {qty} (Nile Steel Parts multiples of 5)")
    if sup == "Delta Seals Co.":
        p["warnings"].append("Delta Seals Co. is only 70% on time at month-end (delays 1-2 days)")
        if _is_month_end():
            lead += 2
            p["warnings"].append(f"today is month-end: lead time planned as {lead} days (+2)")
    if SUPPLIERS[sup]["on_time_pct"] < 80:
        p["warnings"].append(f"{sup} is below 80% on-time ({SUPPLIERS[sup]['on_time_pct']}%)"
                             + ("" if has_backup else " and there is no backup supplier"))

    total = qty * unit
    note = ""
    if sup == "Misr Fluids & Oils" and sku == "SKU-203" and qty >= 10:
        total *= 0.95
        note = " (5% Misr volume discount applied)"

    if total < 5000:
        approver = "Warehouse Supervisor"
    elif total <= 20000:
        approver = "Procurement Manager"
    else:
        approver = "Plant Manager"
    if total > 15000:
        quotes = "not required (urgent order)" if urgent else "at least 2 supplier quotations required"
    else:
        quotes = "not required (15,000 EGP or less)"

    premium = None
    if role == "backup":
        premium = (d["backup_unit_cost"] - d["unit_cost"]) / d["unit_cost"] * 100
        if urgent and premium > 10:
            approver += " + Procurement Manager (premium above 10% on urgent order)"
            p["warnings"].append(f"price premium {premium:.1f}% is above the 10% urgent limit")

    if urgent:
        p["actions"].append("Notify the Procurement Manager immediately.")
        if has_backup:
            p["actions"].append("Place an urgent order with the backup supplier.")
        else:
            p["actions"].append("No backup supplier: phone the primary supplier and request priority dispatch; "
                                "qualify a new backup supplier within 30 days.")
        p["actions"].append("Ask the primary supplier for a confirmed delivery date today.")
    elif d["criticality"] == "critical" and not has_backup:
        p["warnings"].append("critical item with no backup supplier")

    p.update(qty=qty, base_qty=base_qty, sup=sup, role=role, reason=reason, lead=lead, unit=unit,
             total=total, note=note, approver=approver, quotes=quotes, premium=premium)
    return p


def _format(p: dict) -> str:
    d = p["d"]
    head = f"{p['sku']} ({d['name']}) [{d['criticality']}]"
    if not p["needs"]:
        return f"{head}: no restock needed (stock {d['stock']} >= min {d['min_level']})."
    lines = [
        head,
        f"- Status: stock {d['stock']} < min {d['min_level']}, buffer {d['buffer']}, URGENT={p['urgent']}",
        f"- Quantity: ({d['min_level']} - {d['stock']}) + {d['buffer']} = {p['base_qty']}"
        + (f" -> order {p['qty']}" if p["qty"] != p["base_qty"] else ""),
        f"- Supplier: {p['sup']} ({p['role']}), reason: {p['reason']}",
        f"- Lead time: {p['lead']} days | Unit cost: {p['unit']} EGP"
        + (f" | Premium over primary: {p['premium']:.1f}%" if p["premium"] is not None else ""),
        f"- Total cost: {p['total']:,.0f} EGP{p['note']}",
        f"- Approver: {p['approver']}",
        f"- Quotations: {p['quotes']}",
    ]
    if p["actions"]:
        lines.append("- EMERGENCY ACTIONS: " + " ".join(p["actions"]))
    if p["warnings"]:
        lines.append("- WARNINGS: " + "; ".join(p["warnings"]))
    return "\n".join(lines)


# ---------- inventory_agent ----------
@tool(return_direct=True)
def check_stock(sku: str = "") -> str:
    """Check stock status. Leave sku empty to see ALL items (which need restock, which are urgent, days of cover).
    Pass a SKU (e.g. SKU-204) to see one item in detail."""
    if not str(sku).strip():
        rows, need = [], []
        for k, d in INVENTORY.items():
            st = _status(d)
            if st != "OK":
                need.append(k)
            rows.append(f"{k} ({d['name']}) [{d['criticality']}]: stock {d['stock']}, min {d['min_level']}, "
                        f"buffer {d['buffer']}, status {st}, cover {_cover_days(k):.0f} days")
        return "Items needing restock: " + ", ".join(need) + "\n" + "\n".join(rows)
    sku = _sku(sku)
    d = INVENTORY.get(sku)
    if not d:
        return f"Unknown SKU: {sku}"
    s = (f"{sku} ({d['name']}) [{d['criticality']}]: stock {d['stock']}, min {d['min_level']}, "
         f"buffer {d['buffer']}, unit cost {d['unit_cost']} EGP, status {_status(d)}, "
         f"cover {_cover_days(sku):.0f} days, primary supplier {d['primary_supplier']}")
    s += f", backup supplier {d['backup_supplier']}." if d["backup_supplier"] else ", no backup supplier."
    return s


# ---------- supplier_agent ----------
@tool(return_direct=True)
def compare_suppliers(sku: str) -> str:
    """Compare the primary and backup suppliers of one SKU: on-time rate, lead time, unit cost, price premium,
    past orders of this SKU, month-end warning and a recommended supplier. Call once with the SKU (e.g. SKU-204)."""
    sku = _sku(sku)
    d = INVENTORY.get(sku)
    if not d:
        return f"Unknown SKU: {sku}"
    month_end = _is_month_end()
    options = [("primary", d["primary_supplier"], d["primary_lead_days"], d["unit_cost"])]
    if d["backup_supplier"]:
        options.append(("backup", d["backup_supplier"], d["backup_lead_days"], d["backup_unit_cost"]))
    hist = _history_lines()

    out = [f"{sku} ({d['name']}) [{d['criticality']}] - supplier comparison"]
    rated = {}
    for role, name, lead, cost in options:
        on_time = SUPPLIERS[name]["on_time_pct"]
        notes, eff_lead = [], lead
        if on_time < 80:
            notes.append("BELOW 80% on-time threshold")
        if name == "Delta Seals Co.":
            notes.append("month-end: only 70% on time, delays of 1-2 days")
            if month_end:
                eff_lead = lead + 2
                notes.append(f"TODAY IS MONTH-END: plan {eff_lead} days instead of {lead}")
        rated[role] = on_time
        prem = ""
        if role == "backup":
            prem = f", premium {(cost - d['unit_cost']) / d['unit_cost'] * 100:.1f}% over primary"
        out.append(f"- {role.upper()}: {name} | on-time {on_time}% | lead {eff_lead} days | unit cost {cost} EGP{prem}"
                   + (f" | WARNINGS: {'; '.join(notes)}" if notes else ""))
        mine = [l for l in hist if sku in l and f"with {name}" in l]
        if mine:
            out += [f"    history: {l}" for l in mine]
        else:
            out.append(f"    history: no past order of {sku} with {name}")

    if len(options) == 1:
        out.append("- No backup supplier exists for this item.")
        if d["criticality"] == "critical":
            out.append("- Critical item without backup: contact the primary supplier by phone for priority "
                       "dispatch and qualify a new backup supplier within 30 days.")
        if rated["primary"] < 80:
            out.append("- WARNING: primary supplier is below 80% on-time and there is no alternative.")
        out.append(f"RECOMMENDATION: {options[0][1]} (only supplier).")
    else:
        urgent = d["criticality"] == "critical" and d["stock"] <= d["buffer"]
        pct = (d["backup_unit_cost"] - d["unit_cost"]) / d["unit_cost"] * 100
        if urgent:
            extra = "" if pct <= 10 else " (premium above 10%: Procurement Manager approval needed)"
            rec = f"{options[1][1]} (item is URGENT, backup allowed){extra}"
        elif rated["primary"] < 80:
            rec = f"{options[1][1]} (primary is below 80% on-time)"
        else:
            rec = f"{options[0][1]} (primary preferred, on-time is 80% or more)"
        out.append(f"RECOMMENDATION: {rec}.")
    return "\n".join(out)


# ---------- order_agent ----------
@tool(return_direct=True)
def plan_order(sku: str) -> str:
    """Full purchase plan for ONE SKU (e.g. SKU-202): urgency, order quantity, chosen supplier, lead time,
    total cost, approver, quotations, emergency actions and warnings."""
    p = _plan(_sku(sku))
    return f"Unknown SKU: {_sku(sku)}" if p is None else _format(p)


@tool(return_direct=True)
def plan_all_orders() -> str:
    """Full purchase plan for ALL items that need restock (urgent first), with the grand total. No arguments."""
    plans = [p for p in (_plan(k) for k in INVENTORY) if p["needs"]]
    if not plans:
        return "No item needs restock."
    plans.sort(key=lambda p: (not p["urgent"], p["d"]["criticality"] != "critical", p["sku"]))
    grand = sum(p["total"] for p in plans)
    return f"{len(plans)} items need restock.\n\n" + "\n\n".join(_format(p) for p in plans) + f"\n\nGRAND TOTAL: {grand:,.0f} EGP"


# ---------- assistant_agent ----------
@tool(return_direct=True)
def draft_po_email(sku: str) -> str:
    """Write the purchase email to the supplier for ONE SKU (e.g. SKU-202). Quantity, supplier and cost are computed automatically."""
    sku = _sku(sku)
    p = _plan(sku)
    if p is None:
        return f"Unknown SKU: {sku}"
    if not p["needs"]:
        return f"{sku} does not need restocking, so no email is needed."
    d, sup = p["d"], p["sup"]
    urgent_line = "URGENT: this is a critical item at or below its safety buffer. Please prioritize.\n\n" if p["urgent"] else ""
    return (f"To: {SUPPLIERS[sup]['email']}\n"
            f"Subject: {'URGENT ' if p['urgent'] else ''}Purchase Order Request - {sku}\n\n"
            f"Dear {sup} team,\n\n{urgent_line}"
            f"Please supply the following item:\n"
            f"- SKU: {sku}\n- Item: {d['name']}\n- Quantity: {p['qty']}\n"
            f"- Estimated total cost: {p['total']:,.0f} EGP\n\n"
            f"Kindly confirm the delivery date at your earliest convenience.\n\n"
            f"Best regards,\nProcurement Department")


@tool(return_direct=True)
def search_policy_docs(question: str) -> str:
    """Answer a general question from the purchasing policy or the emergency procedures documents
    (approval limits, quotations, urgent orders, what to do when a critical item hits its buffer or zero stock)."""
    q = question.lower()
    words = ["emergency", "buffer", "zero", "halt", "borrow", "stockout", "out of stock", "no backup"]
    return _ask("emergency" if any(w in q for w in words) else "policy", question)
