"""Week 10 - LLM gateway with task-aware routing and fallback.

Every model call goes through call_model(), the single choke point.
Keys come from the environment (never committed). Models are LiteLLM names.
"""
import os
import time

import litellm

EASY_MODEL = os.getenv("EASY_MODEL", "gpt-4o-mini")        # small/cheap
HARD_MODEL = os.getenv("HARD_MODEL", "gpt-4o")             # stronger
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "gpt-4o-mini")
TIMEOUT_S = float(os.getenv("REQUEST_TIMEOUT_S", "30"))

TASKS = {
    "sentiment": {  # easy
        "system": "Classify the sentiment of the text. Reply with exactly one word: positive, negative, or neutral.",
        "max_tokens": 5,
    },
    "bug_explanation": {  # hard
        "system": "You are a senior engineer. Explain the bug in the code, why it happens, and give the fix. Be concise (under 120 words).",
        "max_tokens": 300,
    },
}


class GatewayError(RuntimeError):
    """Raised when the primary and the fallback model both fail."""


def route(task: str) -> str:
    """Task-aware routing: easy task -> EASY_MODEL, hard task -> HARD_MODEL."""
    if task == "sentiment":
        return EASY_MODEL
    if task == "bug_explanation":
        return HARD_MODEL
    raise ValueError(f"Unknown task: {task!r}")


def _cost(response) -> float:
    """Cost in USD from LiteLLM's pricing table; local (ollama) or unknown = 0."""
    try:
        return float(litellm.completion_cost(completion_response=response) or 0.0)
    except Exception:
        return 0.0


def _attempt(model: str, task: str, prompt: str) -> dict:
    start = time.perf_counter()
    response = litellm.completion(
        model=model,
        messages=[
            {"role": "system", "content": TASKS[task]["system"]},
            {"role": "user", "content": prompt},
        ],
        max_tokens=TASKS[task]["max_tokens"],
        temperature=0,
        timeout=TIMEOUT_S,
        num_retries=0,  # retries are handled by our own bounded fallback
    )
    return {
        "text": response.choices[0].message.content.strip(),
        "model": model,
        "latency_s": time.perf_counter() - start,
        "cost_usd": _cost(response),
    }


def call_model(task: str, prompt: str, model: str | None = None) -> dict:
    """The one choke point. Primary -> (on error/timeout) fallback, at most once.

    Loop guard: we track attempted models in a set and never call the same
    model twice, and there is no recursion, so at most 2 attempts happen.
    """
    primary = model or route(task)
    attempted = [primary]
    try:
        out = _attempt(primary, task, prompt)
        out["fallback_used"] = False
        return out
    except Exception as primary_err:
        if FALLBACK_MODEL in attempted:  # loop guard: fallback == primary
            raise GatewayError(f"{primary} failed and no distinct fallback: {primary_err}") from primary_err
        attempted.append(FALLBACK_MODEL)
        try:
            out = _attempt(FALLBACK_MODEL, task, prompt)
            out["fallback_used"] = True
            out["primary_error"] = str(primary_err)[:200]
            return out
        except Exception as fb_err:
            raise GatewayError(
                f"primary {primary} and fallback {FALLBACK_MODEL} both failed: {fb_err}"
            ) from fb_err


if __name__ == "__main__":
    demo = [
        ("sentiment", "The delivery was late and the box was crushed."),
        ("bug_explanation", "def avg(xs):\n    return sum(xs) / len(xs)\nprint(avg([]))"),
    ]
    for task, prompt in demo:
        r = call_model(task, prompt)
        print(f"[{task}] model={r['model']} latency={r['latency_s']:.2f}s "
              f"cost=${r['cost_usd']:.6f} fallback={r['fallback_used']}\n{r['text']}\n")
