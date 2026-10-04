"""Unit tests for file discovery."""

from pathlib import Path

import pytest

from fam_finance.discovery import DiscoveredFile, FileDiscovery


def test_file_discovery_initialization_with_default_path():
    """FileDiscovery can be initialized with default project root."""
    discovery = FileDiscovery()

    assert discovery.environment == "dev"
    assert discovery.raw_dir.name == "raw"
    assert discovery.input_dir.name == "input"
    assert "dev" in str(discovery.raw_dir)


def test_file_discovery_initialization_with_custom_path(tmp_path):
    """FileDiscovery can be initialized with custom project root."""
    discovery = FileDiscovery(tmp_path)

    assert discovery.project_root == tmp_path
    assert discovery.environment == "dev"
    assert discovery.raw_dir == tmp_path / "data" / "dev" / "raw"
    assert discovery.input_dir == tmp_path / "data" / "dev" / "input"


def test_file_discovery_dev_environment(tmp_path):
    """FileDiscovery with dev environment uses data/dev paths."""
    discovery = FileDiscovery(tmp_path, environment="dev")

    assert discovery.environment == "dev"
    assert discovery.raw_dir == tmp_path / "data" / "dev" / "raw"
    assert discovery.input_dir == tmp_path / "data" / "dev" / "input"
    assert discovery.cash_dir == tmp_path / "data" / "dev" / "raw" / "cash"


def test_file_discovery_prod_environment(tmp_path):
    """FileDiscovery with prod environment uses data/prod paths."""
    discovery = FileDiscovery(tmp_path, environment="prod")

    assert discovery.environment == "prod"
    assert discovery.raw_dir == tmp_path / "data" / "prod" / "raw"
    assert discovery.input_dir == tmp_path / "data" / "prod" / "input"
    assert discovery.cash_dir == tmp_path / "data" / "prod" / "raw" / "cash"


def test_file_discovery_invalid_environment(tmp_path):
    """FileDiscovery rejects invalid environment values."""
    with pytest.raises(ValueError, match="Invalid environment 'invalid'"):
        FileDiscovery(tmp_path, environment="invalid")


def test_discover_raw_files_empty_directory(tmp_path):
    """discover_raw_files returns empty list when directory does not exist."""
    discovery = FileDiscovery(tmp_path)

    files = discovery.discover_raw_files()

    assert files == []


def test_discover_raw_files_with_valid_period(tmp_path):
    """discover_raw_files discovers files in valid period directories."""
    # Create period directory with files
    period_dir = tmp_path / "data" / "dev" / "raw" / "2026-08"
    period_dir.mkdir(parents=True)

    (period_dir / "BBVA-personA-202608-1.csv").touch()
    (period_dir / "Revolut-joint-202608-2.xlsx").touch()
    (period_dir / "readme.txt").touch()  # Should be ignored

    discovery = FileDiscovery(tmp_path)
    files = discovery.discover_raw_files()

    assert len(files) == 2
    assert all(isinstance(f, DiscoveredFile) for f in files)
    assert all(f.file_type == "raw_transaction" for f in files)
    assert all(f.period == "2026-08" for f in files)
    assert [(file.source, file.account, file.filename_period, file.sequence) for file in files] == [
        ("BBVA", "personA", "202608", 1),
        ("Revolut", "joint", "202608", 2),
    ]


def test_discover_raw_files_specific_period(tmp_path):
    """discover_raw_files can filter by specific period."""
    # Create multiple period directories
    period1 = tmp_path / "data" / "dev" / "raw" / "2026-07"
    period2 = tmp_path / "data" / "dev" / "raw" / "2026-08"
    period1.mkdir(parents=True)
    period2.mkdir(parents=True)

    (period1 / "BBVA-personA-202607-1.csv").touch()
    (period2 / "BBVA-joint-202608-1.csv").touch()

    discovery = FileDiscovery(tmp_path)
    files = discovery.discover_raw_files(period="2026-08")

    assert len(files) == 1
    assert files[0].period == "2026-08"
    assert files[0].file_name == "BBVA-joint-202608-1"


def test_discover_raw_files_prod_environment(tmp_path):
    """discover_raw_files works with prod environment."""
    # Create prod period directory
    period_dir = tmp_path / "data" / "prod" / "raw" / "2026-08"
    period_dir.mkdir(parents=True)
    (period_dir / "BBVA-personA-202608-1.csv").touch()

    discovery = FileDiscovery(tmp_path, environment="prod")
    files = discovery.discover_raw_files()

    assert len(files) == 1
    assert files[0].period == "2026-08"
    assert "prod" in str(files[0].file_path)


