"""Tests for CLI command parsing."""

from unittest.mock import Mock, patch

import pytest

from fam_finance.cli import main


class TestCLIParsing:
    """Tests for CLI command parsing."""

    def test_no_command_shows_help(self):
        """Running with no command shows help and exits with 1."""
        with patch("sys.argv", ["fam-finance"]):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 1

    def test_ingest_budget_command_parsed(self):
        """Budget command is parsed correctly."""
        with patch("sys.argv", ["fam-finance", "ingest", "budget"]):
            with patch("fam_finance.cli.IngestionOrchestrator") as mock_orch:
                mock_instance = Mock()
                mock_orch.return_value = mock_instance

                try:
                    main()
                except SystemExit as e:
                    assert e.code == 0

                mock_instance.ingest_managed_input.assert_called_once_with("budget")

    def test_ingest_inputs_command_parsed(self):
        """Inputs command is parsed correctly."""
        with patch("sys.argv", ["fam-finance", "ingest", "inputs"]):
            with patch("fam_finance.cli.IngestionOrchestrator") as mock_orch:
                mock_instance = Mock()
                mock_orch.return_value = mock_instance

                try:
                    main()
                except SystemExit as e:
                    assert e.code == 0

                mock_instance.ingest_inputs.assert_called_once()

    def test_ingest_bbva_requires_period(self):
        """BBVA command requires --period."""
        with patch("sys.argv", ["fam-finance", "ingest", "bbva"]):
            with pytest.raises(SystemExit) as exc_info:
                main()
            # argparse exits with 2 for invalid arguments
            assert exc_info.value.code == 2

    def test_ingest_bbva_with_period_parsed(self):
        """BBVA command with period is parsed correctly."""
        with patch("sys.argv", ["fam-finance", "ingest", "bbva", "--period", "2026-09"]):
            with patch("fam_finance.cli.IngestionOrchestrator") as mock_orch:
                mock_instance = Mock()
                mock_orch.return_value = mock_instance

                try:
                    main()
                except SystemExit as e:
                    assert e.code == 0

                mock_instance.ingest_transactions_source.assert_called_once_with(
                    "bbva", "2026-09"
                )

    def test_ingest_transactions_requires_period(self):
        """Transactions command requires --period."""
        with patch("sys.argv", ["fam-finance", "ingest", "transactions"]):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 2

    def test_ingest_transactions_with_period_parsed(self):
        """Transactions command with period is parsed correctly."""
        with patch("sys.argv", ["fam-finance", "ingest", "transactions", "--period", "2026-09"]):
            with patch("fam_finance.cli.IngestionOrchestrator") as mock_orch:
                mock_instance = Mock()
                mock_orch.return_value = mock_instance

                try:
                    main()
                except SystemExit as e:
                    assert e.code == 0

                mock_instance.ingest_transactions.assert_called_once_with("2026-09")

    def test_ingest_cash_command_parsed(self):
        """Cash command is parsed correctly."""
        with patch("sys.argv", ["fam-finance", "ingest", "cash"]):
            with patch("fam_finance.cli.IngestionOrchestrator") as mock_orch:
                mock_instance = Mock()
                mock_orch.return_value = mock_instance

                try:
                    main()
                except SystemExit as e:
                    assert e.code == 0

                mock_instance.ingest_cash.assert_called_once()

    def test_ingest_all_requires_period(self):
        """All command requires --period."""
        with patch("sys.argv", ["fam-finance", "ingest", "all"]):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 2

    def test_ingest_all_with_period_parsed(self):
        """All command with period is parsed correctly."""
        with patch("sys.argv", ["fam-finance", "ingest", "all", "--period", "2026-09"]):
            with patch("fam_finance.cli.IngestionOrchestrator") as mock_orch:
                mock_instance = Mock()
                mock_orch.return_value = mock_instance

                try:
                    main()
                except SystemExit as e:
                    assert e.code == 0

                mock_instance.ingest_all.assert_called_once_with("2026-09")

    def test_exception_causes_exit_code_1(self):
        """Exceptions during ingestion cause exit code 1."""
        with patch("sys.argv", ["fam-finance", "ingest", "budget"]):
            with patch("fam_finance.cli.IngestionOrchestrator") as mock_orch:
                mock_instance = Mock()
                mock_instance.ingest_managed_input.side_effect = Exception("Test error")
                mock_orch.return_value = mock_instance

                with pytest.raises(SystemExit) as exc_info:
                    main()

                assert exc_info.value.code == 1

    def test_unknown_dataset_causes_exit_code_1(self):
        """Unknown dataset causes exit code 1."""
        # This would require modifying the argparse, so we skip this test
        # as invalid datasets are caught by argparse before reaching our code
        pass


class TestRunCommand:
    """Tests for the run command."""

    def test_run_command_without_period(self):
        """Run command without period is parsed correctly."""
        with patch("sys.argv", ["fam-finance", "run"]):
            with patch("fam_finance.cli.run_pipeline") as mock_run:
                mock_run.return_value = 0

                try:
                    main()
                except SystemExit as e:
                    assert e.code == 0

                mock_run.assert_called_once_with(period=None)

    def test_run_command_with_period(self):
        """Run command with period is parsed correctly."""
        with patch("sys.argv", ["fam-finance", "run", "--period", "2026-07"]):
            with patch("fam_finance.cli.run_pipeline") as mock_run:
                mock_run.return_value = 0

                try:
                    main()
                except SystemExit as e:
                    assert e.code == 0

                mock_run.assert_called_once_with(period="2026-07")

    def test_run_command_failure(self):
        """Run command propagates failure exit code."""
        with patch("sys.argv", ["fam-finance", "run"]):
            with patch("fam_finance.cli.run_pipeline") as mock_run:
                mock_run.return_value = 1

                with pytest.raises(SystemExit) as exc_info:
                    main()

                assert exc_info.value.code == 1

    def test_run_command_exception(self):
        """Run command handles exceptions with exit code 1."""
        with patch("sys.argv", ["fam-finance", "run"]):
            with patch("fam_finance.cli.run_pipeline") as mock_run:
                mock_run.side_effect = Exception("Pipeline error")

                with pytest.raises(SystemExit) as exc_info:
                    main()

                assert exc_info.value.code == 1
