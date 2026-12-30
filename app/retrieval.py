"""Sparse character TF-IDF vectors complement exact word matching."""

import math
import re
from collections import Counter
from functools import lru_cache

from app.policy import DOCS, active, keyword_scores


def grams(text):
    words = re.findall(r"[a-z]+", text.lower())
    return Counter(
        word[i : i + 3]
        for word in words
        if len(word) >= 4
        for i in range(len(word) - 2)
    )


def unit(counts, weights):
    vec = {g: (1 + math.log(n)) * weights.get(g, 1) for g, n in counts.items()}
    norm = math.sqrt(sum(w * w for w in vec.values())) or 1
    return {g: w / norm for g, w in vec.items()}


@lru_cache(maxsize=4)
def index(ids):
    corpus = {}
    for k in ids:
        s = DOCS[k]
        corpus[k] = grams(f"{s.name} {s.section} {s.section} {s.text}")
    count = Counter(g for doc in corpus.values() for g in doc)
    weights = {g: 1 + math.log((1 + len(ids)) / (n + 1)) for g, n in count.items()}
    return weights, {k: unit(v, weights) for k, v in corpus.items()}


def rank(q, mode="hybrid"):
    words = keyword_scores(q)
    weights, matrix = index(tuple(active()))
    query = unit(grams(q), weights)
    sims = {
        k: sum(query.get(g, 0) * v for g, v in vector.items())
        for k, vector in matrix.items()
    }
    sims = {k: v for k, v in sims.items() if v >= 0.14}
    # Weak vector-only matches are unreliable for out-of-domain questions.
    if not words and max(sims.values(), default=0) < 0.22:
        return []
    channels = {"keyword": words, "vector": sims}
    fused = Counter()
    for name, channel in channels.items():
        if mode not in ("hybrid", name):
            continue
        for position, key in enumerate(
            sorted(channel, key=channel.get, reverse=True), 1
        ):
            fused[key] += (1.5 if name == "keyword" else 1) / (10 + position)
    return [
        dict(
            id=k,
            score=round(v, 6),
            keyword=words.get(k, 0),
            cosine=round(sims.get(k, 0), 5),
        )
        for k, v in fused.most_common(5)
    ]