def test_discover_raw_files_ignores_invalid_period_directories(tmp_path):
    """discover_raw_files ignores directories that don't match YYYY-MM format."""
    raw_dir = tmp_path / "data" / "dev" / "raw"
    raw_dir.mkdir(parents=True)

    (raw_dir / "2026-08").mkdir()  # Valid
    (raw_dir / "invalid").mkdir()  # Invalid
    (raw_dir / "2026-13").mkdir()  # Invalid month
    (raw_dir / "26-08").mkdir()  # Invalid format

    (raw_dir / "2026-08" / "BBVA-personA-202608-1.csv").touch()
    (raw_dir / "invalid" / "file.csv").touch()

    discovery = FileDiscovery(tmp_path)
    files = discovery.discover_raw_files()

    assert len(files) == 1
    assert files[0].period == "2026-08"


@pytest.mark.parametrize(
    "filename",
    [
        "BBVA-personA.xlsx",
        "BBVA-personA-2026-1.xlsx",
        "BBVA-personA-202607.xlsx",
        "BBVA-personA-202607-abc.xlsx",
    ],
)
def test_discover_raw_files_rejects_invalid_filename_structure(tmp_path, filename):
    """Raw transaction filenames must follow the structural convention."""
    period_dir = tmp_path / "data" / "dev" / "raw" / "2026-07"
    period_dir.mkdir(parents=True)
    (period_dir / filename).touch()

    with pytest.raises(ValueError, match="Invalid transaction filename"):
        FileDiscovery(tmp_path).discover_raw_files("2026-07")


@pytest.mark.parametrize(
    "filename",
    ["BBVA-personA-202600-1.xlsx", "BBVA-personA-202613-1.xlsx"],
)
def test_discover_raw_files_rejects_invalid_filename_period(tmp_path, filename):
    """Raw filename periods must use a valid YYYYMM value."""
    period_dir = tmp_path / "data" / "dev" / "raw" / "2026-07"
    period_dir.mkdir(parents=True)
    (period_dir / filename).touch()

    with pytest.raises(ValueError, match="Invalid transaction filename period"):
        FileDiscovery(tmp_path).discover_raw_files("2026-07")


def test_discover_raw_files_preserves_filename_period_without_matching_directory(tmp_path):
    """Filename periods are metadata and need not match the input directory period."""
    period_dir = tmp_path / "data" / "dev" / "raw" / "2026-07"
    period_dir.mkdir(parents=True)
    (period_dir / "BBVA-joint-202606-1.xlsx").touch()

    files = FileDiscovery(tmp_path).discover_raw_files("2026-07")

    assert len(files) == 1
    assert files[0].period == "2026-07"
    assert files[0].filename_period == "202606"


def test_discover_raw_files_returns_all_accounts_for_requested_period(tmp_path):
    """Every structurally valid transaction file in the requested directory is returned."""
    period_dir = tmp_path / "data" / "dev" / "raw" / "2026-07"
    period_dir.mkdir(parents=True)
    for filename in [
        "BBVA-personA-202607-1.xlsx",
        "BBVA-personB-202607-1.xlsx",
        "BBVA-joint-202607-1.xlsx",
    ]:
        (period_dir / filename).touch()

    files = FileDiscovery(tmp_path).discover_raw_files("2026-07")

    assert len(files) == 3
    assert {file.account for file in files} == {"personA", "personB", "joint"}


def test_discover_cash_remains_annual_and_unparsed(tmp_path):
    """Cash discovery retains its existing annual filename convention."""
    cash_dir = tmp_path / "data" / "dev" / "raw" / "cash"
    cash_dir.mkdir(parents=True)
    (cash_dir / "2026.csv").touch()

    file = FileDiscovery(tmp_path).discover_cash(2026)

    assert file is not None
    assert file.period == "2026"
    assert file.file_name == "2026"
    assert file.source is None
    assert file.account is None


def test_discover_cash_prod_environment(tmp_path):
    """Cash discovery works in prod environment."""
    cash_dir = tmp_path / "data" / "prod" / "raw" / "cash"
    cash_dir.mkdir(parents=True)
    (cash_dir / "2026.csv").touch()

    file = FileDiscovery(tmp_path, environment="prod").discover_cash(2026)

    assert file is not None
    assert "prod" in str(file.file_path)


def test_discover_managed_input_file_not_found(tmp_path):
    """discover_managed_input returns None when file does not exist."""
    discovery = FileDiscovery(tmp_path)

    result = discovery.discover_managed_input("nonexistent")

    assert result is None


def test_discover_managed_input_file_found(tmp_path):
    """discover_managed_input finds managed input file."""
    input_dir = tmp_path / "data" / "dev" / "input"
    input_dir.mkdir(parents=True)

    (input_dir / "budget.csv").touch()

    discovery = FileDiscovery(tmp_path)
    result = discovery.discover_managed_input("budget")

    assert result is not None
    assert isinstance(result, DiscoveredFile)
    assert result.file_type == "managed_input"
    assert result.file_name == "budget"
    assert result.period is None
    assert result.source is None
    assert result.account is None


