"""Run SkyRights without installing the package:  python run.py {demo,ask,evaluate,chat,ingest}"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from skyrights.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
