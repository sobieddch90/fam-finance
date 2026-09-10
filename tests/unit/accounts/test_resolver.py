"""Tests for account configuration resolution."""

from pathlib import Path

import pytest

from fam_finance.accounts import AccountResolver


@pytest.fixture
def resolver() -> AccountResolver:
    return AccountResolver()


def test_known_accounts_are_accepted(resolver: AccountResolver):
    """Configured account identifiers are accepted."""
    assert resolver.is_valid_account("personA")
    assert resolver.is_valid_account("personB")
    assert resolver.is_valid_account("joint")
    assert resolver.is_valid_account("cash")


def test_unknown_account_is_rejected(resolver: AccountResolver):
    """Unknown account identifiers are rejected."""
    assert not resolver.is_valid_account("unknown")


@pytest.mark.parametrize(
    ("source", "account_id"),
    [
        ("BBVA", "personA"),
        ("BBVA", "personB"),
        ("BBVA", "joint"),
        ("Revolut", "joint"),
        ("Cash", "cash")
    ],
)
def test_valid_source_account_combinations(
    resolver: AccountResolver, source: str, account_id: str
):
    """Configured source/account combinations are accepted."""
    assert resolver.is_valid_source_account(source, account_id)


def test_invalid_source_account_combination_is_rejected(resolver: AccountResolver):
    """A configured account cannot use an unconfigured source."""
    assert not resolver.is_valid_source_account("Revolut", "personB")


def test_unknown_source_is_rejected(resolver: AccountResolver):
    """Sources absent from an account configuration are rejected."""
    assert not resolver.is_valid_source_account("Unknown", "personA")


def test_missing_configuration_fails_clearly(tmp_path: Path):
    """A missing configuration file raises FileNotFoundError."""
    missing_path = tmp_path / "accounts.yml"

    with pytest.raises(FileNotFoundError, match="Accounts configuration not found"):
        AccountResolver(missing_path)


@pytest.mark.parametrize(
    "contents",
    [
        "accounts: not-a-list\n",
        "accounts:\n  - id: personA\n    sources: BBVA\n",
    ],
)
def test_malformed_configuration_fails_clearly(tmp_path: Path, contents: str):
    """Malformed account configuration raises a descriptive ValueError."""
    config_path = tmp_path / "accounts.yml"
    config_path.write_text(contents)

    with pytest.raises(ValueError, match="Accounts configuration|must define"):
        AccountResolver(config_path)
