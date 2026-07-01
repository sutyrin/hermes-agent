from __future__ import annotations

import os


def _coerce_timeout(raw: object) -> float | None:
    try:
        timeout = float(raw)
    except (TypeError, ValueError):
        return None
    if timeout <= 0:
        return None
    return timeout


def get_provider_request_timeout(
    provider_id: str, model: str | None = None
) -> float | None:
    """Return a configured provider request timeout in seconds, if any."""
    if not provider_id:
        return None

    try:
        from hermes_cli.config import load_config_readonly
        config = load_config_readonly()
    except Exception:
        return None

    providers = config.get("providers", {}) if isinstance(config, dict) else {}
    provider_config = (
        providers.get(provider_id, {}) if isinstance(providers, dict) else {}
    )
    if not isinstance(provider_config, dict):
        return None

    model_config = _get_model_config(provider_config, model)
    if model_config is not None:
        timeout = _coerce_timeout(model_config.get("timeout_seconds"))
        if timeout is not None:
            return timeout

    return _coerce_timeout(provider_config.get("request_timeout_seconds"))


def get_provider_stale_timeout(
    provider_id: str, model: str | None = None
) -> float | None:
    """Return a configured non-stream stale timeout in seconds, if any."""
    if not provider_id:
        return None

    try:
        from hermes_cli.config import load_config_readonly
        config = load_config_readonly()
    except Exception:
        return None

    providers = config.get("providers", {}) if isinstance(config, dict) else {}
    provider_config = (
        providers.get(provider_id, {}) if isinstance(providers, dict) else {}
    )
    if not isinstance(provider_config, dict):
        return None

    model_config = _get_model_config(provider_config, model)
    if model_config is not None:
        timeout = _coerce_timeout(model_config.get("stale_timeout_seconds"))
        if timeout is not None:
            return timeout

    return _coerce_timeout(provider_config.get("stale_timeout_seconds"))


def get_max_turn_seconds() -> float | None:
    """Return the hard per-turn wall-clock cap in seconds, if configured.

    This is an OPT-IN safety cap.  When unset (or <= 0) an agent turn is
    unbounded in wall-clock time, matching historical behaviour.  It exists so
    an interactive / cron gateway turn can't spin forever — e.g. a slow or
    stalled provider stream retried across many tool iterations — which the
    user sees as an endless "typing…" indicator on Telegram.

    Resolution order (first hit wins):
      1. ``HERMES_MAX_TURN_SECONDS`` environment variable
      2. ``agent.max_turn_seconds`` in config.yaml

    Returns ``None`` when unset / invalid / non-positive → no cap.  Autonomous
    kanban workers that legitimately run long should leave this unset; the
    interactive gateway process opts in via the env var.
    """
    env = os.getenv("HERMES_MAX_TURN_SECONDS")
    if env is not None and env.strip() != "":
        return _coerce_timeout(env)

    try:
        from hermes_cli.config import load_config_readonly
        config = load_config_readonly()
    except Exception:
        return None

    agent_config = config.get("agent", {}) if isinstance(config, dict) else {}
    if not isinstance(agent_config, dict):
        return None
    return _coerce_timeout(agent_config.get("max_turn_seconds"))


def _get_model_config(
    provider_config: dict[str, object], model: str | None
) -> dict[str, object] | None:
    if not model:
        return None

    models = provider_config.get("models", {})
    model_config = models.get(model, {}) if isinstance(models, dict) else {}
    if isinstance(model_config, dict):
        return model_config
    return None
