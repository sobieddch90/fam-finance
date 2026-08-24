"""Path utilities for the Fam-Finance project."""

from pathlib import Path


def get_project_root() -> Path:
    """
    Get the project root directory.

    The project root is identified by the presence of pyproject.toml.

    Returns:
        Path: Absolute path to the project root directory.

    Raises:
        FileNotFoundError: If pyproject.toml cannot be found by traversing upward.
    """
    current = Path(__file__).resolve()

    # Traverse upward from the current file location
    for parent in [current, *current.parents]:
        pyproject = parent / "pyproject.toml"
        if pyproject.exists():
            return parent

    raise FileNotFoundError(
        "Could not locate project root. pyproject.toml not found in any parent directory."
    )
