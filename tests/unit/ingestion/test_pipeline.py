"""Unit tests for pipeline helper functions."""

from pathlib import Path

import pytest

from fam_finance.contracts import ContractLoader
from fam_finance.ingestion.pipeline import (
    _extract_period,
    _get_reader,
    _resolve_source_contract,
)
from fam_finance.readers import CsvReader, ExcelReader


class TestSourceResolution:
    """Tests for source contract resolution."""

    def test_resolve_bbva_from_filename(self):
        """BBVA contract is resolved from filename containing 'BBVA'."""
        loader = ContractLoader()
        file_path = Path("data/raw/2026-07/BBVA-account-202607.xlsx")
        
        contract = _resolve_source_contract(file_path, loader)
        
        assert contract.source == "BBVA"
        assert contract.dataset_id == "bbva"

    def test_resolve_revolut_from_filename(self):
        """Revolut contract is resolved from filename containing 'Revolut'."""
        loader = ContractLoader()
        file_path = Path("data/raw/2026-07/Revolut-joint-202607.csv")
        
        contract = _resolve_source_contract(file_path, loader)
        
        assert contract.source == "Revolut"
        assert contract.dataset_id == "revolut"

    def test_resolve_cash_from_filename(self):
        """Cash contract is resolved from filename containing 'cash'."""
        loader = ContractLoader()
        file_path = Path("data/input/cash_transactions.csv")
        
        contract = _resolve_source_contract(file_path, loader)
        
        assert contract.source == "Cash"
        assert contract.dataset_id == "cash_transactions"

    def test_resolve_case_insensitive(self):
        """Source resolution is case-insensitive."""
        loader = ContractLoader()
        # Lowercase 'bbva' should still match
        file_path = Path("data/raw/2026-07/bbva-account.xlsx")
        
        contract = _resolve_source_contract(file_path, loader)
        
        assert contract.source == "BBVA"

    def test_no_match_raises_error(self):
        """Unknown source raises clear error."""
        loader = ContractLoader()
        file_path = Path("data/raw/2026-07/unknown_bank.csv")
        
        with pytest.raises(ValueError, match="Could not resolve source contract"):
            _resolve_source_contract(file_path, loader)

    def test_ambiguous_match_raises_error(self):
        """Multiple matching sources raises clear error."""
        loader = ContractLoader()
        # File containing both 'BBVA' and 'Revolut' (unrealistic but tests ambiguity)
        file_path = Path("data/raw/2026-07/BBVA_Revolut_combined.csv")
        
        with pytest.raises(ValueError, match="Ambiguous source resolution"):
            _resolve_source_contract(file_path, loader)


class TestReaderSelection:
    """Tests for reader selection."""

    def test_select_excel_reader_for_bbva(self):
        """ExcelReader is selected for BBVA contract."""
        loader = ContractLoader()
        contract = loader.load_contract("bbva")
        
        reader = _get_reader(contract)
        
        assert isinstance(reader, ExcelReader)

    def test_select_csv_reader_for_revolut(self):
        """CsvReader is selected for Revolut contract."""
        loader = ContractLoader()
        contract = loader.load_contract("revolut")
        
        reader = _get_reader(contract)
        
        assert isinstance(reader, CsvReader)

    def test_select_csv_reader_for_cash(self):
        """CsvReader is selected for Cash contract."""
        loader = ContractLoader()
        contract = loader.load_contract("cash_transactions")
        
        reader = _get_reader(contract)
        
        assert isinstance(reader, CsvReader)


class TestPeriodExtraction:
    """Tests for period extraction from file paths."""

    def test_extract_valid_period(self):
        """Valid YYYY-MM period is extracted from parent directory."""
        file_path = Path("data/raw/2026-07/file.xlsx")
        
        period = _extract_period(file_path)
        
        assert period == "2026-07"

    def test_extract_different_valid_period(self):
        """Different valid period is extracted correctly."""
        file_path = Path("data/raw/2025-12/file.csv")
        
        period = _extract_period(file_path)
        
        assert period == "2025-12"

    def test_invalid_format_returns_unknown(self):
        """Non-YYYY-MM format returns 'unknown'."""
        file_path = Path("data/input/file.csv")
        
        period = _extract_period(file_path)
        
        assert period == "unknown"

    def test_invalid_year_returns_unknown(self):
        """Invalid year returns 'unknown'."""
        file_path = Path("data/raw/1999-07/file.xlsx")
        
        period = _extract_period(file_path)
        
        assert period == "unknown"

    def test_invalid_month_returns_unknown(self):
        """Invalid month returns 'unknown'."""
        file_path = Path("data/raw/2026-13/file.xlsx")
        
        period = _extract_period(file_path)
        
        assert period == "unknown"

    def test_wrong_format_returns_unknown(self):
        """Wrong format (not YYYY-MM) returns 'unknown'."""
        file_path = Path("data/raw/202607/file.xlsx")
        
        period = _extract_period(file_path)
        
        assert period == "unknown"
