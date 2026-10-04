"""Configuration for the Fam-Finance project."""

import os
from pathlib import Path

from dotenv import load_dotenv

from fam_finance.path_utils import get_project_root

# Load environment variables from .env file at project root
_dotenv_path = get_project_root() / ".env"
load_dotenv(dotenv_path=_dotenv_path)

_VALID_ENVIRONMENTS = {"dev", "prod"}


def get_active_environment() -> str:
    """
    Return the active environment from FAM_FINANCE_ENV.

    Reads FAM_FINANCE_ENV from the environment (populated by .env at startup).

    Returns:
        str: 'dev' or 'prod'.

    Raises:
        ValueError: If FAM_FINANCE_ENV is missing or not a valid environment.
    """
    env = os.getenv("FAM_FINANCE_ENV")
    if not env:
        raise ValueError(
            "FAM_FINANCE_ENV is not set. "
            "Set it to 'dev' or 'prod' in your .env file at the project root."
        )
    if env not in _VALID_ENVIRONMENTS:
        raise ValueError(
            f"FAM_FINANCE_ENV='{env}' is not valid. "
            f"Accepted values: {', '.join(sorted(_VALID_ENVIRONMENTS))}."
        )
    return env


def get_database_path() -> Path:
    """
    Get the absolute path to the DuckDB database file for the active environment.

    The active environment is read from FAM_FINANCE_ENV (set in .env).

    Returns:
        Path: Absolute path to the DuckDB database file.

    Raises:
        ValueError: If FAM_FINANCE_ENV is missing or invalid.
    """
    environment = get_active_environment()
    project_root = get_project_root()
    return project_root / "data" / environment / "database" / "fam_finance.duckdb"
