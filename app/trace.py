"""Record named, sanitized steps. Never attach a provider payload or raw user input."""

from time import perf_counter


def redact(value):
    if isinstance(value, dict):
        return {
            k: redact(v)
            for k, v in value.items()
            if k
            not in {"customer", "account", "customer_notes", "receipt", "key", "item"}
        }
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


def step(trace, name, start, inputs, outputs):
    trace.append(
        {
            "name": name,
            "ms": round((perf_counter() - start) * 1000, 3),
            "input": redact(inputs),
            "output": redact(outputs),
        }
    )
