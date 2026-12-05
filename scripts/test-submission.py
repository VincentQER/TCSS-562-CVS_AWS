"""Run portable tests without private datasets or historical deployment archives."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
HISTORICAL_MODULES = {"test_verify_timing_1k", "test_verify_timing_10k", "test_verify_timing_100k"}
HISTORICAL_METHODS = {
    "test_legacy_aurora_result_cannot_be_relabelled_rds",
    "test_rds_saved_snapshot_and_statistics_are_verified_independently",
    "test_final_packages_validate_locally",
}

def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item

if __name__ == "__main__":
    discovered = unittest.defaultTestLoader.discover(str(ROOT / "scripts/tests"))
    selected = []
    for test in cases(discovered):
        identifier = test.id()
        if identifier.split(".")[0] in HISTORICAL_MODULES or identifier.split(".")[-1] in HISTORICAL_METHODS:
            print("EXCLUDED historical evidence dependency: " + identifier)
        else:
            selected.append(test)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(selected))
    sys.exit(0 if result.wasSuccessful() else 1)
