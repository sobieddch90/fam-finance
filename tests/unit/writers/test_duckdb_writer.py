"""Unit tests for DuckDB writer."""

from datetime import datetime
from decimal import Decimal

import duckdb
import pandas as pd
import pytest

from fam_finance.contracts import ContractLoader
from fam_finance.writers import DuckDBWriter, WriteMode


@pytest.fixture
def in_memory_connection():
    """Create an in-memory DuckDB connection for testing."""
    conn = duckdb.connect(":memory:")
    # Create raw schema
    conn.execute("CREATE SCHEMA IF NOT EXISTS raw")
    yield conn
    conn.close()


@pytest.fixture
def contract_loader():
    """Create a contract loader for tests."""
    return ContractLoader()


@pytest.fixture
def writer():
    """Create a DuckDB writer instance."""
    return DuckDBWriter()


@pytest.fixture
def sample_budget_df():
    """Create a sample budget DataFrame."""
    return pd.DataFrame({
        "period": ["2026-09", "2026-09", "2026-10"],
        "category": ["Groceries", "Transport", "Groceries"],
        "description": ["Supermarket", "Bus pass", "Supermarket"],
        "budget_amount": [Decimal("500.00"), Decimal("150.00"), Decimal("520.00")],
        "notes": [None, None, None],
    })


@pytest.fixture
def sample_transactions_df():
    """Create a sample canonical transactions DataFrame."""
    return pd.DataFrame({
        "transaction_id": ["tx001", "tx002", "tx003"],
        "source": ["BBVA", "BBVA", "Revolut"],
        "account": ["account1", "account1", "joint"],
        "created_date": [
            datetime(2026, 9, 1, 10, 0, 0),
            datetime(2026, 9, 2, 11, 0, 0),
            datetime(2026, 9, 3, 12, 0, 0),
        ],
        "transaction_date": [
            datetime(2026, 9, 1, 10, 0, 0),
            datetime(2026, 9, 2, 11, 0, 0),
            datetime(2026, 9, 3, 12, 0, 0),
        ],
        "description": ["Supermarket", "Gas station", "Coffee shop"],
        "amount": [Decimal("-45.50"), Decimal("-28.75"), Decimal("-3.50")],
        "currency": ["EUR", "EUR", "EUR"],
        "source_file": ["file1.xlsx", "file1.xlsx", "file2.csv"],
        "source_period": ["2026-09", "2026-09", "2026-09"],
        "ingestion_timestamp": [
            datetime(2026, 9, 1, 12, 0, 0),
            datetime(2026, 9, 2, 12, 0, 0),
            datetime(2026, 9, 3, 12, 0, 0),
        ],
        "transaction_type": [None, None, "CARD_PAYMENT"],
        "state": [None, None, "COMPLETED"],
        "fee": [None, None, None],
        "notes": [None, None, None],
        "location": [None, None, None],
        "product": [None, None, "Current"],
    })


