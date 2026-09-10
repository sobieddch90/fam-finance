# How to Run Fam-Finance

This guide covers the current Phase 3 ingestion implementation. It does not run
dbt transformations.

## 1. Prerequisites

- Python 3.11 or 3.12.
- A local checkout of this repository.

Create and activate a virtual environment, then install the project and its
development dependencies:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Verify the installed CLI and test environment:

```bash
fam-finance ingest --help
pytest
ruff check .
```

## 2. Project configuration

- `.env` is local and ignored by Git. `.env.example` currently provides the
  `ENVIRONMENT=development` template; the ingestion code does not currently
  read additional settings from it.
- `data/accounts.yml` declares allowed account/source combinations. Use generic
  development identifiers such as `personA`, `personB`, and `joint`.
- `data/data_contracts/` contains the version-controlled reader, validation,
  and canonical-schema contracts for each supported dataset.

`data/raw/`, `data/raw/cash/`, `data/input/`, and `data/database/` are local
runtime data locations. They are not automated-test fixtures and should not
contain data committed to Git.

## 3. Raw input file structure

Bank exports are stored by input-directory period:

```text
data/raw/YYYY-MM/
```

Their filenames must use:

```text
<source>-<account>-<YYYYMM>-<sequence>.<extension>
```

Examples:

```text
data/raw/2026-07/BBVA-personA-202607-1.xlsx
data/raw/2026-07/BBVA-personB-202607-1.xlsx
data/raw/2026-07/BBVA-joint-202607-1.xlsx
data/raw/2026-07/Revolut-joint-202607-1.csv
```

The directory period selects files for ingestion. The filename `YYYYMM` is
descriptive metadata and is not required to match the directory period.

Cash uses a separate annual path and does not use the bank filename convention:

```text
data/raw/cash/<year>.csv
```

Managed inputs are stored under `data/input/`. The current combined input flow
requires `budget`, `income`, `category_rules`, and `family_members` files.

## 4. Running ingestion

Use a directory period in `YYYY-MM` form for bank transactions.

| Command | What it does |
|---|---|
| `fam-finance ingest bbva --period 2026-07` | Ingests every discovered BBVA file in `data/raw/2026-07/`. |
| `fam-finance ingest revolut --period 2026-07` | Ingests every discovered Revolut file in that directory. |
| `fam-finance ingest transactions --period 2026-07` | Attempts BBVA and Revolut ingestion for the directory period; absent sources are skipped. |
| `fam-finance ingest cash` | Ingests the Cash file for the current calendar year. |
| `fam-finance ingest budget` | Replaces `raw.budget` from its managed input. |
| `fam-finance ingest income` | Replaces `raw.income` from its managed input. |
| `fam-finance ingest category_rules` | Replaces `raw.category_rules` from its managed input. |
| `fam-finance ingest family_members` | Replaces `raw.family_members` from its managed input. |
| `fam-finance ingest inputs` | Requires and ingests all four managed inputs. |
| `fam-finance ingest all --period 2026-07` | Ingests managed inputs, bank transactions, then Cash for the year `2026`. |

The current `cash` CLI command has no `--year` argument. Use `ingest all` with
a period when the Cash year should be derived from that period.

## 5. What happens during ingestion

For each bank file, the implemented flow is:

```text
Raw file
→ FileDiscovery
→ AccountResolver
→ IngestionOrchestrator
→ Reader and validation
→ Canonicalization
→ DuckDB UPSERT
→ Ingestion metadata
```

Discovery parses the source and account from the filename. The account/source
pair must be allowed by `data/accounts.yml`. Canonical transactions are written
to DuckDB using `transaction_id` as the UPSERT key, and one metadata run is
recorded for each processed file. dbt is downstream and is not required for
this ingestion test.

## 6. DuckDB inspection

The database is created at:

```text
data/database/fam_finance.duckdb
```

After an ingestion, open a Python session from the activated virtual
environment:

```bash
python
```

```python
import duckdb

con = duckdb.connect("data/database/fam_finance.duckdb", read_only=True)

con.execute("SELECT COUNT(*) FROM raw.transactions").fetchall()

con.execute("""
    SELECT source, account, COUNT(*) AS transaction_count
    FROM raw.transactions
    GROUP BY source, account
    ORDER BY source, account
""").fetchall()

con.execute("""
    SELECT transaction_id, source, account, created_date, transaction_date,
           description, amount, currency, source_file, source_period
    FROM raw.transactions
    ORDER BY created_date DESC
    LIMIT 20
""").fetchall()

con.execute("""
    SELECT run_id, dataset_id, source, file_path, status,
           records_read, records_loaded, error_message, started_at, completed_at
    FROM metadata.ingestion_runs
    ORDER BY started_at DESC
""").fetchall()

con.close()
```

## 7. First real-data validation

Validate one BBVA file before adding more files.

1. Create the target directory, for example `data/raw/2026-07/`.
2. Place one BBVA `.xlsx` export there, using a valid configured filename such
   as `BBVA-personA-202607-1.xlsx`.
3. Confirm that `personA` is present in `data/accounts.yml` and supports
   `BBVA`.
4. Run:

   ```bash
   fam-finance ingest bbva --period 2026-07
   ```

5. Confirm the command reports a successful BBVA ingestion.
6. Run the transaction-count and representative-row queries in the previous
   section. Check `source`, `account`, dates, description, amount, currency,
   `source_file`, `source_period`, and `transaction_id`.
7. Inspect `metadata.ingestion_runs` for a `SUCCESS` run associated with the
   file path.
8. Run the same command again:

   ```bash
   fam-finance ingest bbva --period 2026-07
   ```

9. Query `raw.transactions` again. The count should not increase for the same
   logical transactions because the writer UPSERTs by deterministic
   `transaction_id`.

## 8. Troubleshooting

- **Invalid transaction filename:** verify the bank filename has source,
  account, six-digit filename period, and numeric sequence.
- **Invalid source/account combination:** add or correct the generic account
  and supported source in `data/accounts.yml`.
- **No source contract configured / contract error:** inspect the matching YAML
  file under `data/data_contracts/`.
- **Managed input file not found:** place the required input under `data/input/`
  with the expected dataset filename and extension.
- **Validation failure:** compare the file columns, format, and values with its
  data contract.
- **Ingestion failure:** query `metadata.ingestion_runs` for the file's
  `status` and `error_message`.

## 9. Automated validation

Run:

```bash
pytest
ruff check .
```

The current suite reports one pandas `FutureWarning` from a writer test; it
does not cause test failure.

## 10. Current scope

Phase 3 ingestion is complete. dbt staging, intermediate transformations, and
marts are downstream Phase 4 work. This guide describes the current
implementation only.
