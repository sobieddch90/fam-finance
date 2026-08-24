# Technology Standards

## Python

- Python 3.11+
- Use the existing `pyproject.toml`.
- Do not introduce `requirements.txt`.
- Follow the existing package structure under `src/`.

## Core technologies

- Python
- DuckDB
- Pandas
- OpenPyXL
- pytest
- Ruff

## Data transformation

dbt will be used for analytical transformations.

The dbt integration has not yet been implemented.

Do not create or configure a dbt project unless explicitly requested.

## Database

DuckDB is the local analytical database.

The database file must be located at:

`data/database/fam_finance.duckdb`

The database is created by the application/runtime and must not be committed to Git.

## Dependencies

Do not add dependencies unless they are required by the task.

Before adding a dependency, explain why it is needed and prefer existing project dependencies when possible.