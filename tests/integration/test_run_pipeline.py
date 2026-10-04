"""Integration tests for the fam-finance run pipeline."""

from unittest.mock import MagicMock, patch

import pytest

from fam_finance.pipeline.run import run_pipeline


@pytest.fixture(autouse=True)
def set_default_env(monkeypatch):
    """Ensure FAM_FINANCE_ENV is set for all tests in this module."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "dev")


@pytest.fixture
def mock_orchestrator():
    """Mock the IngestionOrchestrator."""
    with patch("fam_finance.pipeline.run.IngestionOrchestrator") as mock:
        yield mock


@pytest.fixture
def mock_subprocess():
    """Mock subprocess.run for dbt."""
    with patch("fam_finance.pipeline.run.subprocess.run") as mock:
        mock.return_value = MagicMock(returncode=0)
        yield mock


@pytest.fixture
def mock_get_project_root(tmp_path):
    """Mock get_project_root to return a temp directory with dbt setup."""
    dbt_dir = tmp_path / "dbt"
    dbt_dir.mkdir()
    (dbt_dir / "dbt_project.yml").write_text("name: test")

    with patch("fam_finance.pipeline.run.get_project_root") as mock:
        mock.return_value = tmp_path
        yield mock


def test_run_pipeline_without_period_success(
    mock_orchestrator, mock_subprocess, mock_get_project_root
):
    """Test run pipeline without period succeeds."""
    # Arrange
    orchestrator_instance = mock_orchestrator.return_value

    # Act
    exit_code = run_pipeline(period=None)

    # Assert
    assert exit_code == 0
    orchestrator_instance.ingest_inputs.assert_called_once()
    orchestrator_instance.ingest_cash.assert_called_once()
    orchestrator_instance.ingest_all.assert_not_called()
    mock_subprocess.assert_called_once()


def test_run_pipeline_with_period_success(
    mock_orchestrator, mock_subprocess, mock_get_project_root
):
    """Test run pipeline with period succeeds."""
    # Arrange
    orchestrator_instance = mock_orchestrator.return_value
    period = "2026-07"

    # Act
    exit_code = run_pipeline(period=period)

    # Assert
    assert exit_code == 0
    orchestrator_instance.ingest_all.assert_called_once_with(period)
    orchestrator_instance.ingest_inputs.assert_not_called()
    orchestrator_instance.ingest_cash.assert_not_called()
    mock_subprocess.assert_called_once()


def test_run_pipeline_ingestion_failure(
    mock_orchestrator, mock_subprocess, mock_get_project_root
):
    """Test that dbt is not executed when ingestion fails."""
    # Arrange
    orchestrator_instance = mock_orchestrator.return_value
    orchestrator_instance.ingest_inputs.side_effect = Exception("Ingestion error")

    # Act
    exit_code = run_pipeline(period=None)

    # Assert
    assert exit_code == 1
    mock_subprocess.assert_not_called()


def test_run_pipeline_dbt_failure(
    mock_orchestrator, mock_subprocess, mock_get_project_root
):
    """Test that dbt failure produces non-zero exit code."""
    # Arrange
    mock_subprocess.return_value = MagicMock(returncode=1)

    # Act
    exit_code = run_pipeline(period=None)

    # Assert
    assert exit_code == 1


def test_run_pipeline_successful_ingestion_and_dbt(
    mock_orchestrator, mock_subprocess, mock_get_project_root
):
    """Test successful ingestion + dbt produces success."""
    # Arrange
    # Mocks already set up for success

    # Act
    exit_code = run_pipeline(period=None)

    # Assert
    assert exit_code == 0


def test_run_pipeline_period_passed_to_ingestion(
    mock_orchestrator, mock_subprocess, mock_get_project_root
):
    """Test that supplied period is correctly passed to ingestion."""
    # Arrange
    orchestrator_instance = mock_orchestrator.return_value
    test_period = "2026-08"

    # Act
    run_pipeline(period=test_period)

    # Assert
    orchestrator_instance.ingest_all.assert_called_once_with(test_period)


def test_run_pipeline_dbt_executed_in_correct_location(
    mock_orchestrator, mock_subprocess, mock_get_project_root, tmp_path, monkeypatch
):
    """Test that dbt is executed using correct project location."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "dev")

    # Act
    run_pipeline(period=None)

    # Assert
    expected_dbt_dir = tmp_path / "dbt"
    mock_subprocess.assert_called_once()
    call_args = mock_subprocess.call_args
    assert call_args.kwargs["cwd"] == expected_dbt_dir
    assert call_args.args[0] == ["dbt", "build", "--target", "dev"]


def test_run_pipeline_dbt_uses_dev_target(
    mock_orchestrator, mock_subprocess, mock_get_project_root, monkeypatch
):
    """dbt build receives --target dev when FAM_FINANCE_ENV=dev."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "dev")

    run_pipeline(period=None)

    call_args = mock_subprocess.call_args
    assert "--target" in call_args.args[0]
    assert "dev" in call_args.args[0]


def test_run_pipeline_dbt_uses_prod_target(
    mock_orchestrator, mock_subprocess, mock_get_project_root, monkeypatch
):
    """dbt build receives --target prod when FAM_FINANCE_ENV=prod."""
    monkeypatch.setenv("FAM_FINANCE_ENV", "prod")

    run_pipeline(period=None)

    call_args = mock_subprocess.call_args
    assert call_args.args[0] == ["dbt", "build", "--target", "prod"]


def test_run_pipeline_no_source_specific_branching(
    mock_orchestrator, mock_subprocess, mock_get_project_root
):
    """
    Test that orchestration has no source-specific branching.

    This is verified by checking that we only call generic orchestrator methods,
    not source-specific ones like ingest_transactions_source("bbva").
    """
    # Arrange
    orchestrator_instance = mock_orchestrator.return_value

    # Act
    run_pipeline(period="2026-07")

    # Assert - we should only call ingest_all, not source-specific methods
    orchestrator_instance.ingest_all.assert_called_once()
    # Verify we never call source-specific methods
    assert not orchestrator_instance.ingest_transactions_source.called


def test_run_pipeline_dbt_dir_not_found(mock_orchestrator, tmp_path):
    """Test that missing dbt directory raises clear error."""
    # Arrange
    with patch("fam_finance.pipeline.run.get_project_root") as mock_root:
        mock_root.return_value = tmp_path  # No dbt directory

        # Act
        exit_code = run_pipeline(period=None)

        # Assert
        assert exit_code == 1


def test_run_pipeline_dbt_project_yml_not_found(mock_orchestrator, tmp_path):
    """Test that missing dbt_project.yml raises clear error."""
    # Arrange
    dbt_dir = tmp_path / "dbt"
    dbt_dir.mkdir()
    # No dbt_project.yml created

    with patch("fam_finance.pipeline.run.get_project_root") as mock_root:
        mock_root.return_value = tmp_path

        # Act
        exit_code = run_pipeline(period=None)

        # Assert
        assert exit_code == 1
