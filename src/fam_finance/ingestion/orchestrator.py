"""Ingestion orchestration for Fam-Finance datasets."""

import uuid
from datetime import datetime

from fam_finance.accounts import AccountResolver
from fam_finance.config import get_active_environment
from fam_finance.contracts import ContractLoader
from fam_finance.database import get_connection
from fam_finance.discovery import DiscoveredFile, FileDiscovery
from fam_finance.ingestion.pipeline import ingest_file_with_contract
from fam_finance.metadata import (
    complete_ingestion_run,
    create_ingestion_runs_table,
    fail_ingestion_run,
    start_ingestion_run,
)
from fam_finance.writers import DuckDBWriter, WriteMode


class IngestionOrchestrator:
    """
    Orchestrator for coordinating ingestion workflows.

    Manages the complete ingestion lifecycle:
    - File discovery
    - Contract loading
    - Ingestion pipeline execution
    - DuckDB writing
    - Metadata tracking
    """

    def __init__(self, currency: str = "EUR"):
        """
        Initialize the orchestrator.

        Args:
            currency: Default currency for transactions.
        """
        self.currency = currency
        self.discovery = FileDiscovery(
            environment=get_active_environment()
        )
        self.account_resolver = AccountResolver()
        self.loader = ContractLoader()
        self.writer = DuckDBWriter()

    def ingest_managed_input(self, dataset_id: str) -> None:
        """
        Ingest a single managed input dataset.

        Args:
            dataset_id: Dataset identifier (e.g., "budget", "income").

        Raises:
            FileNotFoundError: If file not found.
            Exception: If ingestion fails.
        """
        # Discover file
        discovered = self.discovery.discover_managed_input(dataset_id)
        if discovered is None:
            raise FileNotFoundError(
                f"Managed input file not found: {dataset_id}"
            )

        # Load contract
        contract = self.loader.load_contract(dataset_id)

        # Get database connection
        conn = get_connection()

        try:
            # Create metadata table if needed
            create_ingestion_runs_table(conn)

            # Generate run ID
            run_id = self._generate_run_id()

            # Start metadata run
            start_ingestion_run(
                conn,
                run_id=run_id,
                dataset_id=dataset_id,
                dataset_type="input",
                source=dataset_id,  # Use dataset_id as source for managed inputs
                file_path=str(discovered.file_path),
                started_at=datetime.now(),
            )

            # Read and process file
            # For managed inputs, we don't canonicalize - just read and validate
            from fam_finance.readers import CsvReader, ExcelReader
            from fam_finance.validation import InputValidator

            reader = (
                ExcelReader()
                if contract.file_format == "excel"
                else CsvReader()
            )
            df = reader.read(discovered.file_path, contract)

            validator = InputValidator()
            validator.validate_all(discovered.file_path, contract, df)

            # Determine destination table
            table_name = f"raw.{dataset_id}"

            # Write using REPLACE mode
            self.writer.write(
                conn,
                df,
                table_name,
                contract,
                WriteMode.REPLACE,
            )

            # Complete metadata
            complete_ingestion_run(
                conn,
                run_id=run_id,
                completed_at=datetime.now(),
                records_read=len(df),
                records_loaded=len(df),
            )

            print(f"✓ Ingested {dataset_id}: {len(df)} records")

        except Exception as e:
            # Mark as failed
            try:
                fail_ingestion_run(
                    conn,
                    run_id=run_id,
                    completed_at=datetime.now(),
                    error_message=str(e),
                    records_read=0,
                    records_loaded=0,
                )
            except Exception:
                pass  # run_id might not exist if early failure

            raise Exception(f"Failed to ingest {dataset_id}: {str(e)}") from e

        finally:
            conn.close()

    def ingest_inputs(self) -> None:
        """
        Ingest all four required managed inputs with preflight check.

        Required inputs: budget, income, category_rules, family_members

        Raises:
            FileNotFoundError: If any required file is missing.
            Exception: If ingestion fails.
        """
        required_inputs = ["budget", "income", "category_rules", "family_members"]

        # Preflight: verify ALL files exist
        missing = []
        for dataset_id in required_inputs:
            discovered = self.discovery.discover_managed_input(dataset_id)
            if discovered is None:
                missing.append(dataset_id)

        if missing:
            missing_str = ", ".join(missing)
            raise FileNotFoundError(
                f"Required managed input files not found: {missing_str}"
            )

        # All files exist, process them sequentially
        for dataset_id in required_inputs:
            self.ingest_managed_input(dataset_id)

    def ingest_transactions_source(self, source: str, period: str) -> None:
        """
        Ingest transactions from a specific source (BBVA or Revolut).

        Args:
            source: Source name (for example, "BBVA" or "Revolut").
            period: Period in YYYY-MM format.

        Raises:
            FileNotFoundError: If file not found.
            Exception: If ingestion fails.
        """
        # Discover files for period
        raw_files = self.discovery.discover_raw_files(period=period)

        matching_files = [
            discovered
            for discovered in raw_files
            if discovered.source and discovered.source.lower() == source.lower()
        ]
        if not matching_files:
            raise FileNotFoundError(
                f"Transaction file not found for {source} in period {period}"
            )

        for discovered in matching_files:
            if discovered.account is None:
                raise ValueError(
                    f"Transaction file {discovered.file_name} is missing an account"
                )

            account = self.account_resolver.resolve_account(discovered.account)

            if not self.account_resolver.is_valid_source_account(
                    discovered.source, account
            ):
                raise ValueError(
                    "Invalid source/account combination: "
                    f"{discovered.source}/{discovered.account}"
                )

            contract = self.loader.get_contract_by_source(discovered.source)
            if contract is None:
                raise ValueError(f"No source contract configured for {discovered.source}")

            self._ingest_transaction_file(
                discovered,
                contract,
                account=account,
                source_period=discovered.period or period,
            )

    def ingest_transactions(self, period: str) -> None:
        """
        Ingest transactions from BBVA and Revolut for a period.

        Missing sources are skipped (not an error).
        Present sources that fail stop the group.

        Args:
            period: Period in YYYY-MM format.

        Raises:
            Exception: If a present source fails.
        """
        sources = ["BBVA", "Revolut"]

        for source in sources:
            try:
                self.ingest_transactions_source(source, period)
            except FileNotFoundError:
                # Source missing is OK - skip it
                print(f"⊘ Skipped {source} ({period}): file not found")
                continue
            except Exception:
                # Present source failed - propagate error
                raise

    def ingest_cash(self, year: int | None = None) -> None:
        """
        Ingest Cash transactions for a specific year.

        Args:
            year: Year to ingest. If None, uses current year.

        Raises:
            Exception: If ingestion fails (missing file is not an error).
        """
        if year is None:
            year = datetime.now().year

        # Discover Cash file
        discovered = self.discovery.discover_cash(year)
        if discovered is None:
            print(f"⊘ Skipped Cash ({year}): file not found")
            return

        # Cash uses a dedicated logical account context and annual discovery.
        contract = self.loader.load_contract("cash_transactions")
        self._ingest_transaction_file(
            discovered,
            contract,
            account="cash",
            source_period=str(year),
        )

    def ingest_all(self, period: str) -> None:
        """
        Ingest all datasets in order: inputs → transactions → cash.

        Args:
            period: Period in YYYY-MM format for transactions.

        Raises:
            Exception: If any step fails.
        """
        print("=== Starting full ingestion ===")

        # Step 1: Inputs
        print("\n--- Step 1: Managed Inputs ---")
        self.ingest_inputs()

        # Step 2: Transactions
        print("\n--- Step 2: Transactions ---")
        self.ingest_transactions(period)

        # Step 3: Cash
        print("\n--- Step 3: Cash ---")
        self.ingest_cash(datetime.strptime(period, "%Y-%m").year)

        print("\n=== Full ingestion complete ===")

    @staticmethod
    def _generate_run_id() -> str:
        """Generate a unique run ID."""
        return str(uuid.uuid4())

    def _ingest_transaction_file(
        self,
        discovered: DiscoveredFile,
        contract,
        account: str,
        source_period: str,
    ) -> None:
        """Canonicalize, persist, and record one discovered transaction file."""
        conn = get_connection()
        run_id = self._generate_run_id()

        try:
            create_ingestion_runs_table(conn)
            start_ingestion_run(
                conn,
                run_id=run_id,
                dataset_id=contract.dataset_id,
                dataset_type="transaction",
                source=contract.source or "Cash",
                file_path=str(discovered.file_path),
                started_at=datetime.now(),
            )

            canonical_df = ingest_file_with_contract(
                discovered.file_path,
                contract,
                account=account,
                currency=self.currency,
                source_period=source_period,
            )

            self.writer.write(
                conn,
                canonical_df,
                "raw.transactions",
                self._load_canonical_contract(),
                WriteMode.UPSERT,
            )
            complete_ingestion_run(
                conn,
                run_id=run_id,
                completed_at=datetime.now(),
                records_read=len(canonical_df),
                records_loaded=len(canonical_df),
            )
            print(
                f"✓ Ingested {contract.source} ({account or source_period}): "
                f"{len(canonical_df)} transactions"
            )
        except Exception as exc:
            fail_ingestion_run(
                conn,
                run_id=run_id,
                completed_at=datetime.now(),
                error_message=str(exc),
            )
            raise Exception(f"Failed to ingest {discovered.file_name}: {exc}") from exc
        finally:
            conn.close()

    @staticmethod
    def _load_canonical_contract():
        """Load canonical transaction contract."""
        from fam_finance.canonical.models import load_canonical_contract

        return load_canonical_contract()
