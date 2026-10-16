"""Determinism and redaction checks over a large synthetic corpus (issue #1402).

Scheduled nightly (.github/workflows/compliance-report-nightly.yml). Run with:
  python3 -m unittest discover -s tools/compliance-report -p 'test_*.py'
Override the seed list with COMPLIANCE_SEEDS="1,2,3" and size with COMPLIANCE_EVENTS.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import generate  # noqa: E402
import synth_corpus  # noqa: E402

SEEDS = [int(s) for s in os.environ.get("COMPLIANCE_SEEDS", "1,2,3,4,5,6,7,8").split(",")]
N_EVENTS = int(os.environ.get("COMPLIANCE_EVENTS", "5000"))
ARGS = ["--ledger-from", str(synth_corpus.LEDGER_FROM), "--ledger-to", str(synth_corpus.LEDGER_TO)]


def write_corpus(path, events):
    path.write_text("".join(json.dumps(e, sort_keys=True) + "\n" for e in events))


def run_cli(corpus, out, hashseed):
    """Run the generator in a fresh interpreter so hash randomisation differs per run."""
    env = {**os.environ, "PYTHONHASHSEED": str(hashseed)}
    subprocess.run([sys.executable, str(HERE / "generate.py"), str(corpus), "--out", str(out), *ARGS],
                   check=True, env=env, stdout=subprocess.DEVNULL)
    return {n: (out / n).read_bytes() for n in ("report.json", "report.html")}


class SyntheticCorpusTest(unittest.TestCase):
    def test_corpus_is_regenerable_from_seed(self):
        self.assertEqual(synth_corpus.generate(SEEDS[0], 500), synth_corpus.generate(SEEDS[0], 500))

    def test_determinism(self):
        for seed in SEEDS:
            with self.subTest(seed=seed), tempfile.TemporaryDirectory() as d:
                d = Path(d)
                events = synth_corpus.generate(seed, N_EVENTS)
                write_corpus(d / "a.jsonl", events)
                write_corpus(d / "b.jsonl", list(reversed(events)))  # corpus order must not matter
                first = run_cli(d / "a.jsonl", d / "o1", 0)
                second = run_cli(d / "a.jsonl", d / "o2", 12345)
                reordered = run_cli(d / "b.jsonl", d / "o3", 999)
                self.assertEqual(first, second, "nondeterministic output across runs")
                self.assertEqual(first, reordered, "output depends on corpus order")

    def test_redaction(self):
        for seed in SEEDS:
            with self.subTest(seed=seed), tempfile.TemporaryDirectory() as d:
                d = Path(d)
                events = synth_corpus.generate(seed, N_EVENTS)
                write_corpus(d / "c.jsonl", events)
                produced = run_cli(d / "c.jsonl", d / "out", 0)
                for name, data in produced.items():
                    self.assertNotIn(b"GWALLET", data, f"wallet identifier leaked into {name}")
                    self.assertNotIn(b'"wallet"', data)
                report = json.loads(produced["report.json"])
                k = report["privacy"]["min_bucket_size_k"]
                for contract, dist in report["score_distribution"].items():
                    for b in dist["buckets"]:
                        if b["suppressed"]:
                            self.assertIsNone(b["count"], "suppressed bucket exposes a count")
                        else:
                            self.assertTrue(b["count"] == 0 or b["count"] >= k,
                                            f"{contract} bucket {b['range']} count {b['count']} < k")
                    suppressed = sum(b["suppressed"] for b in dist["buckets"])
                    self.assertNotEqual(suppressed, 1, "single suppressed bucket is recoverable from the total")
                    self.assertEqual(suppressed, dist["suppressed_buckets"])
                    n_scores = sum(1 for e in events if e["type"] == "score" and e["contract_id"] == contract)
                    if n_scores < k:
                        self.assertIsNone(dist["total_scores"])
                # No raw score field/lists may appear anywhere in the report.
                self.assertNotIn(b'"score"', produced["report.json"])

    def test_small_total_withheld(self):
        events = [{"type": "score", "ledger": 1, "contract_id": "C", "score": 50, "wallet": f"GWALLET{i}"}
                  for i in range(generate.SCORE_MAX // 25)]
        self.assertIsNone(generate.score_section(events, 10, 5)["C"]["total_scores"])


if __name__ == "__main__":
    unittest.main()
