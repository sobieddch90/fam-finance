# Project Structure

## Repository layout

The project follows this general structure:

```text
fam-finance/
├── .kiro/
│   └── steering/
├── data/
│   ├── raw/
│   │   └── YYYY-MM/
│   └── database/
├── docs/
├── src/
│   └── fam_finance/
├── tests/
├── pyproject.toml
└── README.md
```

## Source code

Application code belongs under:

`src/fam_finance/`

Tests belong under:

`tests/`

Documentation belongs under:

`docs/`

## Raw data

Raw source files belong under:

`data/raw/YYYY-MM/`

The original source files must not be modified by the ingestion process.

Raw data is local runtime data and must not be committed to Git.

## Database

The DuckDB database belongs at:

`data/database/fam_finance.duckdb`

The database is local runtime data and must not be committed to Git.

The database file must be created by the application/runtime rather than manually committed to the repository.

## Transformation layers

The analytical architecture follows the dbt convention:

1. staging
2. intermediate
3. marts

These are logical transformation layers.

They should be implemented as database schemas/models rather than as physical directories under `data/`.

Do not create physical directories for `staging`, `intermediate`, or `marts` under `data/` unless explicitly required by the architecture.

## Data directory

The `data/` directory contains local runtime data.

Expected structure:

```text
data/
├── raw/
│   └── YYYY-MM/
└── database/
    └── fam_finance.duckdb
```

The project does not use `.gitkeep` files for empty data directories.

The application should create required directories when necessary.

## Generated files

Do not commit generated or local runtime files, including:

- Python bytecode
- Python cache directories
- pytest cache
- Ruff cache
- virtual environments
- DuckDB database files
- DuckDB temporary files
- raw financial data
- processed/generated data
- temporary files
- local environment files
- secrets or credentials

The repository `.gitignore` is the authoritative mechanism for excluding these files from Git.

## Configuration

Project configuration belongs in:

`pyproject.toml`

Do not introduce `requirements.txt`.

Python dependencies must be managed through `pyproject.toml`.

Environment-specific configuration belongs in environment files such as:

`.env`

The `.env` file must not be committed.

Only `.env.example` may be committed as a template.

## Package structure

The Python package uses the `src` layout:

```text
src/
└── fam_finance/
    └── __init__.py
```

New application modules should be created inside `src/fam_finance/`.

Avoid placing application code directly in the repository root.

## Tests structure

Tests belong under:

`tests/`

Tests should mirror the logical responsibilities of the application where practical.

For example:

```text
tests/
├── test_project_setup.py
├── test_config.py
├── test_database.py
├── test_ingestion.py
└── test_pipeline.py
```

The exact test structure may evolve as the implementation grows.

## Separation of responsibilities

Keep the following responsibilities separated:

- configuration
- database connectivity
- database initialization
- source discovery
- file reading
- data ingestion
- database writing
- pipeline orchestration
- analytical transformation

Do not place unrelated responsibilities into a single module when doing so makes the code harder to test or maintain.

## Architecture boundaries

Python is responsible for application logic such as:

- configuration
- source discovery
- file ingestion
- file reading
- database interaction
- pipeline orchestration

dbt is responsible for analytical transformations once dbt is configured:

- staging models
- intermediate models
- marts
- analytical data tests

Do not duplicate transformation logic between Python and dbt without an explicit architectural reason.

## Documentation

Existing documentation under `docs/` is authoritative for project requirements and architecture.

Before making changes that affect architecture or data modeling, review the relevant documentation.

Do not silently modify architectural decisions through implementation changes.

If implementation reveals a conflict with the documented architecture, raise the conflict and propose a change before proceeding.