"""Keep the cited v1.0.0 inputs and numeric outputs reproducible offline."""
import csv
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import reproduce_tables


class ManuscriptReleaseTests(unittest.TestCase):
    def test_cited_inventory_and_all_28_inputs(self):
        inventory = ROOT / "metadata/datasets.tsv"
        # Hash from the v1.0.0 data ZIP, independent of the current SHA256SUMS.
        self.assertEqual(hashlib.sha256(inventory.read_bytes()).hexdigest(),
                         "1e55d7dd681762d7e7750ff609dbf6ed98605f67d26b9d9af97084a3d6173ad0")
        with inventory.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual(len({row["path"] for row in rows}), 28)
        for row in rows:
            with self.subTest(path=row["path"]):
                actual = hashlib.sha256((ROOT / row["path"]).read_bytes()).hexdigest()
                self.assertEqual(actual, row["sha256"])

    def test_all_eight_table_companions_match_release_zip(self):
        # The tables/ lines of the reference ZIP's SHA256SUMS, not new exports.
        checks = ROOT / "metadata/v1.0.0_table_checksums.sha256"
        expected = {}
        for line in checks.read_text(encoding="utf-8").splitlines():
            digest, path = line.split("  ", 1)
            expected[path] = digest
        self.assertEqual(len(expected), 8)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "tables"
            with patch.object(reproduce_tables, "OUT", out):
                reproduce_tables.main()
            actual = {f"tables/{p.name}": hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in out.glob("*.tsv")}
            self.assertEqual(actual, expected)
