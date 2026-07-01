"""Tests for the per-turn wall-clock deadline resolution policy.

The cap is opt-in and, crucially, DELIBERATELY excludes kanban/autonomous
workers — they are bounded by their iteration budget and carry their own
timed-out failure bookkeeping (claim release + failure-limit circuit breaker)
keyed to the iteration/budget exit in ``turn_finalizer``.  A wall-clock break
would bypass that bookkeeping, so a worker must never be time-capped even when
the cap is set fleet-wide via config.yaml.
"""

from __future__ import annotations

from agent.conversation_loop import _resolve_max_turn_seconds


def test_kanban_worker_never_time_capped(monkeypatch):
    """HERMES_KANBAN_TASK forces 'no cap' even when a cap is explicitly set."""
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_abc123")
    monkeypatch.setenv("HERMES_MAX_TURN_SECONDS", "900")
    assert _resolve_max_turn_seconds() is None


def test_gateway_process_honors_env_cap(monkeypatch):
    """A non-worker process (no HERMES_KANBAN_TASK) honors the env cap."""
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    monkeypatch.setenv("HERMES_MAX_TURN_SECONDS", "900")
    assert _resolve_max_turn_seconds() == 900.0


def test_unset_returns_none(monkeypatch, tmp_path):
    """No worker flag, no env, no config key → None (unbounded)."""
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    monkeypatch.delenv("HERMES_MAX_TURN_SECONDS", raising=False)
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "config.yaml").write_text("", encoding="utf-8")

    import importlib
    from hermes_cli import config as cfg_mod
    importlib.reload(cfg_mod)
    from hermes_cli import timeouts as to_mod
    importlib.reload(to_mod)
    import agent.conversation_loop as cl_mod
    importlib.reload(cl_mod)

    assert cl_mod._resolve_max_turn_seconds() is None
