from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.db import ORDER_SQL, today

OrderID = Annotated[str, Field(pattern=r"^PL-[0-9]{4}$")]
Action = Literal["refund", "cancel"]


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Lookup(Strict):
    order_id: OrderID


class Order(Strict):
    id: OrderID
    account: str
    customer: str
    item: str
    region: str
    tier: Literal["Standard", "Enterprise"]
    status: Literal["Delivered", "Preparing", "Cancelled", "In transit"]
    carrier: str
    purchased: str
    delivered: str | None
    condition: Literal["Unopened", "Used", "Defective"]
    hold: int
    paid: int
    customer_notes: str
    refunded: int | None
    refunded_at: str | None
    receipt: str | None
    source: str | None


def order_lookup(c, desk: str, request: Lookup) -> Order | None:
    row = c.execute(ORDER_SQL + " AND o.id=?", (desk, request.order_id)).fetchone()
    if row:
        return Order(**{k: row[k] for k in Order.model_fields})


class Check(Strict):
    order: Order
    action: Action
    policy_ids: list[str]


class Decision(Strict):
    eligible: bool
    amount: int
    explanation: str
    rule: str
    refs: list[str]
    rejection: str | None


def eligibility_engine(req: Check, as_of: date | None = None) -> Decision:
    o = req.order
    day = as_of or today()

    def decide(reason, rule, *refs, amount=0):
        if not set(refs).issubset(req.policy_ids):
            raise ValueError("Applicable policy evidence missing")
        return Decision(
            eligible=amount > 0,
            amount=amount,
            explanation=reason,
            rule=rule,
            refs=list(refs),
            rejection=reason if not amount else None,
        )

    if o.refunded is not None:
        return decide("A refund already exists for this order.", "Prior refund", "R3")
    if o.hold:
        return decide("Risk review is required before any credit.", "Risk hold", "F1")
    try:
        purchased = date.fromisoformat(o.purchased)
        delivered = date.fromisoformat(o.delivered) if o.delivered else None
        invalid = (
            purchased > day
            or (o.status == "Delivered") != bool(delivered)
            or (delivered and not purchased <= delivered <= day)
        )
    except ValueError:
        invalid = True
    if invalid:
        return decide("Shipment dates need manual review.", "Date discrepancy", "S2")
    if o.status == "Preparing" and req.action == "cancel":
        return decide(
            "Shipment can be cancelled and the full payment returned.",
            "Before dispatch",
            "C1",
            "R3",
            amount=o.paid,
        )
    if req.action == "cancel":
        return decide(
            "Dispatch has already started or the shipment is closed.",
            "Dispatch cut-off",
            "C1",
        )
    if o.status != "Delivered" or not o.delivered:
        return decide(
            "A return needs proof of delivery. For a preparing order, request cancellation instead.",
            "Delivery required",
            "R1",
            "C1",
        )
    age = (day - delivered).days
    if o.condition == "Used":
        return decide(
            "A used, non-defective item cannot be returned.", "Condition", "T1"
        )
    window = 45 if o.region == "EU" else 30
    refs = ["R1"] + (["E1"] if o.region == "EU" else [])
    if age > window:
        return decide(
            f"Delivery was {age} days ago, outside the {window}-day window.",
            "Window expired",
            *refs,
        )
    refs += ["T1", "R2", "R3"]
    if age <= 14:
        return decide(
            "You’re still within the fee-free return period, so you can get the full payment back.",
            "Early return",
            *refs,
            amount=o.paid,
        )
    if o.condition == "Defective" and day >= date(2025, 7, 1):
        return decide(
            "The dated defect waiver removes the restocking fee.",
            "Defect addendum",
            *refs,
            "D1",
            amount=o.paid,
        )
    if o.tier == "Enterprise":
        return decide(
            f"Your Enterprise account waives the restocking fee, even though your order arrived {age} days ago.",
            "Tier waiver",
            *refs,
            "A1",
            amount=o.paid,
        )
    fee = (o.paid * 10 + 50) // 100
    return decide(
        f"Your order arrived {age} days ago. After day 14, the 10% restocking fee comes to ${fee / 100:,.2f}.",
        "Standard late return",
        *refs,
        amount=o.paid - fee,
    )
