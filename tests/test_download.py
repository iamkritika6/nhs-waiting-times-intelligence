from datetime import date
from pathlib import Path

import pytest

from ingestion.download import (
    ManifestEntry,
    ManifestError,
    get_file,
    read_download_log,
    read_manifest,
    sha256_file,
)

ROOT = Path(__file__).resolve().parent.parent
HEADER = "dataset,period,url,link_text\n"
URL = "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/11/October-2026-CSV-WD35qg.csv"


def write_manifest(tmp_path, body):
    path = tmp_path / "manifest.csv"
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def test_real_manifest_covers_24_consecutive_months():
    entries = read_manifest(ROOT / "sources" / "manifest.csv")
    periods = [e.period for e in entries]
    assert len(periods) == 24
    assert periods[0] == "2024-11" and periods[-1] == "2026-10"
    months = [date(int(p[:4]), int(p[5:]), 1) for p in periods]
    for earlier, later in zip(months, months[1:], strict=False):
        assert (later.year * 12 + later.month) - (earlier.year * 12 + earlier.month) == 1


def test_file_name_comes_from_url():
    entry = ManifestEntry("ae_monthly", "2026-10", URL, "Monthly A&E October 2026")
    assert entry.file_name == "October-2026-CSV-WD35qg.csv"


def test_duplicate_month_is_rejected(tmp_path):
    body = f"ae_monthly,2026-10,{URL},a\nae_monthly,2026-10,{URL.replace('WD35qg', 'other')},b\n"
    with pytest.raises(ManifestError, match="Duplicate"):
        read_manifest(write_manifest(tmp_path, body))


def test_non_nhs_url_is_rejected(tmp_path):
    with pytest.raises(ManifestError, match="not on"):
        read_manifest(write_manifest(tmp_path, "ae_monthly,2026-10,https://example.com/x.csv,a\n"))


def test_bad_period_is_rejected(tmp_path):
    with pytest.raises(ManifestError, match="Bad period"):
        read_manifest(write_manifest(tmp_path, f"ae_monthly,2026-13,{URL},a\n"))


def test_sha256_file(tmp_path):
    f = tmp_path / "x.bin"
    f.write_bytes(b"")
    assert sha256_file(f) == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


class FakeResponse:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        pass


class FakeSession:
    """Stands in for requests.Session so tests never touch the internet."""

    def __init__(self, content=b"Period,Org Code\n"):
        self.content = content
        self.calls = 0

    def get(self, url, timeout, headers):
        self.calls += 1
        return FakeResponse(self.content)


ENTRY = ManifestEntry("ae_monthly", "2026-10", URL, "Monthly A&E October 2026")


def test_download_records_provenance(tmp_path):
    log = tmp_path / "download_log.csv"
    session = FakeSession(b"abc")
    record = get_file(ENTRY, tmp_path / "ae_monthly", log, session)
    assert record.method == "download"
    assert record.local_path.read_bytes() == b"abc"
    assert record.downloaded_at is not None
    logged = read_download_log(log)[ENTRY.file_name]
    assert logged["url"] == URL and logged["sha256"] == record.sha256


def test_second_run_does_not_download_again(tmp_path):
    log = tmp_path / "download_log.csv"
    session = FakeSession(b"abc")
    first = get_file(ENTRY, tmp_path / "ae_monthly", log, session)
    second = get_file(ENTRY, tmp_path / "ae_monthly", log, session)
    assert session.calls == 1
    assert second.sha256 == first.sha256
    assert second.method == "download"


def test_manually_placed_file_is_used_and_marked_manual(tmp_path):
    folder = tmp_path / "ae_monthly"
    folder.mkdir()
    (folder / ENTRY.file_name).write_bytes(b"manual copy")
    record = get_file(ENTRY, folder, tmp_path / "log.csv", FakeSession(), allow_download=False)
    assert record.method == "manual"
    assert record.downloaded_at is None


def test_missing_file_without_download_gives_instructions(tmp_path):
    with pytest.raises(FileNotFoundError, match="Download it from"):
        get_file(ENTRY, tmp_path / "ae_monthly", tmp_path / "log.csv", FakeSession(), allow_download=False)
