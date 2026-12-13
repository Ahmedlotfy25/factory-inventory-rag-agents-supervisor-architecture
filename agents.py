from langchain.agents import create_agent
from local_llm import llm as model
from tools import (
    check_stock, compare_suppliers, plan_order, plan_all_orders,
    draft_po_email, search_policy_docs,
)

RULES = """Always reply in English.
Rely strictly on your tools for data, numbers, supplier names, and emails.
Never invent SKUs, suppliers, prices, quantities, or currencies (only EGP).
Do not add conversational filler or internal instructions.
"""

inventory_agent = create_agent(
    model,
    tools=[check_stock],
    name="inventory_agent",
    system_prompt=RULES + """
Tool: check_stock, item_status
- Stock or restock list: call check_stock.
- Status or urgency of a specific SKU: call item_status with that SKU.
""",
)

supplier_agent = create_agent(
    model,
    tools=[compare_suppliers],
    name="supplier_agent",
    system_prompt=RULES + """
Tool: compare_suppliers
- Supplier comparison for ONE SKU: call compare_suppliers with that SKU.
""",
)

order_agent = create_agent(
    model,
    tools=[plan_order],
    name="order_agent",
    system_prompt=RULES + """
Tool: plan_order
- Plan an order, quantity, or cost for a specific SKU: call plan_order with that SKU.
""",
)

assistant_agent = create_agent(
    model,
    tools=[draft_po_email, search_policy_docs],
    name="assistant_agent",
    system_prompt=RULES + """
Tools: draft_po_email, search_policy_docs
- Draft an email for a specific SKU: call draft_po_email with that SKU.
- Policy, approval limits, quotations, or emergency procedures: call search_policy_docs with the user's question.
""",
)

SUB_AGENTS = [inventory_agent, supplier_agent, order_agent, assistant_agent]
