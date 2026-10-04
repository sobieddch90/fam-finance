"""File discovery for raw transaction files and managed inputs."""

import re
from dataclasses import dataclass
from pathlib import Path

from fam_finance.path_utils import get_project_root


@dataclass
class DiscoveredFile:
    """
    Represents a discovered input file.

    Attributes:
        file_path: Absolute path to the file.
        file_type: Type of file ('raw_transaction' or 'managed_input').
        period: Period directory for raw files (e.g., '2026-08'), None for managed inputs.
        file_extension: File extension (e.g., '.xlsx', '.csv').
        file_name: Name of the file without extension.
        source: Source parsed from a transaction filename, if applicable.
        account: Account parsed from a transaction filename, if applicable.
        filename_period: Descriptive YYYYMM period parsed from a transaction filename.
        sequence: Sequence parsed from a transaction filename.
    """

    file_path: Path
    file_type: str
    period: str | None
    file_extension: str
    file_name: str
    source: str | None = None
    account: str | None = None
    filename_period: str | None = None
    sequence: int | None = None

    def __repr__(self) -> str:
        """Return string representation of discovered file."""
        period_str = f", period={self.period}" if self.period else ""
        source_str = f", source={self.source}" if self.source else ""
        account_str = f", account={self.account}" if self.account else ""
        return (
            f"DiscoveredFile(file_name='{self.file_name}', "
            f"file_type='{self.file_type}'{period_str}{source_str}{account_str}, "
            f"extension='{self.file_extension}')"
        )


