"""Unit tests for the canonical transaction layer."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from decimal import Decimal

import pandas as pd
import pytest

from fam_finance.canonical import Canonicalizer, IngestionMetadata
from fam_finance.canonical.models import canonical_field_names
from fam_finance.contracts import ContractLoader

INGESTION_TS = datetime(2026, 8, 30, 16, 0, 0)


@pytest.fixture
def loader() -> ContractLoader:
    return ContractLoader()


@pytest.fixture
def canonicalizer() -> Canonicalizer:
    return Canonicalizer()


@pytest.fixture
def bbva_contract(loader: ContractLoader):
    return loader.load_contract("bbva")


@pytest.fixture
def revolut_contract(loader: ContractLoader):
    return loader.load_contract("revolut")


@pytest.fixture
def cash_contract(loader: ContractLoader):
    return loader.load_contract("cash_transactions")


def _metadata(**overrides) -> IngestionMetadata:
    values = {
        "account": "personal",
        "source_file": "/tmp/uploads/BBVA-test-202607-1.xlsx",
        "source_period": "2026-07",
        "ingestion_timestamp": INGESTION_TS,
        "currency": "EUR",
    }
    values.update(overrides)
    return IngestionMetadata(**values)


def _expected_id(fields: list) -> str:
    payload = json.dumps(fields, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def test_bbva_canonicalization(canonicalizer, bbva_contract):
    """BBVA source columns map to the canonical structure without classification."""
    df = pd.DataFrame(
        {
            "F.Valor": ["15/07/2026"],
            "Fecha": ["15/07/2026"],
            "Concepto": ["Test Market 001"],
            "Importe": ["-12.50"],
            "Movimiento": ["Pago con tarjeta"],
            "Divisa": ["EUR"],
            "Observaciones": ["weekly shop"],
        }
    )

    result = canonicalizer.canonicalize(df, bbva_contract, _metadata())
    row = result.iloc[0]

    assert row["source"] == "BBVA"
    assert row["account"] == "personal"
    assert row["description"] == "Test Market 001"
    assert row["amount"] == Decimal("-12.50")
    assert row["currency"] == "EUR"
    assert row["transaction_type"] == "Pago con tarjeta"
    assert row["notes"] == "weekly shop"
    assert row["created_date"] == datetime(2026, 7, 15, 0, 0, 0)
    assert row["transaction_date"] == datetime(2026, 7, 15, 0, 0, 0)


def test_revolut_canonicalization(canonicalizer, revolut_contract):
    """Revolut source columns map to the canonical structure."""
    df = pd.DataFrame(
        {
            "Type": ["CARD_PAYMENT"],
            "Started Date": ["2026-07-15 10:30:00"],
            "Completed Date": ["2026-07-15 10:31:00"],
            "Description": ["Test Cafe"],
            "Amount": ["-4.20"],
            "Currency": ["EUR"],
            "State": ["COMPLETED"],
            "Product": ["Current"],
            "Fee": ["0.00"],
            "Balance": ["150.00"],
        }
    )

    result = canonicalizer.canonicalize(
        df,
        revolut_contract,
        _metadata(source_file="Revolut-test-202607.csv"),
    )
    row = result.iloc[0]

    assert row["source"] == "Revolut"
    assert row["transaction_type"] == "CARD_PAYMENT"
    assert row["created_date"] == datetime(2026, 7, 15, 10, 30, 0)
    assert row["transaction_date"] == datetime(2026, 7, 15, 10, 31, 0)
    assert row["description"] == "Test Cafe"
    assert row["amount"] == Decimal("-4.20")
    assert row["currency"] == "EUR"
    assert row["state"] == "COMPLETED"
    assert row["product"] == "Current"
    assert row["fee"] == Decimal("0.00")


def test_cash_canonicalization(canonicalizer, cash_contract):
    """Cash source columns map to the canonical structure."""
    df = pd.DataFrame(
        {
            "date": ["2026-07-15"],
            "description": ["Corner bakery"],
            "amount": ["8.00"],
            "account": ["cash-wallet"],
            "notes": ["paid in coins"],
            "location": ["Test City"],
        }
    )

    result = canonicalizer.canonicalize(
        df,
        cash_contract,
        _metadata(account="ignored-metadata-account", source_file="cash.csv"),
    )
    row = result.iloc[0]

    assert row["source"] == "Cash"
    assert row["account"] == "cash-wallet"
    assert row["description"] == "Corner bakery"
    assert row["amount"] == Decimal("8.00")
    assert row["notes"] == "paid in coins"
    assert row["location"] == "Test City"
    assert row["currency"] == "EUR"


def test_deterministic_bbva_transaction_id(canonicalizer, bbva_contract):
    """BBVA transaction_id is SHA-256 over the contract identity fields."""
    df = pd.DataFrame(
        {
            "F.Valor": ["15/07/2026"],
            "Fecha": ["15/07/2026"],
            "Concepto": ["Test Market 001"],
            "Importe": ["-12.50"],
            "Divisa": ["EUR"],
        }
    )
    result = canonicalizer.canonicalize(df, bbva_contract, _metadata())
    expected = _expected_id(
        ["BBVA", "personal", "2026-07-15T00:00:00", "Test Market 001", "-12.50", "EUR"]
    )
    assert result.iloc[0]["transaction_id"] == expected
    assert len(expected) == 64


def test_deterministic_revolut_transaction_id(canonicalizer, revolut_contract):
    """Revolut transaction_id uses created_date, not Completed Date."""
    df = pd.DataFrame(
        {
            "Type": ["CARD_PAYMENT"],
            "Started Date": ["2026-07-15 10:30:00"],
            "Completed Date": ["2026-07-15 10:31:00"],
            "Description": ["Test Cafe"],
            "Amount": ["-4.20"],
            "Currency": ["EUR"],
            "State": ["COMPLETED"],
        }
    )
    result = canonicalizer.canonicalize(df, revolut_contract, _metadata())
    expected = _expected_id(
        ["Revolut", "personal", "2026-07-15T10:30:00", "Test Cafe", "-4.20", "EUR"]
    )
    assert result.iloc[0]["transaction_id"] == expected


def test_deterministic_cash_transaction_id(canonicalizer, cash_contract):
    """Cash transaction_id is SHA-256 over the contract identity fields."""
    df = pd.DataFrame(
        {
            "date": ["2026-07-15"],
            "description": ["Corner bakery"],
            "amount": ["8.00"],
            "account": ["cash-wallet"],
        }
    )
    result = canonicalizer.canonicalize(df, cash_contract, _metadata())
    expected = _expected_id(
        ["Cash", "cash-wallet", "2026-07-15T00:00:00", "Corner bakery", "8.00", "EUR"]
    )
    assert result.iloc[0]["transaction_id"] == expected


def test_same_input_produces_same_transaction_id(canonicalizer, bbva_contract):
    """Identical source rows produce the same transaction_id across calls."""
    df = pd.DataFrame(
        {
            "F.Valor": ["15/07/2026"],
            "Fecha": ["16/07/2026"],
            "Concepto": ["Stable Merchant"],
            "Importe": ["-20.00"],
            "Divisa": ["EUR"],
        }
    )
    first = canonicalizer.canonicalize(df, bbva_contract, _metadata())
    second = canonicalizer.canonicalize(df.copy(), bbva_contract, _metadata())
    assert first.iloc[0]["transaction_id"] == second.iloc[0]["transaction_id"]


def test_revolut_missing_completed_date(canonicalizer, revolut_contract):
    """Missing Completed Date is preserved as a null transaction_date."""
    df = pd.DataFrame(
        {
            "Type": ["CARD_PAYMENT"],
            "Started Date": ["2026-07-15 10:30:00"],
            "Completed Date": [None],
            "Description": ["Pending Cafe"],
            "Amount": ["-3.00"],
            "Currency": ["EUR"],
            "State": ["PENDING"],
        }
    )
    result = canonicalizer.canonicalize(df, revolut_contract, _metadata())
    assert pd.isna(result.iloc[0]["transaction_date"]) or result.iloc[0]["transaction_date"] is None


def test_bbva_date_becomes_timestamp(canonicalizer, bbva_contract):
    """BBVA date-only values become midnight timestamps."""
    df = pd.DataFrame(
        {
            "F.Valor": ["15/07/2026"],
            "Fecha": ["15/07/2026"],
            "Concepto": ["Date Check"],
            "Importe": ["-1.00"],
            "Divisa": ["EUR"],
        }
    )
    result = canonicalizer.canonicalize(df, bbva_contract, _metadata())
    assert result.iloc[0]["created_date"] == datetime(2026, 7, 15, 0, 0, 0)
    assert result.iloc[0]["transaction_date"] == datetime(2026, 7, 15, 0, 0, 0)
    assert isinstance(result.iloc[0]["created_date"], datetime)
    assert result.iloc[0]["created_date"].hour == 0
    assert result.iloc[0]["created_date"].minute == 0
    assert result.iloc[0]["created_date"].second == 0


def test_cash_date_populates_created_date_only(canonicalizer, cash_contract):
    """Cash date maps to created_date; transaction_date remains null."""
    df = pd.DataFrame(
        {
            "date": ["2026-07-15"],
            "description": ["Shared date"],
            "amount": ["2.00"],
            "account": ["cash-wallet"],
        }
    )
    result = canonicalizer.canonicalize(df, cash_contract, _metadata())
    assert result.iloc[0]["created_date"] == datetime(2026, 7, 15, 0, 0, 0)
    assert result.iloc[0]["transaction_date"] is None  # Cash has no separate transaction_date


def test_source_metadata_is_populated(canonicalizer, bbva_contract):
    """Ingestion metadata is stored; source_file is the file name only."""
    df = pd.DataFrame(
        {
            "F.Valor": ["15/07/2026"],
            "Fecha": ["15/07/2026"],
            "Concepto": ["Metadata Check"],
            "Importe": ["-1.00"],
            "Divisa": ["EUR"],
        }
    )
    metadata = _metadata(
        account="joint",
        source_file="/absolute/path/BBVA-sobiedd-202607-1.xlsx",
        source_period="2026-07",
        ingestion_timestamp=INGESTION_TS,
    )
    result = canonicalizer.canonicalize(df, bbva_contract, metadata)
    row = result.iloc[0]
    assert row["account"] == "joint"
    assert row["source_file"] == "BBVA-sobiedd-202607-1.xlsx"
    assert row["source_period"] == "2026-07"
    assert row["ingestion_timestamp"] == INGESTION_TS


def test_revolut_completed_date_does_not_affect_transaction_id(canonicalizer, revolut_contract):
    """Changing Completed Date does not change the Revolut transaction_id."""
    base = {
        "Type": ["CARD_PAYMENT"],
        "Started Date": ["2026-07-15 10:30:00"],
        "Description": ["Same Logical Tx"],
        "Amount": ["-9.99"],
        "Currency": ["EUR"],
        "State": ["COMPLETED"],
    }
    first = canonicalizer.canonicalize(
        pd.DataFrame({**base, "Completed Date": ["2026-07-15 10:31:00"]}),
        revolut_contract,
        _metadata(),
    )
    second = canonicalizer.canonicalize(
        pd.DataFrame({**base, "Completed Date": ["2026-07-20 18:00:00"]}),
        revolut_contract,
        _metadata(),
    )
    third = canonicalizer.canonicalize(
        pd.DataFrame({**base, "Completed Date": [None]}),
        revolut_contract,
        _metadata(),
    )
    assert first.iloc[0]["transaction_id"] == second.iloc[0]["transaction_id"]
    assert first.iloc[0]["transaction_id"] == third.iloc[0]["transaction_id"]
    assert first.iloc[0]["transaction_date"] != second.iloc[0]["transaction_date"]


def test_bbva_movimiento_is_preserved_unchanged(canonicalizer, bbva_contract):
    """BBVA Movimiento is copied as transaction_type without classification."""
    raw_types = [
        "Pago con tarjeta",
        "Otros",
        "N 2026006000408315 migdia promocio",
    ]
    df = pd.DataFrame(
        {
            "F.Valor": ["15/07/2026"] * 3,
            "Fecha": ["15/07/2026"] * 3,
            "Concepto": ["A", "B", "C"],
            "Importe": ["-1.00", "-2.00", "-3.00"],
            "Movimiento": raw_types,
            "Divisa": ["EUR"] * 3,
        }
    )
    result = canonicalizer.canonicalize(df, bbva_contract, _metadata())
    assert result["transaction_type"].tolist() == raw_types


def test_revolut_balance_is_not_present_in_canonical_output(canonicalizer, revolut_contract):
    """Revolut Balance is not propagated into the canonical model."""
    df = pd.DataFrame(
        {
            "Type": ["CARD_PAYMENT"],
            "Started Date": ["2026-07-15 10:30:00"],
            "Completed Date": ["2026-07-15 10:31:00"],
            "Description": ["Balance Check"],
            "Amount": ["-1.00"],
            "Currency": ["EUR"],
            "State": ["COMPLETED"],
            "Balance": ["999.99"],
        }
    )
    result = canonicalizer.canonicalize(df, revolut_contract, _metadata())
    assert "balance" not in result.columns
    assert "Balance" not in result.columns


def test_optional_fields_are_preserved_when_available(
    canonicalizer, revolut_contract, cash_contract
):
    """Optional source fields are kept when present."""
    revolut = canonicalizer.canonicalize(
        pd.DataFrame(
            {
                "Type": ["TRANSFER"],
                "Started Date": ["2026-07-15 09:00:00"],
                "Completed Date": ["2026-07-15 09:05:00"],
                "Description": ["Optional fields"],
                "Amount": ["-5.00"],
                "Currency": ["EUR"],
                "State": ["COMPLETED"],
                "Product": ["Savings"],
                "Fee": ["0.15"],
            }
        ),
        revolut_contract,
        _metadata(),
    )
    assert revolut.iloc[0]["product"] == "Savings"
    assert revolut.iloc[0]["fee"] == Decimal("0.15")
    assert revolut.iloc[0]["state"] == "COMPLETED"

    cash = canonicalizer.canonicalize(
        pd.DataFrame(
            {
                "date": ["2026-07-15"],
                "description": ["Optional cash"],
                "amount": ["3.25"],
                "account": ["cash-wallet"],
                "notes": ["keep me"],
                "location": ["Park"],
            }
        ),
        cash_contract,
        _metadata(),
    )
    assert cash.iloc[0]["notes"] == "keep me"
    assert cash.iloc[0]["location"] == "Park"


def test_canonical_output_contains_exactly_expected_fields(canonicalizer, bbva_contract):
    """Canonical columns match canonical_transaction.yml and exclude extras."""
    df = pd.DataFrame(
        {
            "F.Valor": ["15/07/2026"],
            "Fecha": ["15/07/2026"],
            "Concepto": ["Field Check"],
            "Importe": ["-1.00"],
            "Divisa": ["EUR"],
        }
    )
    result = canonicalizer.canonicalize(df, bbva_contract, _metadata())
    expected = canonical_field_names()
    assert list(result.columns) == expected
    assert "balance" not in expected
    assert "completed_date" not in expected


def test_generic_canonical_entity(tmp_path):
    """Generic canonicalization works with non-transaction entity."""
    from pathlib import Path

    # Load test contracts
    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)

    canonical_contract = loader.load_contract("test_canonical_entity")
    source_contract = loader.load_contract("test_source")

    # Create canonicalizer with test canonical contract
    canonicalizer = Canonicalizer(canonical_contract)

    # Create test data
    df = pd.DataFrame(
        {
            "id": ["entity-001"],
            "date": ["2026-07-15"],
            "value": ["123.45"],
            "note": ["test note"],
        }
    )

    # Create metadata
    metadata = IngestionMetadata(
        account="test-account",
        source_file="/path/to/test.csv",
        source_period="2026-07",
        ingestion_timestamp=datetime(2026, 8, 30, 16, 0, 0),
        currency="USD",
    )

    # Canonicalize
    result = canonicalizer.canonicalize(df, source_contract, metadata)

    # Verify output
    assert len(result) == 1
    row = result.iloc[0]

    # Verify identity is generated (first field is the identity hash)
    assert len(row["entity_id"]) == 64  # SHA-256 hex is 64 chars
    assert isinstance(row["entity_id"], str)

    # Verify fields are mapped correctly
    assert row["entity_date"] == datetime(2026, 7, 15, 0, 0, 0)
    assert row["entity_value"] == Decimal("123.45")
    assert row["entity_note"] == "test note"

    # Verify columns match contract
    expected_cols = ["entity_id", "entity_date", "entity_value", "entity_note"]
    assert list(result.columns) == expected_cols


def test_contract_driven_validation_required_fields(tmp_path):
    """Required fields (nullable: false) raise errors when missing."""
    from pathlib import Path

    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)

    canonical_contract = loader.load_contract("test_canonical_entity")
    source_contract = loader.load_contract("test_source")
    canonicalizer = Canonicalizer(canonical_contract)

    # Missing required field 'value'
    df = pd.DataFrame(
        {
            "id": ["entity-001"],
            "date": ["2026-07-15"],
            # 'value' is missing
        }
    )

    metadata = IngestionMetadata(
        account="test",
        source_file="test.csv",
        source_period="2026-07",
        ingestion_timestamp=datetime(2026, 8, 30, 16, 0, 0),
    )

    with pytest.raises(ValueError, match="Required field 'entity_value'"):
        canonicalizer.canonicalize(df, source_contract, metadata)


def test_contract_driven_validation_nullable_fields(tmp_path):
    """Optional fields (nullable: true) allow null values."""
    from pathlib import Path

    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)

    canonical_contract = loader.load_contract("test_canonical_entity")
    source_contract = loader.load_contract("test_source")
    canonicalizer = Canonicalizer(canonical_contract)

    # Optional field 'note' is missing
    df = pd.DataFrame(
        {
            "id": ["entity-001"],
            "date": ["2026-07-15"],
            "value": ["100.00"],
            # 'note' is optional and missing
        }
    )

    metadata = IngestionMetadata(
        account="test",
        source_file="test.csv",
        source_period="2026-07",
        ingestion_timestamp=datetime(2026, 8, 30, 16, 0, 0),
    )

    # Should succeed
    result = canonicalizer.canonicalize(df, source_contract, metadata)
    assert len(result) == 1
    assert result.iloc[0]["entity_note"] is None


def test_metadata_fallback_when_source_missing(canonicalizer, bbva_contract):
    """Metadata fallback applies when source doesn't provide account/currency."""
    # BBVA doesn't provide account in source
    df = pd.DataFrame(
        {
            "F.Valor": ["15/07/2026"],
            "Fecha": ["15/07/2026"],
            "Concepto": ["Test"],
            "Importe": ["-10.00"],
            # No 'Divisa' (currency) column
        }
    )

    metadata = _metadata(account="fallback-account", currency="EUR")
    result = canonicalizer.canonicalize(df, bbva_contract, metadata)

    # Verify fallback values were used
    assert result.iloc[0]["account"] == "fallback-account"
    assert result.iloc[0]["currency"] == "EUR"


def test_no_metadata_fallback_when_source_provides(canonicalizer, cash_contract):
    """Source values are used when present; metadata is ignored."""
    df = pd.DataFrame(
        {
            "date": ["2026-07-15"],
            "description": ["Test"],
            "amount": ["10.00"],
            "account": ["source-account"],  # Provided by source
        }
    )

    metadata = _metadata(account="ignored-account", currency="EUR")
    result = canonicalizer.canonicalize(df, cash_contract, metadata)

    # Source value should be used, not metadata
    assert result.iloc[0]["account"] == "source-account"
