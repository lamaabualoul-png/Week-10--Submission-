"""Run 10 inputs per task through (A) task-aware routing and (B) always-strong.

Usage: python benchmark.py        (needs keys / Ollama running)
Writes results.csv and prints a markdown table + projected savings.
"""
import csv
import statistics as st

import gateway_app as g
from inputs import BUGS, SENTIMENT


def quality(task, text, expected):
    t = text.lower()
    if task == "sentiment":
        return float(expected in t)
    return float(any(k in t for k in expected))


def run(strategy):
    rows = []
    for task, cases in (("sentiment", SENTIMENT), ("bug_explanation", BUGS)):
        for prompt, expected in cases:
            model = g.HARD_MODEL if strategy == "always_strong" else None
            r = g.call_model(task, prompt, model=model)
            rows.append({
                "strategy": strategy, "task": task, "model": r["model"],
                "latency_s": round(r["latency_s"], 3), "cost_usd": r["cost_usd"],
                "fallback_used": r["fallback_used"],
                "quality": quality(task, r["text"], expected),
            })
    return rows


def main():
    rows = run("routed") + run("always_strong")
    with open("results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    print("| strategy | task | model | avg latency (s) | avg cost/req ($) | quality | n |")
    print("|---|---|---|---|---|---|---|")
    totals = {}
    for s in ("routed", "always_strong"):
        for t in ("sentiment", "bug_explanation"):
            sub = [r for r in rows if r["strategy"] == s and r["task"] == t]
            print(f"| {s} | {t} | {sub[0]['model']} | {st.mean(r['latency_s'] for r in sub):.2f} | "
                  f"{st.mean(r['cost_usd'] for r in sub):.6f} | "
                  f"{st.mean(r['quality'] for r in sub):.0%} | {len(sub)} |")
        totals[s] = sum(r["cost_usd"] for r in rows if r["strategy"] == s)
    if totals["always_strong"] > 0:
        saving = 1 - totals["routed"] / totals["always_strong"]
        print(f"\nTotal cost routed=${totals['routed']:.5f} vs always_strong=${totals['always_strong']:.5f} "
              f"-> savings {saving:.1%}")
    else:
        print("\nAlways-strong cost was $0 (local models?) - compare using hosted list prices instead.")


if __name__ == "__main__":
    main()
