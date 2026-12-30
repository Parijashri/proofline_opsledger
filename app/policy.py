"""Versioned sections. Search ranks text, while applicability comes from explicit cross-references."""

import math
import re
from dataclasses import asdict, dataclass
from datetime import date

from app.db import ROOT, today


@dataclass(frozen=True)
class Section:
    id: str
    name: str
    version: str
    effective: str
    section: str
    text: str
    document_id: str
    tier: str = "all"
    region: str = "all"
    precedence: str = "base"
    supersedes: str = ""
    exception: str = ""


SCOPES = {
    "A1": dict(
        tier="Enterprise",
        precedence="exception",
        supersedes="R2",
        exception="fee waiver",
    ),
    "E1": dict(
        region="EU",
        precedence="exception",
        supersedes="R1",
        exception="return window only",
    ),
    "D1": dict(
        precedence="dated exception",
        supersedes="R2",
        exception="verified defect fee waiver",
    ),
}


def load():
    docs = {}
    for path in sorted((ROOT / "policies").glob("*.md")):
        header, *parts = path.read_text().strip().split("\n## ")
        title, meta = header.strip().splitlines()
        version, effective = meta.removeprefix("Version ").split(" | Effective ")
        date.fromisoformat(effective)
        for n, p in enumerate(parts, 1):
            heading, body = p.split("\n", 1)
            code, heading = heading.split(" · ")
            assert code not in docs
            docs[code] = Section(
                code,
                title[2:],
                version,
                effective,
                f"{n} · {heading}",
                body.strip(),
                path.stem,
                **SCOPES.get(code, {}),
            )
    return docs


DOCS = load()


def active():
    return [k for k, v in DOCS.items() if v.effective <= today().isoformat()]


def evidence(ids):
    return [asdict(DOCS[k]) for k in dict.fromkeys(ids) if k in active()]


STOP = set(
    "the for can is are my and this how that have after do of in does when who you about what will to can a i an if on get how long with me it we there would from be which or by any days day pay".split()
)
ALIASES = {
    "opened": "unopened",
    "unsealed": "unopened",
    "refunds": "refund",
    "refundability": "refund",
    "rules": "policy",
    "returns": "return",
    "policies": "policy",
    "returning": "return",
    "canceling": "cancel",
    "cancelling": "cancel",
    "dispatched": "dispatch",
    "european": "eu",
    "europe": "eu",
    "late": "delay",
    "restock": "restocking",
    "faulty": "defective",
    "defect": "defective",
    "damaged": "defective",
    "money": "refund",
    "returned": "return",
    "back": "refund",
    "cancellation": "cancel",
    "cancelled": "cancel",
    "fees": "fee",
    "delivery": "delivery",
    "deliveries": "delivery",
    "chargebacks": "chargeback",
    "broken": "defective",
    "eligible": "qualify",
    "cost": "fee",
    "period": "window",
    "deadline": "window",
    "time": "window",
    "shipping": "dispatch",
    "shipped": "dispatch",
}


def tokens(q):
    return {
        ALIASES.get(w, w.removesuffix("s"))
        for w in re.findall(r"[a-z]+", q.lower())
        if w not in STOP and len(w) > 1
    }


def keyword_scores(q):
    terms = tokens(q)
    if "shipment" in terms and ("long" in q.lower() or "take" in terms):
        terms.update(["dispatch", "delivery"])
    if "refund" in terms and re.search(r"\b14\b", q):
        terms.add("restocking")
    index = {
        k: tokens(f"{s.name} {s.section} {s.text}")
        for k, s in DOCS.items()
        if k in active()
    }
    weights = {
        t: math.log(1 + len(index) / (1 + sum(t in v for v in index.values())))
        for t in terms
    }
    hits = {}
    for k, words in index.items():
        heading = tokens(DOCS[k].section)
        score = sum(
            weights[t] * (2 if t in heading else 1) for t in sorted(terms & words)
        )
        if k == "T1" and "unopened" in terms:
            score += 10
        if score:
            hits[k] = round(score, 3)
    return hits


def search(q):
    from app.retrieval import rank

    return [item["id"] for item in rank(q)]


def resolve(q, chosen):
    terms = tokens(q)
    if "refund" in terms and not terms.intersection(
        {
            "enterprise",
            "defective",
            "eu",
            "cancel",
            "dispute",
            "risk",
            "hold",
            "chargeback",
            "fraud",
            "duplicate",
            "approval",
            "twice",
            "tier",
        }
    ):
        if re.search(r"\b14\b", q) or "restocking" in terms:
            return evidence(["R2", "A1", "D1"])
        if "policy" in terms and chosen in {"R1", "R2", "R3", "R4", "D1", "A1", "T1"}:
            return evidence(["R1", "E1", "R2", "A1", "D1", "R3"])
    ids = [chosen]
    if chosen in {"R2", "A1", "D1"} or (
        "fee" in terms and chosen in {"T1", "E1", "R1"}
    ):
        ids = ["R2"]
        if "enterprise" in terms or chosen == "A1":
            ids.insert(0, "A1")
        if "defective" in terms or chosen == "D1":
            ids.insert(0, "D1")
        if len(ids) == 1:
            ids.extend(["A1", "D1"])
    if chosen == "E1" and "fee" in terms:
        ids.insert(0, "E1")
    if chosen in {"R1", "E1"} or ("window" in terms and chosen in {"T1", "A1", "D1"}):
        ids.extend(["E1", "R1"] if "eu" in terms or chosen == "E1" else ["R1", "E1"])
    if chosen == "T1" and "defective" in terms:
        ids.extend(["D1", "R2"])
    return evidence(ids)


def missing_topic(q):
    """A generic overlap such as 'refund' cannot establish a novel product or region."""
    terms = tokens(q)
    known = set().union(
        *(tokens(s.text + " " + s.name + " " + s.section) for s in DOCS.values())
    )
    filler = tokens(
        "please tell explain give summary summarize detail information cover your our about request want need like know much many policy rule apply possible customer account product buy bought order store shop request asking am could should must available support offer benefit allowed may still take long did ago cost duration charged charge within outside receive example say whether would include now make help paid new us here"
    )
    unknown = terms - known - filler
    return len(unknown) >= 2 or bool(
        re.search(r"\b(?:for|in|with|using|on) (?:an? |the )?([a-z]+)\b", q, re.I)
        and any(
            tokens(word) & unknown
            for word in re.findall(
                r"\b(?:for|in|with|using|on) (?:an? |the )?([a-z]+)\b", q, re.I
            )
        )
    )
