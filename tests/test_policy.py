import pytest

from app.policy import DOCS, active, resolve, search


def test_catalog():
    assert len({s.name for s in DOCS.values()}) == 11
    assert len(active()) == len(DOCS)
    assert DOCS["D1"].effective == "2025-07-01"
    assert not search("mars cryptocurrency points")


@pytest.mark.parametrize(
    "q,ids",
    [
        ("Do Enterprise customers pay a restocking fee?", ["A1", "R2"]),
        ("Is there a fee for defective items?", ["D1", "R2"]),
        ("EU return window", ["E1", "R1"]),
    ],
)
def test_conflicts(q, ids):
    assert ids[0] in search(q)
    assert [s["id"] for s in resolve(q, ids[0])] == ids


def test_uncovered_product():
    from app.policy import missing_topic

    assert missing_topic("What are your refund rules for digital downloads?")
    assert not missing_topic("Do Enterprise customers pay a restocking fee?")
    assert "S1" in search("How long does a shipment take?")
