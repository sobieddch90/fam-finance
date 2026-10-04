"""Tests for account configuration resolution.

All tests use synthetic account identifiers written to a temporary file so
they are completely independent of the developer's local data/accounts.yml.
No real personal names, account numbers, or bank details appear here.
"""

from pathlib import Path

import pytest
import yaml

from fam_finance.accounts import AccountResolver

# ---------------------------------------------------------------------------
# Synthetic configuration helpers
# ---------------------------------------------------------------------------

#: Minimal anonymous accounts used across most tests.
#: personA supports BBVA + Revolut; personB supports BBVA only.
SYNTHETIC_ACCOUNTS = {
    "accounts": [
        {"id": "personA", "sources": ["BBVA", "Revolut"]},
        {"id": "personB", "sources": ["BBVA"]},
        {"id": "joint", "sources": ["BBVA", "Revolut"]},
        {"id": "cash", "sources": ["Cash"]},
    ]
}


def _write_accounts(path: Path, config: dict) -> Path:
    """Write an account config dict as YAML and return the path."""
    path.write_text(yaml.dump(config), encoding="utf-8")
    return path


@pytest.fixture
def accounts_config(tmp_path: Path) -> Path:
    """Return a temporary accounts.yml path with the synthetic configuration."""
    return _write_accounts(tmp_path / "accounts.yml", SYNTHETIC_ACCOUNTS)


@pytest.fixture
def resolver(accounts_config: Path) -> AccountResolver:
    """Return an AccountResolver backed by the anonymous temporary config."""
    return AccountResolver(accounts_config)


# ---------------------------------------------------------------------------
# Configured accounts are accepted
# ---------------------------------------------------------------------------


def test_known_accounts_are_accepted(resolver: AccountResolver) -> None:
    """All synthetic configured accounts are accepted."""
    assert resolver.is_valid_account("personA")
    assert resolver.is_valid_account("personB")
    assert resolver.is_valid_account("joint")
    assert resolver.is_valid_account("cash")


def test_unknown_account_is_rejected(resolver: AccountResolver) -> None:
    """An identifier absent from the configuration is rejected."""
    assert not resolver.is_valid_account("unknown")


# ---------------------------------------------------------------------------
# Source / account combination validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("source", "account_id"),
    [
        ("BBVA", "personA"),
        ("BBVA", "personB"),
        ("BBVA", "joint"),
        ("Revolut", "personA"),
        ("Revolut", "joint"),
        ("Cash", "cash"),
    ],
)
def test_valid_source_account_combinations(
    resolver: AccountResolver, source: str, account_id: str
) -> None:
    """Configured source/account combinations are accepted."""
    assert resolver.is_valid_source_account(source, account_id)


def test_invalid_source_account_combination_is_rejected(
    resolver: AccountResolver,
) -> None:
    """personB does not support Revolut — that combination must be rejected."""
    assert not resolver.is_valid_source_account("Revolut", "personB")


def test_unknown_source_is_rejected(resolver: AccountResolver) -> None:
    """A source absent from an account's configuration is rejected."""
    assert not resolver.is_valid_source_account("Unknown", "personA")


def test_unknown_account_yields_false_for_source_check(
    resolver: AccountResolver,
) -> None:
    """is_valid_source_account returns False for an unknown account."""
    assert not resolver.is_valid_source_account("BBVA", "ghost")


# ---------------------------------------------------------------------------
# Case-insensitive account resolution
# ---------------------------------------------------------------------------


def test_resolve_account_returns_canonical_casing(resolver: AccountResolver) -> None:
    """Exact-match resolves to the configured canonical identifier."""
    assert resolver.resolve_account("joint") == "joint"
    assert resolver.resolve_account("cash") == "cash"


def test_resolve_account_uppercase_returns_canonical(resolver: AccountResolver) -> None:
    """UPPERCASE input resolves to the canonical lower-case identifier."""
    assert resolver.resolve_account("JOINT") == "joint"


def test_resolve_account_mixed_case_returns_canonical(
    resolver: AccountResolver,
) -> None:
    """Mixed-case input resolves to the canonical configured identifier."""
    assert resolver.resolve_account("Joint") == "joint"


