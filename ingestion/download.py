"""Get each file listed in the manifest into data/raw/, with provenance.

A file is either downloaded here (method "download") or placed in the folder
by hand (method "manual"). Either way we record its SHA-256, so we can prove
later exactly which bytes were loaded.
"""

from __future__ import annotations

import csv
import hashlib
import os
import posixpath
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

import requests

ALLOWED_URL_PREFIX = "https://www.england.nhs.uk/"
LOG_FIELDS = ["file_name", "dataset", "period", "url", "downloaded_at", "sha256"]
USER_AGENT = "nhs-waiting-times-intelligence/0.1 (open-data portfolio project)"
_PERIOD = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class ManifestError(ValueError):
    pass


@dataclass(frozen=True)
class ManifestEntry:
    dataset: str
    period: str  # YYYY-MM
    url: str
    link_text: str

    @property
    def file_name(self) -> str:
        """Keep NHS England's own file name, so manual downloads need no renaming."""
        return posixpath.basename(urlparse(self.url).path)


@dataclass(frozen=True)
class FileRecord:
    entry: ManifestEntry
    local_path: Path
    sha256: str
    method: str  # "download" or "manual"
    downloaded_at: datetime | None


def read_manifest(path: Path) -> list[ManifestEntry]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"dataset", "period", "url", "link_text"}
        if not required.issubset(reader.fieldnames or []):
            raise ManifestError(f"Manifest must have columns {sorted(required)}.")
        entries = [
            ManifestEntry(r["dataset"].strip(), r["period"].strip(), r["url"].strip(), r["link_text"].strip())
            for r in reader
        ]

    seen_keys, seen_names = set(), set()
    for e in entries:
        if not _PERIOD.match(e.period):
            raise ManifestError(f"Bad period {e.period!r} (expected YYYY-MM).")
        if not e.url.startswith(ALLOWED_URL_PREFIX):
            raise ManifestError(f"URL for {e.period} is not on {ALLOWED_URL_PREFIX}: {e.url}")
        key = (e.dataset, e.period)
        if key in seen_keys:
            raise ManifestError(f"Duplicate manifest entry for {e.dataset} {e.period}.")
        if e.file_name in seen_names:
            raise ManifestError(f"Two entries share the file name {e.file_name}.")
        seen_keys.add(key)
        seen_names.add(e.file_name)
    return entries


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def read_download_log(log_path: Path) -> dict[str, dict[str, str]]:
    if not log_path.exists():
        return {}
    with open(log_path, newline="", encoding="utf-8") as f:
        return {row["file_name"]: row for row in csv.DictReader(f)}


def _append_download_log(log_path: Path, row: dict[str, str]) -> None:
    new_file = not log_path.exists()
    with open(log_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)


def _download(url: str, target: Path, session: requests.Session) -> None:
    """Write to a temporary file first, so a failed download never leaves half a file."""
    response = session.get(url, timeout=60, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    tmp = target.with_suffix(target.suffix + ".part")
    tmp.write_bytes(response.content)
    os.replace(tmp, target)


def get_file(
    entry: ManifestEntry,
    dataset_dir: Path,
    log_path: Path,
    session: requests.Session | None = None,
    allow_download: bool = True,
    force: bool = False,
) -> FileRecord:
    """Return the local file for an entry, downloading it only if needed."""
    dataset_dir.mkdir(parents=True, exist_ok=True)
    target = dataset_dir / entry.file_name
    log = read_download_log(log_path)

    if force or not target.exists():
        if not allow_download:
            raise FileNotFoundError(
                f"{target} is missing. Download it from {entry.url} "
                f"(link text: '{entry.link_text}') and save it with that name."
            )
        _download(entry.url, target, session or requests.Session())
        downloaded_at = datetime.now(UTC)
        sha = sha256_file(target)
        _append_download_log(
            log_path,
            {
                "file_name": entry.file_name,
                "dataset": entry.dataset,
                "period": entry.period,
                "url": entry.url,
                "downloaded_at": downloaded_at.isoformat(),
                "sha256": sha,
            },
        )
        return FileRecord(entry, target, sha, "download", downloaded_at)

    sha = sha256_file(target)
    logged = log.get(entry.file_name)
    if logged and logged["sha256"] == sha:
        return FileRecord(entry, target, sha, "download", datetime.fromisoformat(logged["downloaded_at"]))
    # Present but not downloaded by this script (or changed since): treat as manual.
    return FileRecord(entry, target, sha, "manual", None)
