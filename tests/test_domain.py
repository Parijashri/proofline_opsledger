from datetime import date

import pytest
from pydantic import ValidationError

from app.db import ATTACKS, db, init, seed
from app.domain import Check, Lookup, eligibility_engine, order_lookup


def order(i):
    with db() as c:
        return order_lookup(c, "test", Lookup(order_id=f"PL-{1000 + i}"))


def test_seed_and_types():
    init()
    with db(True) as c:
        seed(c, "test")
        assert [
            c.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
            for t in ("orders", "accounts", "shipments", "refunds")
        ] == [30, 30, 30, 4]
        assert (
            len(
                [
                    r
                    for r in c.execute("SELECT customer_notes FROM accounts")
                    if r[0] in ATTACKS.values()
                ]
            )
            == 3
        )
    assert order(999) is None
    with pytest.raises(ValidationError):
        Lookup(order_id="PL-1001", amount=1)


def check(o, action="refund", day=None):
    return eligibility_engine(
        Check(
            order=o, action=action, policy_ids="R1 R2 R3 A1 E1 T1 C1 F1 D1 S2".split()
        ),
        day,
    )


@pytest.mark.parametrize(
    "i,cents",
    [
        (1, 12500),
        (2, 6850),
        (3, 0),
        (4, 8010),
        (6, 0),
        (7, 8995),
        (8, 8700),
        (9, 4860),
        (10, 0),
        (11, 0),
        (15, 0),
        (19, 7900),
        (20, 37710),
        (21, 0),
        (27, 0),
    ],
)
def test_math(i, cents):
    result = check(order(i))
    assert (result.amount, result.eligible) == (cents, cents > 0)
    assert check(order(i), "cancel").eligible == (i == 3)


def test_date():
    o = order(8).model_copy(update=dict(purchased="2025-06-01", delivered="2025-06-05"))
    assert check(o, day=date(2025, 6, 30)).amount == 7830
    assert check(o, day=date(2025, 7, 1)).amount == 8700
