import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ["APP_ENV"] = "local"
os.environ["CAREERPILOT_STORE"] = "json"
test_store_path = ROOT / ".pytest_cache" / "careerpilot-test.json"
test_store_path.parent.mkdir(parents=True, exist_ok=True)
test_store_path.unlink(missing_ok=True)
os.environ["CAREERPILOT_JSON_PATH"] = str(test_store_path)


@pytest.fixture(autouse=True)
def cleanup_generated_exports():
    exports_dir = ROOT / "backend" / "exports"
    for path in exports_dir.glob("*.html"):
        path.unlink(missing_ok=True)
    yield
    for path in exports_dir.glob("*.html"):
        path.unlink(missing_ok=True)
