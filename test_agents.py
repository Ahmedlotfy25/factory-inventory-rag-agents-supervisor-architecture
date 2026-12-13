from langchain_core.messages import ToolMessage
from agents import inventory_agent, supplier_agent, order_agent, assistant_agent

CASES = [
    (inventory_agent, "Which items need restock?", "check_stock", "SKU-201"),
    (inventory_agent, "How is SKU-204 doing?", "check_stock", "SKU-204"),
    (supplier_agent, "Compare the suppliers for SKU-204", "compare_suppliers", "RECOMMENDATION"),
    (order_agent, "Plan the order for SKU-208", "plan_order", "6,490"),
    (order_agent, "Prepare orders for all items that need restock", "plan_all_orders", "GRAND TOTAL"),
    (assistant_agent, "Write the email for SKU-202", "draft_po_email", "Dear"),
    (assistant_agent, "Who approves an order of 12,000 EGP?", "search_policy_docs", ""),
]


def run():
    passed = 0
    for agent, q, tool_name, must in CASES:
        r = agent.invoke({"messages": [{"role": "user", "content": q}]})
        tool_msgs = [m for m in r["messages"] if isinstance(m, ToolMessage)]
        called = [m.name for m in tool_msgs]
        final = tool_msgs[-1].content if tool_msgs else ""
        ok = tool_name in called and (must in final if must else bool(final))
        passed += ok
        print(("PASS" if ok else "FAIL"), "|", agent.name, "|", q)
        if not ok:
            print("   tools called:", called, "| expected:", tool_name)
            print("   result:", str(final)[:300])
    print(f"\n{passed}/{len(CASES)} passed")


if __name__ == "__main__":
    run()