class FileDiscovery:
    """
    Discovers supported input files from raw and managed input directories.
    """

    SUPPORTED_EXTENSIONS = {".csv", ".xlsx"}
    VALID_ENVIRONMENTS = {"dev", "prod"}
    _TRANSACTION_FILENAME_PATTERN = re.compile(
        r"^(?P<source>[^-]+)-(?P<account>[^-]+)-(?P<period>\d{6})-"
        r"(?P<sequence>[1-9]\d*)$"
    )

    def __init__(
        self, project_root: Path | None = None, environment: str = "dev"
    ) -> None:
        """
        Initialize file discovery.

        Args:
            project_root: Optional project root path. If None, uses get_project_root().
            environment: Environment to use ('dev' or 'prod'). Defaults to 'dev'.

        Raises:
            ValueError: If environment is not 'dev' or 'prod'.
        """
        if environment not in self.VALID_ENVIRONMENTS:
            raise ValueError(
                f"Invalid environment '{environment}'. Must be one of: "
                f"{', '.join(sorted(self.VALID_ENVIRONMENTS))}"
            )

        if project_root is None:
            project_root = get_project_root()

        self.project_root = project_root
        self.environment = environment

        # Build environment-specific paths
        data_dir = project_root / "data" / environment
        self.raw_dir = data_dir / "raw"
        self.input_dir = data_dir / "input"
        self.cash_dir = data_dir / "raw" / "cash"

    def discover_raw_files(self, period: str | None = None) -> list[DiscoveredFile]:
        """
        Discover raw transaction files in the environment-specific raw directory.

        Args:
            period: Optional period filter (e.g., '2026-08').
                   If provided, only files from that period are discovered.
                   If None, all periods are discovered.

        Returns:
            List of discovered raw transaction files.
        """
        discovered_files = []

        if not self.raw_dir.exists():
            return discovered_files

        # If specific period requested, only search that directory
        if period:
            period_dirs = [self.raw_dir / period] if (self.raw_dir / period).exists() else []
        else:
            # Discover all YYYY-MM subdirectories
            period_dirs = [
                d for d in self.raw_dir.iterdir() if d.is_dir() and self._is_period_dir(d)
            ]

        for period_dir in period_dirs:
            period_name = period_dir.name

            # Find all supported files in the period directory
            for file_path in period_dir.iterdir():
                if file_path.is_file() and file_path.suffix in self.SUPPORTED_EXTENSIONS:
                    source, account, filename_period, sequence = self._parse_transaction_filename(
                        file_path
                    )
                    discovered_files.append(
                        DiscoveredFile(
                            file_path=file_path,
                            file_type="raw_transaction",
                            period=period_name,
                            file_extension=file_path.suffix,
                            file_name=file_path.stem,
                            source=source,
                            account=account,
                            filename_period=filename_period,
                            sequence=sequence,
                        )
                    )

        return sorted(discovered_files, key=lambda f: (f.period or "", f.file_name))

    def discover_managed_input(self, input_name: str) -> DiscoveredFile | None:
        """
        Discover a specific managed input file.

        Args:
            input_name: Name of the input file (without extension).

        Returns:
            DiscoveredFile if found, None otherwise.
        """
        if not self.input_dir.exists():
            return None

        # Try each supported extension
        for ext in self.SUPPORTED_EXTENSIONS:
            file_path = self.input_dir / f"{input_name}{ext}"
            if file_path.exists() and file_path.is_file():
                return DiscoveredFile(
                    file_path=file_path,
                    file_type="managed_input",
                    period=None,
                    file_extension=ext,
                    file_name=input_name,
                )

        return None

    def discover_all_managed_inputs(self) -> list[DiscoveredFile]:
        """
        Discover all managed input files.

        Returns:
            List of discovered managed input files.
        """
        discovered_files = []

        if not self.input_dir.exists():
            return discovered_files

        for file_path in self.input_dir.iterdir():
            if file_path.is_file() and file_path.suffix in self.SUPPORTED_EXTENSIONS:
                discovered_files.append(
                    DiscoveredFile(
                        file_path=file_path,
                        file_type="managed_input",
                        period=None,
                        file_extension=file_path.suffix,
                        file_name=file_path.stem,
                    )
                )

        return sorted(discovered_files, key=lambda f: f.file_name)

    def discover_cash(self, year: int) -> DiscoveredFile | None:
        """
        Discover Cash file for a specific year.

        Args:
            year: Year to discover (e.g., 2026).

        Returns:
            DiscoveredFile if found, None otherwise.
        """
        if not self.cash_dir.exists():
            return None

        # Try each supported extension
        for ext in self.SUPPORTED_EXTENSIONS:
            file_path = self.cash_dir / f"{year}{ext}"
            if file_path.exists() and file_path.is_file():
                return DiscoveredFile(
                    file_path=file_path,
                    file_type="raw_transaction",
                    period=str(year),  # Use year as period for Cash
                    file_extension=ext,
                    file_name=str(year),
                )

        return None

    def list_periods(self) -> list[str]:
        """
        List all available periods in the raw directory.

        Returns:
            List of period names (e.g., ['2026-07', '2026-08']).
        """
        if not self.raw_dir.exists():
            return []

        period_dirs = [
            d.name for d in self.raw_dir.iterdir() if d.is_dir() and self._is_period_dir(d)
        ]

        return sorted(period_dirs)

    @staticmethod
    def _is_period_dir(path: Path) -> bool:
        """
        Check if a directory name matches the YYYY-MM period format.

        Args:
            path: Directory path to check.

        Returns:
            True if the directory name is a valid period format.
        """
        name = path.name
        if len(name) != 7:
            return False

        if name[4] != "-":
            return False

        year_part = name[:4]
        month_part = name[5:7]

        try:
            year = int(year_part)
            month = int(month_part)
            return 2000 <= year <= 2100 and 1 <= month <= 12
        except ValueError:
            return False

    @classmethod
    def _parse_transaction_filename(cls, file_path: Path) -> tuple[str, str, str, int]:
        """Parse a source transaction filename without validating business rules."""
        match = cls._TRANSACTION_FILENAME_PATTERN.fullmatch(file_path.stem)
        if match is None:
            raise ValueError(
                f"Invalid transaction filename '{file_path.name}'. Expected "
                "<source>-<account>-<YYYYMM>-<sequence>.<extension>."
            )

        filename_period = match.group("period")
        year = int(filename_period[:4])
        month = int(filename_period[4:])
        if not 2000 <= year <= 2100 or not 1 <= month <= 12:
            raise ValueError(
                f"Invalid transaction filename period '{filename_period}' in "
                f"'{file_path.name}'. Expected a valid YYYYMM value."
            )

        return (
            match.group("source"),
            match.group("account"),
            filename_period,
            int(match.group("sequence")),
        )
