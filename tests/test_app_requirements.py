"""app/requirements.txt is what Streamlit Community Cloud installs. Keep it in step with the root file.

- Same exact versions as requirements.txt, so the deployed app runs what CI tested.
- Only the four packages the app needs (no pipeline or test tools).
- Every third-party package the app imports is listed, so a deploy cannot fail on a missing import.
"""

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_PACKAGES = {"streamlit", "pandas", "pyarrow", "altair"}


def read_pins(path: Path) -> dict[str, str]:
    pins = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.\-]+)==([A-Za-z0-9_.\-]+)", line)
        assert match, f"{path.name}: every requirement must be pinned with ==, got {line!r}"
        pins[match.group(1).lower()] = match.group(2)
    return pins


def test_app_requirements_list_only_the_app_packages():
    assert set(read_pins(ROOT / "app" / "requirements.txt")) == APP_PACKAGES


def test_app_versions_match_the_root_requirements():
    app_pins = read_pins(ROOT / "app" / "requirements.txt")
    root_pins = read_pins(ROOT / "requirements.txt")
    for package, version in app_pins.items():
        assert root_pins.get(package) == version, (
            f"{package}: app/requirements.txt has {version}, requirements.txt has {root_pins.get(package)}"
        )


def test_every_third_party_import_in_the_app_is_listed():
    imported = set()
    for path in (ROOT / "app").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                imported |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                imported.add(node.module.split(".")[0])
    third_party = imported - set(sys.stdlib_module_names) - {"app", "__future__"}
    assert third_party <= APP_PACKAGES, (
        f"imported but not in app/requirements.txt: {third_party - APP_PACKAGES}"
    )
