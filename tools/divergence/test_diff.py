import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diff  # noqa: E402


def vec(outcome):
    return {"level": "must", "clause": "5.1", "title": "t", "outcome": outcome, "detail": ""}


def data(own, ref, label="test"):
    return {"target_label": label, "own": {k: vec(v) for k, v in own.items()},
            "reference": {k: vec(v) for k, v in ref.items()}}


class DiffTest(unittest.TestCase):
    def run_diff(self, d, previous=None):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "in.json").write_text(json.dumps(d))
            args = [str(t / "in.json"), "--out", str(t / "o"), "--version", "v1"]
            if previous is not None:
                (t / "prev.json").write_text(json.dumps({"unexpected": previous}))
                args += ["--previous", str(t / "prev.json")]
            rc = diff.main(args)
            return rc, json.loads((t / "o" / "divergence-v1.json").read_text()) if rc != 2 else None

    def test_documented_divergence_does_not_alert(self):
        rc, r = self.run_diff(data({"CORE-017": "fail"}, {"CORE-017": "pass"}))
        self.assertEqual(rc, 0)
        self.assertIn("CORE-017", r["expected"])

    def test_seeded_unexpected_divergence_alerts_once(self):
        d = data({"CORE-001": "fail", "CORE-017": "fail"}, {"CORE-001": "pass", "CORE-017": "pass"})
        rc, r = self.run_diff(d)
        self.assertEqual((rc, r["new_unexpected"]), (3, ["CORE-001"]))
        rc, _ = self.run_diff(d, previous={"CORE-001": {}})  # already known -> no new alert
        self.assertEqual(rc, 0)

    def test_stale_documented_entry_reported(self):
        _, r = self.run_diff(data({"CORE-017": "pass"}, {"CORE-017": "pass"}))
        self.assertEqual(r["stale_documented"], ["CORE-017"])

    def test_production_label_refused(self):
        rc, _ = self.run_diff(data({}, {}, label="production"))
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
