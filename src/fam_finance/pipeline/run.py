"""Pipeline orchestration for fam-finance run command."""

import subprocess
import sys

from fam_finance.ingestion.orchestrator import IngestionOrchestrator
from fam_finance.path_utils import get_project_root


def run_pipeline(period: str | None = None) -> int:
    """
    Execute the complete fam-finance pipeline: ingestion + dbt build.

    Args:
        period: Optional period in YYYY-MM format to limit ingestion.

    Returns:
        int: Exit code (0 for success, non-zero for failure).
    """
    from fam_finance.config import get_active_environment, get_database_path

    print("[RUN] Starting fam-finance run")

    # Resolve and display the active environment and database path so the
    # operator can confirm which database will be written to before any
    # mutations occur.
    try:
        _environment = get_active_environment()
        _db_path = get_database_path()
    except ValueError as e:
        print(f"[RUN] Configuration error: {e}", file=sys.stderr)
        return 1

    print(f"[RUN] Environment : {_environment}")
    print(f"[RUN] Database    : {_db_path}")

    # Step 1: Ingestion
    print("[RUN] Ingestion started")
    try:
        _run_ingestion(period)
        print("[RUN] Ingestion completed successfully")
    except Exception as e:
        print(f"[RUN] Ingestion failed: {str(e)}", file=sys.stderr)
        return 1

    # Step 2: dbt build
    print("[RUN] dbt build started")
    try:
        _run_dbt_build()
        print("[RUN] dbt build completed successfully")
    except Exception as e:
        print(f"[RUN] dbt build failed: {str(e)}", file=sys.stderr)
        return 1

    print("[RUN] fam-finance run completed successfully")
    return 0


def _run_ingestion(period: str | None) -> None:
    """
    Execute the ingestion stage.

    Args:
        period: Optional period in YYYY-MM format.

    Raises:
        Exception: If ingestion fails.
    """
    orchestrator = IngestionOrchestrator()

    if period:
        # Ingest with period constraint
        orchestrator.ingest_all(period)
    else:
        # Without period, we can't run transactions/BBVA/Revolut
        # So we only ingest inputs and cash
        orchestrator.ingest_inputs()
        orchestrator.ingest_cash()


def _run_dbt_build() -> None:
    """
    Execute dbt build in the project's dbt directory.

    The dbt --target is set to match the active FAM_FINANCE_ENV so that
    both Python and dbt operate on the same database file.

    Raises:
        Exception: If dbt build fails.
    """
    from fam_finance.config import get_active_environment

    project_root = get_project_root()
    dbt_dir = project_root / "dbt"

    if not dbt_dir.exists():
        raise FileNotFoundError(f"dbt directory not found: {dbt_dir}")

    dbt_project_yml = dbt_dir / "dbt_project.yml"
    if not dbt_project_yml.exists():
        raise FileNotFoundError(f"dbt_project.yml not found: {dbt_project_yml}")

    environment = get_active_environment()

    # Run dbt build targeting the same environment as Python
    result = subprocess.run(
        ["dbt", "build", "--target", environment],
        cwd=dbt_dir,
        capture_output=False,
        text=True,
    )

    if result.returncode != 0:
        raise Exception(f"dbt build failed with exit code {result.returncode}")
