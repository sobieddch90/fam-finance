"""Unit tests for configuration."""

import os
from pathlib import Path

import pytest

from fam_finance.config import get_active_environment, get_database_path

# ---------------------------------------------------------------------------
# get_active_environment
# ---------------------------------------------------------------------------


def test_get_active_environment_dev(monkeypatch):
    """FAM_FINANCE_ENV=dev returns 'dev'."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "dev")
    assert get_active_environment() == "dev"


def test_get_active_environment_prod(monkeypatch):
    """FAM_FINANCE_ENV=prod returns 'prod'."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "prod")
    assert get_active_environment() == "prod"


def test_get_active_environment_invalid_raises(monkeypatch):
    """An unrecognised value raises ValueError with a clear message."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "staging")
    with pytest.raises(ValueError, match="FAM_FINANCE_ENV='staging' is not valid"):
        get_active_environment()


def test_get_active_environment_missing_raises(monkeypatch):
    """Missing FAM_FINANCE_ENV raises ValueError with an actionable message."""
    monkeypatch.delenv("FAM_FINANCE_ENV", raising=False)
    with pytest.raises(ValueError, match="FAM_FINANCE_ENV is not set"):
        get_active_environment()


# ---------------------------------------------------------------------------
# get_database_path
# ---------------------------------------------------------------------------


def test_get_database_path_dev(monkeypatch):
    """FAM_FINANCE_ENV=dev resolves to data/dev/database/fam_finance.duckdb."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "dev")
    db_path = get_database_path()

    assert db_path.name == "fam_finance.duckdb"
    assert db_path.parent.name == "database"
    assert db_path.parent.parent.name == "dev"
    assert db_path.parent.parent.parent.name == "data"


def test_get_database_path_prod(monkeypatch):
    """FAM_FINANCE_ENV=prod resolves to data/prod/database/fam_finance.duckdb."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "prod")
    db_path = get_database_path()

    assert db_path.name == "fam_finance.duckdb"
    assert db_path.parent.name == "database"
    assert db_path.parent.parent.name == "prod"
    assert db_path.parent.parent.parent.name == "data"


def test_get_database_path_is_absolute(monkeypatch):
    """The database path is absolute."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "dev")
    assert get_database_path().is_absolute()


def test_get_database_path_returns_path_object(monkeypatch):
    """get_database_path returns a Path object."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "dev")
    assert isinstance(get_database_path(), Path)


def test_get_database_path_invalid_env_raises(monkeypatch):
    """An invalid FAM_FINANCE_ENV propagates through get_database_path."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "test")
    with pytest.raises(ValueError):
        get_database_path()


# ---------------------------------------------------------------------------
# dotenv loading
# ---------------------------------------------------------------------------


def test_dotenv_loads_without_error():
    """The config module loads without error (import already happened above)."""
    assert True


def test_dotenv_can_load_environment_variables(tmp_path, monkeypatch):
    """Environment variables from a .env file are accessible after load_dotenv."""
    test_env_file = tmp_path / ".env"
    test_env_file.write_text("TEST_VAR_FROM_DOTENV=test_value_123\n")

    from dotenv import load_dotenv

    load_dotenv(dotenv_path=test_env_file)

    assert os.getenv("TEST_VAR_FROM_DOTENV") == "test_value_123"

    monkeypatch.delenv("TEST_VAR_FROM_DOTENV", raising=False)
