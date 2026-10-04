"""Command-line interface for Fam-Finance ingestion."""

import argparse
import sys

from fam_finance.ingestion.orchestrator import IngestionOrchestrator
from fam_finance.pipeline.run import run_pipeline


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Fam-Finance data ingestion CLI",
        prog="fam-finance",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Main command: run
    run_parser = subparsers.add_parser(
        "run", help="Run complete pipeline (ingest + dbt build)"
    )
    run_parser.add_argument(
        "--period", help="Period in YYYY-MM format (optional)"
    )

    # Main command: ingest
    ingest_parser = subparsers.add_parser("ingest", help="Ingest data")
    ingest_subparsers = ingest_parser.add_subparsers(
        dest="dataset", help="Dataset to ingest"
    )

    # Individual managed inputs
    ingest_subparsers.add_parser("budget", help="Ingest budget data")
    ingest_subparsers.add_parser("income", help="Ingest income data")
    ingest_subparsers.add_parser(
        "category_rules", help="Ingest category rules"
    )
    ingest_subparsers.add_parser(
        "family_members", help="Ingest family members"
    )

    # All inputs
    ingest_subparsers.add_parser("inputs", help="Ingest all managed inputs")

    # BBVA
    bbva_parser = ingest_subparsers.add_parser(
        "bbva", help="Ingest BBVA transactions"
    )
    bbva_parser.add_argument(
        "--period", required=True, help="Period in YYYY-MM format"
    )

    # Revolut
    revolut_parser = ingest_subparsers.add_parser(
        "revolut", help="Ingest Revolut transactions"
    )
    revolut_parser.add_argument(
        "--period", required=True, help="Period in YYYY-MM format"
    )

    # Transactions (BBVA + Revolut)
    transactions_parser = ingest_subparsers.add_parser(
        "transactions", help="Ingest all transactions for a period"
    )
    transactions_parser.add_argument(
        "--period", required=True, help="Period in YYYY-MM format"
    )

    # Cash
    ingest_subparsers.add_parser("cash", help="Ingest cash transactions")

    # All
    all_parser = ingest_subparsers.add_parser(
        "all", help="Ingest all datasets"
    )
    all_parser.add_argument(
        "--period", required=True, help="Period in YYYY-MM format"
    )

    # Parse arguments
    args = parser.parse_args()

    # Validate command structure
    if args.command is None:
        parser.print_help()
        sys.exit(1)

    # Handle run command
    if args.command == "run":
        try:
            exit_code = run_pipeline(period=args.period)
            sys.exit(exit_code)
        except Exception as e:
            print(f"Error: {str(e)}", file=sys.stderr)
            sys.exit(1)

    # Validate ingest command structure
    if args.command != "ingest":
        parser.print_help()
        sys.exit(1)

    if not args.dataset:
        ingest_parser.print_help()
        sys.exit(1)

    # Create orchestrator
    orchestrator = IngestionOrchestrator()

    # Execute command
    try:
        if args.dataset == "budget":
            orchestrator.ingest_managed_input("budget")

        elif args.dataset == "income":
            orchestrator.ingest_managed_input("income")

        elif args.dataset == "category_rules":
            orchestrator.ingest_managed_input("category_rules")

        elif args.dataset == "family_members":
            orchestrator.ingest_managed_input("family_members")

        elif args.dataset == "inputs":
            orchestrator.ingest_inputs()

        elif args.dataset == "bbva":
            orchestrator.ingest_transactions_source("bbva", args.period)

        elif args.dataset == "revolut":
            orchestrator.ingest_transactions_source("revolut", args.period)

        elif args.dataset == "transactions":
            orchestrator.ingest_transactions(args.period)

        elif args.dataset == "cash":
            orchestrator.ingest_cash()

        elif args.dataset == "all":
            orchestrator.ingest_all(args.period)

        else:
            print(f"Error: Unknown dataset '{args.dataset}'")
            sys.exit(1)

        # Success
        sys.exit(0)

    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
