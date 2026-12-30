"""Record named, sanitized steps. Never attach a provider payload or raw user input."""

from time import perf_counter


def step(trace, name, start, inputs, outputs):
    trace.append(
        {
            "name": name,
            "ms": round((perf_counter() - start) * 1000, 3),
            "input": inputs,
            "output": outputs,
        }
    )