class TestReplaceMode:
    """Tests for REPLACE write mode."""

    def test_create_new_input_table_and_insert_data(
        self, in_memory_connection, writer, contract_loader, sample_budget_df
    ):
        """Create a new input table and insert data."""
        contract = contract_loader.load_contract("budget")

        writer.write(
            in_memory_connection,
            sample_budget_df,
            "raw.budget",
            contract,
            WriteMode.REPLACE,
        )

        # Verify table exists
        result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.budget"
        ).fetchone()

        assert result[0] == 3

    def test_replace_existing_input_table(
        self, in_memory_connection, writer, contract_loader, sample_budget_df
    ):
        """Replace an existing input table."""
        contract = contract_loader.load_contract("budget")

        # First write
        writer.write(
            in_memory_connection,
            sample_budget_df,
            "raw.budget",
            contract,
            WriteMode.REPLACE,
        )

        # Second write with different data
        new_df = pd.DataFrame({
            "period": ["2026-11"],
            "category": ["Entertainment"],
            "description": ["Streaming"],
            "budget_amount": [Decimal("200.00")],
            "notes": [None],
        })

        writer.write(
            in_memory_connection,
            new_df,
            "raw.budget",
            contract,
            WriteMode.REPLACE,
        )

        # Verify only new data is present
        result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.budget"
        ).fetchone()

        assert result[0] == 1

    def test_old_rows_disappear_after_replace(
        self, in_memory_connection, writer, contract_loader, sample_budget_df
    ):
        """Verify old rows disappear after REPLACE."""
        contract = contract_loader.load_contract("budget")

        # First write
        writer.write(
            in_memory_connection,
            sample_budget_df,
            "raw.budget",
            contract,
            WriteMode.REPLACE,
        )

        # Second write
        new_df = pd.DataFrame({
            "period": ["2026-12"],
            "category": ["Healthcare"],
            "description": ["Pharmacy"],
            "budget_amount": [Decimal("100.00")],
            "notes": [None],
        })

        writer.write(
            in_memory_connection,
            new_df,
            "raw.budget",
            contract,
            WriteMode.REPLACE,
        )

        # Verify old period is gone
        result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.budget WHERE period = '2026-09'"
        ).fetchone()

        assert result[0] == 0

    def test_new_rows_are_present_after_replace(
        self, in_memory_connection, writer, contract_loader, sample_budget_df
    ):
        """Verify new rows are present after REPLACE."""
        contract = contract_loader.load_contract("budget")

        # First write
        writer.write(
            in_memory_connection,
            sample_budget_df,
            "raw.budget",
            contract,
            WriteMode.REPLACE,
        )

        # Second write
        new_df = pd.DataFrame({
            "period": ["2026-12"],
            "category": ["Healthcare"],
            "description": ["Pharmacy"],
            "budget_amount": [Decimal("100.00")],
            "notes": [None],
        })

        writer.write(
            in_memory_connection,
            new_df,
            "raw.budget",
            contract,
            WriteMode.REPLACE,
        )

        # Verify new data is present
        result = in_memory_connection.execute(
            "SELECT * FROM raw.budget WHERE period = '2026-12'"
        ).fetchone()

        assert result is not None
        assert result[0] == "2026-12"
        assert result[1] == "Healthcare"

    def test_table_schema_comes_from_contract(
        self, in_memory_connection, writer, contract_loader, sample_budget_df
    ):
        """Verify the table schema comes from the contract."""
        contract = contract_loader.load_contract("budget")

        writer.write(
            in_memory_connection,
            sample_budget_df,
            "raw.budget",
            contract,
            WriteMode.REPLACE,
        )

        # Verify column names and types from contract
        columns = in_memory_connection.execute(
            """
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'raw' 
            AND table_name = 'budget'
            ORDER BY ordinal_position
            """
        ).fetchall()

        column_names = [col[0] for col in columns]
        assert "period" in column_names
        assert "category" in column_names
        assert "budget_amount" in column_names

    def test_failure_rolls_back_replace(
        self, in_memory_connection, writer, contract_loader, sample_budget_df
    ):
        """Verify failure rolls back and does not leave partial table."""
        contract = contract_loader.load_contract("budget")

        # First successful write
        writer.write(
            in_memory_connection,
            sample_budget_df,
            "raw.budget",
            contract,
            WriteMode.REPLACE,
        )

        original_count = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.budget"
        ).fetchone()[0]

        # Try to write invalid data (missing required column)
        invalid_df = pd.DataFrame({
            "period": ["2026-12"],
            "category": ["Healthcare"],
            "notes": [None],
            # Missing 'budget_amount' column
        })

        with pytest.raises(Exception):
            writer.write(
                in_memory_connection,
                invalid_df,
                "raw.budget",
                contract,
                WriteMode.REPLACE,
            )

        # Verify original table is intact
        result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.budget"
        ).fetchone()

        assert result[0] == original_count


