"""Run dbt with the connection settings from .env.

dbt reads connection details from environment variables (see
nhs_dbt/profiles.yml) but does not read .env itself, so this loads it first.

    python scripts/run_dbt.py build
    python scripts/run_dbt.py test --select staging
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DBT_DIR = ROOT / "nhs_dbt"


def main() -> int:
    load_dotenv(ROOT / ".env")  # real environment variables still win
    dbt = Path(sys.executable).parent / ("dbt.exe" if os.name == "nt" else "dbt")
    # Running inside nhs_dbt/ means dbt finds dbt_project.yml and profiles.yml there.
    return subprocess.call([str(dbt), *sys.argv[1:]], cwd=DBT_DIR)


if __name__ == "__main__":
    raise SystemExit(main())