def test_discover_managed_input_prod_environment(tmp_path):
    """discover_managed_input works in prod environment."""
    input_dir = tmp_path / "data" / "prod" / "input"
    input_dir.mkdir(parents=True)
    (input_dir / "budget.csv").touch()

    result = FileDiscovery(tmp_path, environment="prod").discover_managed_input("budget")

    assert result is not None
    assert "prod" in str(result.file_path)


def test_discover_managed_input_tries_multiple_extensions(tmp_path):
    """discover_managed_input tries multiple supported extensions."""
    input_dir = tmp_path / "data" / "dev" / "input"
    input_dir.mkdir(parents=True)

    (input_dir / "categories.xlsx").touch()

    discovery = FileDiscovery(tmp_path)
    result = discovery.discover_managed_input("categories")

    assert result is not None
    assert result.file_extension == ".xlsx"


def test_discover_all_managed_inputs_empty(tmp_path):
    """discover_all_managed_inputs returns empty list when directory is empty."""
    discovery = FileDiscovery(tmp_path)

    files = discovery.discover_all_managed_inputs()

    assert files == []


def test_discover_all_managed_inputs(tmp_path):
    """discover_all_managed_inputs discovers all managed input files."""
    input_dir = tmp_path / "data" / "dev" / "input"
    input_dir.mkdir(parents=True)

    (input_dir / "budget.csv").touch()
    (input_dir / "income.csv").touch()
    (input_dir / "categories.xlsx").touch()
    (input_dir / "readme.txt").touch()  # Should be ignored

    discovery = FileDiscovery(tmp_path)
    files = discovery.discover_all_managed_inputs()

    assert len(files) == 3
    assert all(f.file_type == "managed_input" for f in files)
    assert {f.file_name for f in files} == {"budget", "income", "categories"}


def test_list_periods_empty(tmp_path):
    """list_periods returns empty list when raw directory does not exist."""
    discovery = FileDiscovery(tmp_path)

    periods = discovery.list_periods()

    assert periods == []


def test_list_periods(tmp_path):
    """list_periods returns sorted list of valid period directories."""
    raw_dir = tmp_path / "data" / "dev" / "raw"
    raw_dir.mkdir(parents=True)

    (raw_dir / "2026-08").mkdir()
    (raw_dir / "2026-07").mkdir()
    (raw_dir / "2026-09").mkdir()
    (raw_dir / "invalid").mkdir()

    discovery = FileDiscovery(tmp_path)
    periods = discovery.list_periods()

    assert periods == ["2026-07", "2026-08", "2026-09"]


def test_list_periods_prod_environment(tmp_path):
    """list_periods works in prod environment."""
    raw_dir = tmp_path / "data" / "prod" / "raw"
    raw_dir.mkdir(parents=True)
    (raw_dir / "2026-08").mkdir()

    periods = FileDiscovery(tmp_path, environment="prod").list_periods()

    assert periods == ["2026-08"]


def test_is_period_dir_valid_formats():
    """_is_period_dir correctly identifies valid period directory names."""
    assert FileDiscovery._is_period_dir(Path("2026-08"))
    assert FileDiscovery._is_period_dir(Path("2025-12"))
    assert FileDiscovery._is_period_dir(Path("2026-01"))


def test_is_period_dir_invalid_formats():
    """_is_period_dir correctly rejects invalid period directory names."""
    assert not FileDiscovery._is_period_dir(Path("2026-13"))  # Invalid month
    assert not FileDiscovery._is_period_dir(Path("2026-00"))  # Invalid month
    assert not FileDiscovery._is_period_dir(Path("26-08"))  # Invalid year format
    assert not FileDiscovery._is_period_dir(Path("invalid"))
    assert not FileDiscovery._is_period_dir(Path("2026-8"))  # Missing zero padding
    assert not FileDiscovery._is_period_dir(Path("2026_08"))  # Wrong separator


def test_discovered_file_dataclass():
    """DiscoveredFile correctly stores file information."""
    file = DiscoveredFile(
        file_path=Path("/test/file.csv"),
        file_type="raw_transaction",
        period="2026-08",
        file_extension=".csv",
        file_name="test_file",
    )

    assert file.file_path == Path("/test/file.csv")
    assert file.file_type == "raw_transaction"
    assert file.period == "2026-08"
    assert file.file_extension == ".csv"
    assert file.file_name == "test_file"
    assert file.source is None
    assert file.account is None
    assert file.filename_period is None
    assert file.sequence is None