class TestUpsertMode:
    """Tests for UPSERT write mode."""

    def test_create_transactions_table_on_first_write(
        self, in_memory_connection, writer, contract_loader, sample_transactions_df
    ):
        """Create raw.transactions on first write."""
        # Load canonical transaction contract
        contract = contract_loader.load_contract("canonical_transaction")

        writer.write(
            in_memory_connection,
            sample_transactions_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Verify table exists
        result = in_memory_connection.execute(
            """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'raw' 
            AND table_name = 'transactions'
            """
        ).fetchone()

        assert result is not None
        assert result[0] == "transactions"

    def test_insert_initial_transactions(
        self, in_memory_connection, writer, contract_loader, sample_transactions_df
    ):
        """Insert initial transactions."""
        contract = contract_loader.load_contract("canonical_transaction")

        writer.write(
            in_memory_connection,
            sample_transactions_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Verify all transactions are inserted
        result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.transactions"
        ).fetchone()

        assert result[0] == 3

    def test_upsert_same_transactions_no_duplicates(
        self, in_memory_connection, writer, contract_loader, sample_transactions_df
    ):
        """UPSERT the same transactions again and verify no duplicates."""
        contract = contract_loader.load_contract("canonical_transaction")

        # First write
        writer.write(
            in_memory_connection,
            sample_transactions_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Second write with same transactions
        writer.write(
            in_memory_connection,
            sample_transactions_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Verify still only 3 transactions (no duplicates)
        result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.transactions"
        ).fetchone()

        assert result[0] == 3

    def test_upsert_overlapping_transactions_updates_matched(
        self, in_memory_connection, writer, contract_loader, sample_transactions_df
    ):
        """UPSERT overlapping transactions and verify matched records are updated."""
        contract = contract_loader.load_contract("canonical_transaction")

        # First write
        writer.write(
            in_memory_connection,
            sample_transactions_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Create overlapping DataFrame with updated description
        updated_df = sample_transactions_df.copy()
        updated_df.loc[0, "description"] = "Updated Supermarket"
        updated_df = updated_df.iloc[[0]]  # Only first transaction

        # Second write
        writer.write(
            in_memory_connection,
            updated_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Verify the description was updated
        result = in_memory_connection.execute(
            "SELECT description FROM raw.transactions WHERE transaction_id = 'tx001'"
        ).fetchone()

        assert result[0] == "Updated Supermarket"

    def test_upsert_new_transactions_are_inserted(
        self, in_memory_connection, writer, contract_loader, sample_transactions_df
    ):
        """UPSERT new transactions and verify they are inserted."""
        contract = contract_loader.load_contract("canonical_transaction")

        # First write
        writer.write(
            in_memory_connection,
            sample_transactions_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Create new transactions
        new_df = pd.DataFrame({
            "transaction_id": ["tx004", "tx005"],
            "source": ["Cash", "BBVA"],
            "account": ["wallet", "account1"],
            "created_date": [
                datetime(2026, 9, 4, 13, 0, 0),
                datetime(2026, 9, 5, 14, 0, 0),
            ],
            "transaction_date": [None, datetime(2026, 9, 5, 14, 0, 0)],
            "description": ["Bakery", "Pharmacy"],
            "amount": [Decimal("-5.50"), Decimal("-12.30")],
            "currency": ["EUR", "EUR"],
            "source_file": ["cash.csv", "file3.xlsx"],
            "source_period": ["2026-09", "2026-09"],
            "ingestion_timestamp": [
                datetime(2026, 9, 4, 15, 0, 0),
                datetime(2026, 9, 5, 16, 0, 0),
            ],
            "transaction_type": [None, None],
            "state": [None, None],
            "fee": [None, None],
            "notes": ["Morning pastries", None],
            "location": ["Downtown", None],
            "product": [None, None],
        })

        # Second write
        writer.write(
            in_memory_connection,
            new_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Verify new transactions are inserted
        result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.transactions"
        ).fetchone()

        assert result[0] == 5

    def test_final_row_count_correct(
        self, in_memory_connection, writer, contract_loader, sample_transactions_df
    ):
        """Verify the final row count is correct after multiple upserts."""
        contract = contract_loader.load_contract("canonical_transaction")

        # First write: 3 transactions
        writer.write(
            in_memory_connection,
            sample_transactions_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Second write: 2 overlapping + 1 new = should still have 4 total
        mixed_df = sample_transactions_df.copy()
        # Repurpose the third row as the new transaction (tx004) so no
        # DataFrame concatenation is needed, avoiding pandas' deprecated
        # dtype inference for all-NA columns.
        new_values = {
            "transaction_id": "tx004",
            "source": "Cash",
            "account": "wallet",
            "created_date": datetime(2026, 9, 4, 13, 0, 0),
            "transaction_date": None,
            "description": "New transaction",
            "amount": Decimal("-10.00"),
            "currency": "EUR",
            "source_file": "cash.csv",
            "source_period": "2026-09",
            "ingestion_timestamp": datetime(2026, 9, 4, 15, 0, 0),
            "transaction_type": None,
            "state": None,
            "product": None,
        }
        for column, value in new_values.items():
            mixed_df.loc[2, column] = value

        writer.write(
            in_memory_connection,
            mixed_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Should have 4 total: tx001, tx002, tx003 (from first write), tx004 (new)
        result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.transactions"
        ).fetchone()

        assert result[0] == 4

    def test_transaction_id_used_as_match_key(
        self, in_memory_connection, writer, contract_loader, sample_transactions_df
    ):
        """Verify transaction_id is used as the match key."""
        contract = contract_loader.load_contract("canonical_transaction")

        # First write
        writer.write(
            in_memory_connection,
            sample_transactions_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Update a transaction with same transaction_id but different values
        updated_df = pd.DataFrame({
            "transaction_id": ["tx001"],  # Same ID
            "source": ["BBVA"],
            "account": ["account1"],
            "created_date": [datetime(2026, 9, 1, 10, 0, 0)],
            "transaction_date": [datetime(2026, 9, 1, 10, 0, 0)],
            "description": ["Completely Different Description"],
            "amount": [Decimal("-999.99")],  # Different amount
            "currency": ["EUR"],
            "source_file": ["file1.xlsx"],
            "source_period": ["2026-09"],
            "ingestion_timestamp": [datetime(2026, 9, 1, 12, 0, 0)],
            "transaction_type": [None],
            "state": [None],
            "fee": [None],
            "notes": [None],
            "location": [None],
            "product": [None],
        })

        writer.write(
            in_memory_connection,
            updated_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        # Verify: still 3 transactions, and tx001 was updated
        count_result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.transactions"
        ).fetchone()
        assert count_result[0] == 3

        # Verify tx001 values were updated
        tx_result = in_memory_connection.execute(
            "SELECT description, amount FROM raw.transactions WHERE transaction_id = 'tx001'"
        ).fetchone()
        assert tx_result[0] == "Completely Different Description"
        assert tx_result[1] == Decimal("-999.99")

    def test_failure_does_not_leave_partial_merge(
        self, in_memory_connection, writer, contract_loader, sample_transactions_df
    ):
        """Verify failure does not leave a partial merge."""
        contract = contract_loader.load_contract("canonical_transaction")

        # First successful write
        writer.write(
            in_memory_connection,
            sample_transactions_df,
            "raw.transactions",
            contract,
            WriteMode.UPSERT,
        )

        original_count = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.transactions"
        ).fetchone()[0]

        # Try to upsert invalid data (missing required column)
        invalid_df = pd.DataFrame({
            "transaction_id": ["tx004"],
            "source": ["BBVA"],
            # Missing other required columns
        })

        with pytest.raises(Exception):
            writer.write(
                in_memory_connection,
                invalid_df,
                "raw.transactions",
                contract,
                WriteMode.UPSERT,
            )

        # Verify original table is intact
        result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM raw.transactions"
        ).fetchone()

        assert result[0] == original_count
