# Week 10 Writeup - Gateway, Routing & Cost

**Student:** <your name> | **Repo:** <link to your repo containing starter/>

> Fill every `<...>` after running `python benchmark.py`. Do not submit made-up numbers.

## 1. Routing + fallback config

All calls go through one choke point, `call_model()` in `gateway_app.py`, using LiteLLM. Keys come from environment variables only (`.env` is git-ignored; `.env.example` has placeholders).

| Role | Model | Used for |
|---|---|---|
| EASY_MODEL | `<e.g. gpt-4o-mini or ollama/llama3.1:8b>` | sentiment (easy) |
| HARD_MODEL | `<e.g. gpt-4o>` | bug explanation (hard) |
| FALLBACK_MODEL | `<e.g. gpt-4o-mini>` | used when the primary errors or times out |

Rules:
- `route(task)`: `sentiment` -> EASY_MODEL, `bug_explanation` -> HARD_MODEL; unknown task raises `ValueError`.
- Timeout: `<30>` s per attempt, `num_retries=0` in LiteLLM so retries are only our bounded fallback.
- Fallback: on any primary exception or timeout, call FALLBACK_MODEL **once**. Loop guard: a model is never attempted twice, there is no recursion, and if the fallback equals the primary or also fails, `GatewayError` is raised (max 2 attempts).
- Tests: `pytest` runs 7 mocked unit tests (routing, fallback, no-loop, no committed keys).
- Live fallback check: `<describe: e.g. set HARD_MODEL=bad-model-name and ran gateway_app.py; saw fallback_used=True>`.

## 2. Results (10 inputs per task, 20 runs per strategy)

Source: `results.csv`. Cost from LiteLLM's pricing table (local = $0).

| Strategy | Task | Model | Avg latency (s) | Avg cost / req ($) | Quality | n |
|---|---|---|---|---|---|---|
| routed | sentiment | <> | <> | <> | <> | 10 |
| routed | bug_explanation | <> | <> | <> | <> | 10 |
| always_strong | sentiment | <> | <> | <> | <> | 10 |
| always_strong | bug_explanation | <> | <> | <> | <> | 10 |

Quality is a rough check: sentiment label match; bug explanation contains an expected keyword. Fallbacks triggered: `<n>`.

## 3. Recommended routing policy and projected savings

- Sentiment/classification and other short, well-defined tasks -> small/cheap model.
- Bug explanation and other open-ended reasoning -> strong model, with the cheap model as fallback.
- Re-check quality on a fresh sample whenever a model or prompt changes.

Measured total cost: routed `$<x>` vs always-strong `$<y>` -> **<z>% savings** at quality `<routed>` vs `<strong>`. Projection: sentiment-type traffic share `<p>%` x per-request saving gives about `<z>%` at production mix. Caveat: n=10 per task and a keyword-based quality check, so this is a rough estimate.

## 4. What I learned
Treating model calls as team infrastructure means sending every call through one gateway instead of scattering model names and API calls across the codebase, which made routing, timeouts and fallback easy to change in one place. Task-aware routing showed me that a cheap model is often good enough for simple tasks like sentiment classification, while harder reasoning tasks like bug explanation still justify the stronger model, so the savings only exist if quality is measured rather than assumed. A bounded fallback with a loop guard keeps one provider failure from breaking the app or causing endless retries, the same way we treat a database or an external API. Finally, measuring real latency and cost per route gave me evidence to defend a routing policy, and I learned that model choices should be revisited with fresh measurements whenever models, prices or prompts change.
