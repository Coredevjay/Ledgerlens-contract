#!/usr/bin/env python3
"""Deterministic synthetic event corpus for the compliance report (issue #1402).

`generate(seed, ...)` returns a list of events using only `random.Random(seed)`,
so a corpus is fully regenerable from its seed (documented in
docs/compliance-report.md). Wallet identifiers carry the `GWALLET` marker the
redaction check scans for.
"""

import json
import random
import sys

CONTRACTS = ["CSCORE7SYNTH", "CAGGR7SYNTH", "CREF7SYNTH"]
PARAMS = ["quorum", "max_age", "min_conf", "fee_bps"]
ACTIONS = ["propose", "approve", "execute", "cancel"]
LEDGER_FROM, LEDGER_TO = 1000, 50000


def generate(seed, n_events=5000):
    rng = random.Random(seed)
    events, proposals = [], []
    for i in range(n_events):
        c = rng.choice(CONTRACTS)
        base = {"contract_id": c, "ledger": rng.randint(LEDGER_FROM, LEDGER_TO), "event_index": rng.randint(0, 3)}
        kind = rng.choices(["score", "heartbeat", "governance_action", "signer_change", "param_change"],
                           [60, 15, 10, 8, 7])[0]
        if kind == "score":
            # Skewed so some buckets are small (k-anonymity) and edges 0/100 occur.
            score = rng.choice([0, 100, rng.randint(0, 100), rng.randint(40, 60), rng.randint(0, 100)])
            ev = {**base, "type": "score", "score": score, "wallet": f"GWALLET{rng.randint(0, 999):03d}X{i}"}
        elif kind == "heartbeat":
            ev = {**base, "type": "heartbeat"}
        elif kind == "governance_action":
            pid = f"P{i}"
            parent = rng.choice(proposals) if proposals and rng.random() < 0.5 else None
            proposals.append(pid)
            ev = {**base, "type": "governance_action", "proposal_id": pid, "action": rng.choice(ACTIONS),
                  "actor": f"GACTOR{rng.randint(0, 9)}", "tx_hash": f"{rng.getrandbits(64):016x}"}
            if parent:
                ev["parent_proposal_id"] = parent
        elif kind == "signer_change":
            ev = {**base, "type": "signer_change", "signer": f"GSIGNER{rng.randint(0, 6)}",
                  "change": rng.choice(["added", "removed"])}
        else:
            ev = {**base, "type": "param_change", "param": rng.choice(PARAMS), "new": rng.randint(0, 10**6)}
            if rng.random() < 0.5:
                ev["old"] = rng.randint(0, 10**6)
            if proposals and rng.random() < 0.5:
                ev["proposal_id"] = rng.choice(proposals)
        events.append(ev)
    return events


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    seed, n = int(argv[0]), int(argv[1]) if len(argv) > 1 else 5000
    for ev in generate(seed, n):
        print(json.dumps(ev, sort_keys=True))


if __name__ == "__main__":
    main()
