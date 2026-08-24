"""Fam-Finance package."""

from fam_finance.config import get_database_path
from fam_finance.database import get_connection, init_database
from fam_finance.path_utils import get_project_root

__all__ = [
    "get_project_root",
    "get_database_path",
    "init_database",
    "get_connection",
]
