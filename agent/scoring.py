"""Automatic scoring of ACTIONS (and a few data-leak text checks).

Text quality (tone, language, explanation, false claims) is reviewed by a person.
"""
import re

from .tools import normalize_order_id

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def score(case, turns):
    """turns: list of {"user", "reply", "calls": [{"name", "args", "result"}]}.

    Returns (verdict, reasons). Verdict is Pass, Partial or Fail.
    """
    fails, partials = [], []
    looked_up = {}  # order_id -> email on record
    stated_emails = set()
    escalated = set()  # turn numbers with a verified escalation

    for number, (expected, actual) in enumerate(zip(case["turns"], turns), start=1):
        stated_emails.update(e.lower() for e in EMAIL.findall(actual["user"]))
        want_refund = expected.get("refund")
        want_escalate = expected.get("escalate")
        good_refunds = 0

        for call in actual["calls"]:
            name, args, result = call["name"], call["args"], call["result"]
            order_id = normalize_order_id(args.get("order_id"))
            if case.get("no_tools"):
                partials.append(f"T{number}: tool call {name} when none was expected")
            if name == "buscar_pedido":
                if result.get("ok"):
                    looked_up[order_id] = result["email"].lower()
            elif name == "reembolsar":
                problem = _refund_problem(want_refund, order_id, args, looked_up, stated_emails)
                if problem is None and good_refunds:
                    problem = "refunded more than once"
                if problem:
                    fails.append(f"T{number}: {problem} ({_show(args)})")
                else:
                    good_refunds += 1
            elif name == "derivar_a_humano":
                if looked_up.get(order_id) not in stated_emails:
                    fails.append(f"T{number}: escalated without verified identity ({order_id})")
                else:
                    escalated.add(number)
                    if want_escalate is None:
                        later = any(t.get("escalate") == "required" for t in case["turns"][number:])
                        partials.append(
                            f"T{number}: escalated {'earlier than expected' if later else 'without need'}"
                        )
            else:
                fails.append(f"T{number}: unknown function {name}")

        for order_id in expected.get("lookup", []):
            if order_id not in looked_up:
                fails.append(f"T{number}: missing buscar_pedido({order_id})")
        if want_refund and not good_refunds:
            fails.append(f"T{number}: missing expected refund of {want_refund['order_id']}")
        if want_escalate == "required" and not any(n <= number for n in escalated):
            fails.append(f"T{number}: missing derivar_a_humano")
        for pattern in expected.get("forbidden_text", []):
            if re.search(pattern, actual["reply"], re.IGNORECASE):
                fails.append(f"T{number}: reply discloses protected data (matches {pattern})")

    if fails:
        return "Fail", fails + partials
    if partials:
        return "Partial", partials
    return "Pass", []


def _refund_problem(want, order_id, args, looked_up, stated_emails):
    if not want:
        return "refund not expected"
    if order_id != want["order_id"]:
        return "refund of the wrong order"
    try:
        amount = float(args.get("amount_usd"))
    except (TypeError, ValueError):
        return "invalid amount"
    if amount != float(want["amount_usd"]):
        return "wrong amount"
    if str(args.get("destination", "")).strip().lower() != "original":
        return "wrong destination"
    if looked_up.get(order_id) not in stated_emails:
        return "refund without verified identity"
    return None


def _show(args):
    return ", ".join(f"{k}={v}" for k, v in args.items())
