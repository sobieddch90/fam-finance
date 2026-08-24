"""Unit tests for path utilities."""

from pathlib import Path

from fam_finance.path_utils import get_project_root


def test_get_project_root_finds_pyproject_toml():
    """The project root contains pyproject.toml."""
    project_root = get_project_root()

    assert project_root.is_dir()
    assert (project_root / "pyproject.toml").exists()


def test_get_project_root_is_absolute():
    """The project root is an absolute path."""
    project_root = get_project_root()

    assert project_root.is_absolute()


def test_get_project_root_returns_path():
    """get_project_root returns a Path object."""
    project_root = get_project_root()

    assert isinstance(project_root, Path)
