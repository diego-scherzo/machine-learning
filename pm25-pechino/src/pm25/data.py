"""Download and read the original hourly air quality data from Beijing."""

import csv
import hashlib
from collections.abc import Iterator
from datetime import datetime
from io import TextIOWrapper
from math import isfinite
from pathlib import Path, PurePosixPath
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile


UCI_URL = "https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip"
UCI_ARCHIVE_NAME = "beijing-multi-site-air-quality-data.zip"
UCI_ARCHIVE_SHA256 = "b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4"
STATION_ARCHIVE_NAME = "PRSA2017_Data_20130301-20170228.zip"
STATION_ARCHIVE_SHA256 = "d1b9261c54132f04c374f762f1e5e512af19f95c95fd6bfa1e8ac7e927e3b0b8"
# UCI documents hourly coverage from March 1, 2013 through February 28, 2017.
STATION_CALENDAR_START = datetime(2013, 3, 1)
STATION_CALENDAR_END = datetime(2017, 2, 28, 23)


def observation_time(row: dict[str, str]) -> datetime:
    """Construct the recorded local hour from the original CSV fields."""
    return datetime(int(row["year"]), int(row["month"]), int(row["day"]), int(row["hour"]))


def pm25_value(value: str) -> float | None:
    """Interpret a raw PM2.5 field without changing the source row."""
    if value in ("NA", ""):
        return None
    concentration = float(value)
    if not isfinite(concentration) or concentration < 0:
        raise ValueError(f"Invalid PM2.5 measurement {value!r}.")
    return concentration


def verify_sha256(path: Path, expected_digest: str) -> None:
    """Raise an error if the archive differs from the pinned UCI release."""
    with path.open("rb") as archive_file:
        actual_digest = hashlib.file_digest(archive_file, "sha256").hexdigest()

    if actual_digest != expected_digest:
        raise ValueError(
            f"Unexpected SHA-256 for {path}. Expected {expected_digest}, got {actual_digest}."
        )


def prepare_station_archive(directory: Path) -> Path:
    """Return a verified local copy of the original station archive."""
    archive_path = directory / STATION_ARCHIVE_NAME
    if archive_path.exists():
        verify_sha256(archive_path, STATION_ARCHIVE_SHA256)
        return archive_path

    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as temporary_directory:
        staging_dir = Path(temporary_directory)
        uci_archive = directory / UCI_ARCHIVE_NAME
        if not uci_archive.exists():
            uci_archive = staging_dir / UCI_ARCHIVE_NAME
            with urlopen(UCI_URL, timeout=60) as response, uci_archive.open("wb") as archive_file:
                copyfileobj(response, archive_file)
        verify_sha256(uci_archive, UCI_ARCHIVE_SHA256)

        staged_archive = staging_dir / STATION_ARCHIVE_NAME
        with (
            ZipFile(uci_archive) as bundle,
            bundle.open(STATION_ARCHIVE_NAME) as source,
            staged_archive.open("wb") as destination,
        ):
            copyfileobj(source, destination)
        verify_sha256(staged_archive, STATION_ARCHIVE_SHA256)
        staged_archive.replace(archive_path)

    return archive_path


def iter_station_rows(archive_path: Path) -> Iterator[dict[str, str]]:
    """Yield the source CSV rows in filename order, with field values as strings."""
    with ZipFile(archive_path) as archive:
        station_files = sorted(
            name
            for name in archive.namelist()
            if PurePosixPath(name).name.startswith("PRSA_Data_") and name.endswith(".csv")
        )
        columns = None
        for name in station_files:
            with (
                archive.open(name) as binary_file,
                TextIOWrapper(binary_file, encoding="utf-8-sig", newline="") as text_file,
            ):
                reader = csv.reader(text_file)
                header = next(reader, None)
                if not header or (columns is not None and header != columns):
                    raise ValueError(f"Unexpected header in {name}.")
                columns = header
                for values in reader:
                    if not values:
                        continue
                    if len(values) != len(columns):
                        raise ValueError(f"Unexpected field count in {name}, line {reader.line_num}.")
                    yield dict(zip(columns, values))
