"""Unit tests with LiteLLM mocked - no keys or network needed."""
from unittest.mock import MagicMock, patch

import pytest

import gateway_app as g


def fake_response(text="positive"):
    r = MagicMock()
    r.choices = [MagicMock()]
    r.choices[0].message.content = text
    return r


def test_route_easy_and_hard():
    assert g.route("sentiment") == g.EASY_MODEL
    assert g.route("bug_explanation") == g.HARD_MODEL


def test_route_unknown_task():
    with pytest.raises(ValueError):
        g.route("nope")


def test_two_distinct_models_configured():
    assert g.EASY_MODEL != g.HARD_MODEL


@patch("gateway_app.litellm.completion_cost", return_value=0.001)
@patch("gateway_app.litellm.completion")
def test_uses_routed_model(comp, _cost):
    comp.return_value = fake_response()
    out = g.call_model("sentiment", "great!")
    assert comp.call_args.kwargs["model"] == g.EASY_MODEL
    assert out["fallback_used"] is False and out["cost_usd"] == 0.001


@patch("gateway_app.litellm.completion_cost", return_value=0.0)
@patch("gateway_app.litellm.completion")
def test_fallback_on_error(comp, _cost, monkeypatch):
    monkeypatch.setattr(g, "FALLBACK_MODEL", "fallback-model")
    comp.side_effect = [TimeoutError("boom"), fake_response("ok")]
    out = g.call_model("bug_explanation", "x")
    assert out["fallback_used"] is True and out["model"] == "fallback-model"
    assert comp.call_count == 2


@patch("gateway_app.litellm.completion")
def test_no_loop_when_both_fail(comp, monkeypatch):
    monkeypatch.setattr(g, "FALLBACK_MODEL", "fallback-model")
    comp.side_effect = RuntimeError("down")
    with pytest.raises(g.GatewayError):
        g.call_model("bug_explanation", "x")
    assert comp.call_count == 2  # bounded: primary + one fallback only


@patch("gateway_app.litellm.completion")
def test_no_retry_when_fallback_equals_primary(comp, monkeypatch):
    monkeypatch.setattr(g, "FALLBACK_MODEL", g.EASY_MODEL)
    comp.side_effect = RuntimeError("down")
    with pytest.raises(g.GatewayError):
        g.call_model("sentiment", "x")
    assert comp.call_count == 1  # loop guard


def test_no_hardcoded_keys():
    import re
    src = open(g.__file__).read()
    assert not re.search(r"sk-[A-Za-z0-9]{20,}", src)