def test_resolve_account_case_insensitive_for_all_accounts(
    resolver: AccountResolver,
) -> None:
    """All configured accounts resolve correctly regardless of input casing."""
    assert resolver.resolve_account("PERSONA") == "personA"
    assert resolver.resolve_account("PersonA") == "personA"
    assert resolver.resolve_account("PERSONB") == "personB"
    assert resolver.resolve_account("PersonB") == "personB"


def test_canonical_casing_comes_from_config(tmp_path: Path) -> None:
    """The returned identifier preserves the casing defined in accounts.yml."""
    config = {"accounts": [{"id": "MyAccount", "sources": ["BBVA"]}]}
    config_path = _write_accounts(tmp_path / "accounts.yml", config)
    r = AccountResolver(config_path)
    # Input casing differs from configured casing
    assert r.resolve_account("myaccount") == "MyAccount"
    assert r.resolve_account("MYACCOUNT") == "MyAccount"


def test_resolve_unknown_account_raises_value_error(
    resolver: AccountResolver,
) -> None:
    """Resolving an unknown account raises ValueError."""
    with pytest.raises(ValueError, match="Unknown account"):
        resolver.resolve_account("ghost")


def test_source_account_check_is_case_insensitive_on_source(
    resolver: AccountResolver,
) -> None:
    """Source name matching is case-insensitive."""
    assert resolver.is_valid_source_account("bbva", "personA")
    assert resolver.is_valid_source_account("BBVA", "personA")
    assert resolver.is_valid_source_account("Bbva", "personA")


def test_source_account_check_is_case_insensitive_on_account(
    resolver: AccountResolver,
) -> None:
    """Account name matching inside is_valid_source_account is case-insensitive."""
    assert resolver.is_valid_source_account("BBVA", "JOINT")
    assert resolver.is_valid_source_account("BBVA", "Joint")
    assert resolver.is_valid_source_account("BBVA", "joint")


# ---------------------------------------------------------------------------
# Duplicate account identifier detection
# ---------------------------------------------------------------------------


def test_duplicate_account_ids_differing_by_case_are_rejected(
    tmp_path: Path,
) -> None:
    """Account IDs that differ only in casing are treated as duplicates."""
    config = {
        "accounts": [
            {"id": "joint", "sources": ["BBVA"]},
            {"id": "Joint", "sources": ["Revolut"]},
        ]
    }
    config_path = _write_accounts(tmp_path / "accounts.yml", config)
    with pytest.raises(ValueError, match="duplicate id"):
        AccountResolver(config_path)


# ---------------------------------------------------------------------------
# Error handling — missing / malformed configuration
# ---------------------------------------------------------------------------


def test_missing_configuration_fails_clearly(tmp_path: Path) -> None:
    """A missing configuration file raises FileNotFoundError."""
    missing_path = tmp_path / "accounts.yml"
    with pytest.raises(FileNotFoundError, match="Accounts configuration not found"):
        AccountResolver(missing_path)


@pytest.mark.parametrize(
    "contents",
    [
        "accounts: not-a-list\n",
        "accounts:\n  - id: personA\n    sources: BBVA\n",
        "not_accounts:\n  - id: personA\n    sources:\n      - BBVA\n",
        "",
    ],
)
def test_malformed_configuration_fails_clearly(
    tmp_path: Path, contents: str
) -> None:
    """Malformed account configuration raises a descriptive ValueError."""
    config_path = tmp_path / "accounts.yml"
    config_path.write_text(contents, encoding="utf-8")
    with pytest.raises(ValueError, match="Accounts configuration|must define"):
        AccountResolver(config_path)


def test_account_entry_missing_id_fails_clearly(tmp_path: Path) -> None:
    """An account entry without an 'id' key raises ValueError."""
    config = {"accounts": [{"sources": ["BBVA"]}]}
    config_path = _write_accounts(tmp_path / "accounts.yml", config)
    with pytest.raises(ValueError, match="non-empty string 'id'"):
        AccountResolver(config_path)


def test_account_entry_missing_sources_fails_clearly(tmp_path: Path) -> None:
    """An account entry without 'sources' raises ValueError."""
    config = {"accounts": [{"id": "personA"}]}
    config_path = _write_accounts(tmp_path / "accounts.yml", config)
    with pytest.raises(ValueError, match="list"):
        AccountResolver(config_path)
