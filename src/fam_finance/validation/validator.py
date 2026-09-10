"""Input validation for data files."""

from pathlib import Path

import pandas as pd

from fam_finance.contracts import DataContract


class ValidationError(Exception):
    """Exception raised when input validation fails."""

    pass


class InputValidator:
    """
    Validates input data against data contracts.

    Performs structural and basic content validation to ensure files
    comply with their contracts before loading into DuckDB.
    """

    def validate_file_structure(
        self, file_path: Path, contract: DataContract, df: pd.DataFrame
    ) -> None:
        """
        Validate that a DataFrame conforms to its data contract structure.

        Args:
            file_path: Path to the file being validated (for error messages).
            contract: Data contract to validate against.
            df: DataFrame to validate.

        Raises:
            ValidationError: If validation fails.
        """
        # Validate required columns are present
        required_columns = contract.get_required_source_columns()
        missing_columns = [col for col in required_columns if col not in df.columns]

        if missing_columns:
            raise ValidationError(
                f"File {file_path.name} is missing required columns: {missing_columns}. "
                f"Contract: {contract.dataset_id}"
            )

        # Validate minimum row count
        min_rows = contract.validation.get("min_rows", 0)
        if len(df) < min_rows:
            raise ValidationError(
                f"File {file_path.name} has {len(df)} rows, "
                f"but contract requires at least {min_rows} rows. "
                f"Contract: {contract.dataset_id}"
            )

        # Check for completely empty required columns
        for col_def in contract.required_columns:
            col_name = col_def["source_name"]
            if col_name in df.columns:
                # Check if column is entirely null
                if df[col_name].isna().all():
                    raise ValidationError(
                        f"Required column '{col_name}' in file {file_path.name} "
                        f"contains only null values. Contract: {contract.dataset_id}"
                    )

    def validate_file_extension(self, file_path: Path, contract: DataContract) -> None:
        """
        Validate that the file extension matches the contract expectation.

        Args:
            file_path: Path to the file being validated.
            contract: Data contract to validate against.

        Raises:
            ValidationError: If the file extension does not match.
        """
        expected_ext = contract.file_extension
        actual_ext = file_path.suffix

        if actual_ext != expected_ext:
            raise ValidationError(
                f"File {file_path.name} has extension '{actual_ext}', "
                f"but contract expects '{expected_ext}'. "
                f"Contract: {contract.dataset_id}"
            )

    def validate_unique_fields(
            self, file_path: Path, contract: DataContract, df: pd.DataFrame
    ) -> None:
        """
        Validate uniqueness constraints defined in the contract.

        Args:
            file_path: Path to the file being validated.
            contract: Data contract to validate against.
            df: DataFrame to validate.

        Raises:
            ValidationError: If uniqueness constraints are violated.
        """
        validation = contract.validation

        # Validate individual field uniqueness.
        unique_fields = validation.get("unique_fields", [])

        for field in unique_fields:
            if field in df.columns:
                duplicates = df[field].duplicated()
                if duplicates.any():
                    duplicate_values = df[duplicates][field].unique()
                    raise ValidationError(
                        f"File {file_path.name} has duplicate values in unique field '{field}': "
                        f"{duplicate_values[:5]}... "
                        f"Contract: {contract.dataset_id}"
                    )

        # Validate composite uniqueness constraints.
        unique_together = validation.get("unique_together", [])

        for fields in unique_together:
            missing_fields = [field for field in fields if field not in df.columns]
            if missing_fields:
                continue

            duplicates = df.duplicated(subset=fields)
            if duplicates.any():
                duplicate_values = df.loc[duplicates, fields].drop_duplicates()
                raise ValidationError(
                    f"File {file_path.name} has duplicate combinations in unique fields "
                    f"{fields}: {duplicate_values.head(5).to_dict('records')}... "
                    f"Contract: {contract.dataset_id}"
                )

    def validate_accepted_values(
        self, file_path: Path, contract: DataContract, df: pd.DataFrame
    ) -> None:
        """
        Validate that column values match accepted values defined in the contract.

        Args:
            file_path: Path to the file being validated.
            contract: Data contract to validate against.
            df: DataFrame to validate.

        Raises:
            ValidationError: If column values are not in the accepted list.
        """
        validation = contract.validation

        # Check various accepted value lists defined in the contract
        accepted_value_rules = [
            ("accepted_expense_types", "expense_type"),
            ("accepted_need_want", "need_want"),
            ("accepted_member_types", "member_type"),
            ("accepted_income_types", "type"),
            ("accepted_match_types", "match_type"),
            ("accepted_states", "state"),
        ]

        for rule_name, column_name in accepted_value_rules:
            if rule_name in validation and column_name in df.columns:
                accepted_values = validation[rule_name]
                invalid_values = df[~df[column_name].isin(accepted_values)][column_name].unique()
                invalid_values = invalid_values[~pd.isna(invalid_values)]  # Exclude NaN

                if len(invalid_values) > 0:
                    raise ValidationError(
                        f"File {file_path.name} has invalid values in column '{column_name}': "
                        f"{invalid_values}. "
                        f"Expected one of: {accepted_values}. "
                        f"Contract: {contract.dataset_id}"
                    )

    def validate_all(self, file_path: Path, contract: DataContract, df: pd.DataFrame) -> None:
        """
        Perform all validation checks on a DataFrame.

        Args:
            file_path: Path to the file being validated.
            contract: Data contract to validate against.
            df: DataFrame to validate.

        Raises:
            ValidationError: If any validation check fails.
        """
        self.validate_file_extension(file_path, contract)
        self.validate_file_structure(file_path, contract, df)
        self.validate_unique_fields(file_path, contract, df)
        self.validate_accepted_values(file_path, contract, df)
