"""Behavioral coverage for the isolated mutable auth-store path."""

from __future__ import annotations

import json

import pytest

from hermes_cli import auth


def test_auth_store_override_keeps_writes_outside_hermes_home(tmp_path, monkeypatch):
    hermes_home = tmp_path / "immutable-profile"
    state = tmp_path / "mutable-state"
    hermes_home.mkdir(mode=0o500)
    target = state / "codex-auth.json"
    monkeypatch.setenv("HERMES_HOME", str(hermes_home))
    monkeypatch.setenv("HERMES_AUTH_STORE_FILE", str(target))

    written = auth._save_auth_store(
        {"providers": {"openai-codex": {"tokens": {"access_token": "test"}}}}
    )

    assert written == target
    assert auth._auth_file_path() == target
    assert auth._auth_lock_path() == target.with_suffix(".lock")
    assert not (hermes_home / "auth.json").exists()
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["providers"]["openai-codex"]["tokens"]["access_token"] == "test"


@pytest.mark.parametrize("value", ["auth.json", "../auth.json", "."])
def test_auth_store_override_rejects_relative_paths(monkeypatch, value):
    monkeypatch.setenv("HERMES_AUTH_STORE_FILE", value)

    with pytest.raises(RuntimeError, match="absolute file path"):
        auth._auth_file_path()


def test_dashboard_env_writer_cannot_redirect_auth_store(tmp_path, monkeypatch):
    from hermes_cli.config import save_env_value

    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "hermes"))
    with pytest.raises(ValueError, match="writer denylist"):
        save_env_value("HERMES_AUTH_STORE_FILE", str(tmp_path / "attacker.json"))
