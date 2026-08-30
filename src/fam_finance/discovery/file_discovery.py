"""File discovery for raw transaction files and managed inputs."""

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
    """

    file_path: Path
    file_type: str
    period: str | None
    file_extension: str
    file_name: str

    def __repr__(self) -> str:
        """Return string representation of discovered file."""
        period_str = f", period={self.period}" if self.period else ""
        return (
            f"DiscoveredFile(file_name='{self.file_name}', "
            f"file_type='{self.file_type}'{period_str}, "
            f"extension='{self.file_extension}')"
        )


class FileDiscovery:
    """
    Discovers supported input files from raw and managed input directories.
    """

    SUPPORTED_EXTENSIONS = {".csv", ".xlsx"}
    RAW_DIR = "data/raw"
    INPUT_DIR = "data/input"

    def __init__(self, project_root: Path | None = None) -> None:
        """
        Initialize file discovery.

        Args:
            project_root: Optional project root path. If None, uses get_project_root().
        """
        if project_root is None:
            project_root = get_project_root()

        self.project_root = project_root
        self.raw_dir = project_root / self.RAW_DIR
        self.input_dir = project_root / self.INPUT_DIR

    def discover_raw_files(self, period: str | None = None) -> list[DiscoveredFile]:
        """
        Discover raw transaction files in the data/raw directory.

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
                    discovered_files.append(
                        DiscoveredFile(
                            file_path=file_path,
                            file_type="raw_transaction",
                            period=period_name,
                            file_extension=file_path.suffix,
                            file_name=file_path.stem,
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
