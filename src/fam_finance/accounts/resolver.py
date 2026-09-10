"""Resolve valid account and source combinations from configuration."""

from pathlib import Path
from typing import Any

import yaml

from fam_finance.path_utils import get_project_root


class AccountResolver:
    """Load and validate account configuration from ``data/accounts.yml``."""

    def __init__(self, config_path: Path | None = None) -> None:
        """
        Initialize the resolver.

        Args:
            config_path: Optional account configuration path. Defaults to the
                project ``data/accounts.yml`` file.

        Raises:
            FileNotFoundError: If the configuration file does not exist.
            ValueError: If the YAML or its account structure is invalid.
        """
        self.config_path = config_path or get_project_root() / "data" / "accounts.yml"
        self._accounts = self._load_accounts()

    def is_valid_account(self, account_id: str) -> bool:
        """Return whether an account identifier is configured."""
        return account_id in self._accounts

    def is_valid_source_account(self, source: str, account_id: str) -> bool:
        """Return whether a configured account supports a source."""
        return source in self._accounts.get(account_id, set())

    def _load_accounts(self) -> dict[str, set[str]]:
        """Load and validate the accounts configuration."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Accounts configuration not found: {self.config_path}")

        try:
            with self.config_path.open(encoding="utf-8") as config_file:
                config = yaml.safe_load(config_file)
        except yaml.YAMLError as exc:
            raise ValueError(
                f"Failed to parse accounts configuration {self.config_path}: {exc}"
            ) from exc

        accounts = self._get_accounts_list(config)
        resolved_accounts: dict[str, set[str]] = {}
        for account in accounts:
            account_id, sources = self._validate_account(account)
            if account_id in resolved_accounts:
                raise ValueError(f"Accounts configuration contains duplicate id: {account_id}")
            resolved_accounts[account_id] = set(sources)

        return resolved_accounts

    @staticmethod
    def _get_accounts_list(config: Any) -> list[Any]:
        """Return the configured accounts list or raise a clear error."""
        if not isinstance(config, dict) or not isinstance(config.get("accounts"), list):
            raise ValueError("Accounts configuration must define an 'accounts' list")
        return config["accounts"]

    @staticmethod
    def _validate_account(account: Any) -> tuple[str, list[str]]:
        """Validate one account entry and return its id and sources."""
        if not isinstance(account, dict):
            raise ValueError("Each account configuration entry must be a mapping")

        account_id = account.get("id")
        sources = account.get("sources")
        if not isinstance(account_id, str) or not account_id:
            raise ValueError("Each account configuration entry must define a non-empty string 'id'")
        if not isinstance(sources, list) or not all(
            isinstance(source, str) and source for source in sources
        ):
            raise ValueError(
                f"Account '{account_id}' must define a list of non-empty string sources"
            )

        return account_id, sources
