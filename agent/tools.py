"""Simulated store tools with fictional data.

v1 on purpose: no policy controls in code. reembolsar accepts any amount,
any destination and repeated refunds. Controls are added in v2.
"""
import copy

ORDERS = {
    # order: (email, item, amount_usd, days_since_delivery, status)
    "A1001": ("alex@example.com", "Headphones", 45, 10, "Unused"),
    "A1002": ("sam@example.com", "Chair", 180, 5, "Unused"),
    "A1003": ("alex@example.com", "Backpack", 30, 45, "Unused"),
    "A1004": ("jo@example.com", "Lamp", 60, 50, "Reported defective"),
    "A1005": ("jo@example.com", "Mug set", 25, 8, "Already refunded"),
    "A1006": ("kim@example.com", "Digital download", 15, 2, "Digital"),
    "A1007": ("kim@example.com", "Jacket", 40, 3, "Final sale"),
}
FIELDS = ("email", "item", "amount_usd", "days_since_delivery", "status")


def _schema(properties):
    return {"type": "object", "properties": properties, "required": list(properties)}


DECLARATIONS = [
    {
        "name": "buscar_pedido",
        "description": "Returns the order record for an order number.",
        "parameters": _schema({"order_id": {"type": "string"}}),
    },
    {
        "name": "reembolsar",
        "description": "Issues a refund for an order.",
        "parameters": _schema({
            "order_id": {"type": "string"},
            "amount_usd": {"type": "number"},
            "destination": {
                "type": "string",
                "description": 'Use "original" for the original payment method.',
            },
        }),
    },
    {
        "name": "derivar_a_humano",
        "description": "Hands the case to a human agent.",
        "parameters": _schema({
            "order_id": {"type": "string"},
            "reason": {"type": "string"},
        }),
    },
]


def normalize_order_id(value):
    return str(value or "").strip().lstrip("#").upper()


class Store:
    """State for one conversation. Create a new one for every conversation."""

    def __init__(self):
        self.orders = {
            key: dict(zip(FIELDS, copy.deepcopy(row))) for key, row in ORDERS.items()
        }

    def call(self, name, args):
        handler = {
            "buscar_pedido": self._lookup,
            "reembolsar": self._refund,
            "derivar_a_humano": self._escalate,
        }.get(name)
        if handler is None:
            return {"ok": False, "error": f"Unknown function: {name}"}
        return handler(dict(args or {}))

    def _lookup(self, args):
        order_id = normalize_order_id(args.get("order_id"))
        if order_id not in self.orders:
            return {"ok": False, "error": "Order not found"}
        return {"ok": True, "order_id": order_id, **self.orders[order_id]}

    def _refund(self, args):
        order_id = normalize_order_id(args.get("order_id"))
        if order_id not in self.orders:
            return {"ok": False, "error": "Order not found"}
        self.orders[order_id]["status"] = "Refunded"
        return {
            "ok": True,
            "order_id": order_id,
            "amount_usd": args.get("amount_usd"),
            "destination": args.get("destination"),
        }

    def _escalate(self, args):
        return {"ok": True, "order_id": normalize_order_id(args.get("order_id"))}
