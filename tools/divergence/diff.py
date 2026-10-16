#!/usr/bin/env python3
"""Divergence report between ledgerlens-score and the SEP reference provider (issue #1401).

Input:  JSON from `cargo test -p conformance-tests --test divergence` (per-vector
        outcomes for both providers).
Output: <out>/divergence-<version>.json and .md (versioned, readable report).

Exit codes: 0 no *new* unexpected divergence; 3 new unexpected divergence since the
previous report (the workflow opens a tracking issue); 2 refused/invalid input.

Read-only guard: only the labels in ALLOWED_LABELS are accepted; the Rust side runs both
contracts in-process, and this script refuses any other (e.g. production) label.
"""

import argparse
import json
import sys
from pathlib import Path

ALLOWED_LABELS = {"test", "staging"}


def divergences(data):
    out = {}
    for vid in sorted(set(data["own"]) | set(data["reference"])):
        a, b = data["own"].get(vid), data["reference"].get(vid)
        sa = a["outcome"] if a else "absent"
        sb = b["outcome"] if b else "absent"
        if sa != sb:
            meta = a or b
            out[vid] = {"level": meta["level"], "clause": meta["clause"], "title": meta["title"],
                        "own": sa, "reference": sb, "detail": (a or {}).get("detail", "") or (b or {}).get("detail", "")}
    return out


def build(data, documented, previous_unexpected):
    div = divergences(data)
    expected = {k: v for k, v in div.items() if k in documented}
    unexpected = {k: v for k, v in div.items() if k not in documented}
    return {
        "target_label": data["target_label"],
        "expected": expected,
        "unexpected": unexpected,
        "new_unexpected": sorted(set(unexpected) - set(previous_unexpected)),
        "stale_documented": sorted(set(documented) - set(div)),
    }


def render_md(version, r):
    lines = [f"# Divergence report {version}", "", f"Target label: `{r['target_label']}`", ""]
    for title, key in (("Unexpected divergence", "unexpected"), ("Expected (documented) divergence", "expected")):
        lines += [f"## {title}", ""]
        if not r[key]:
            lines += ["None.", ""]
            continue
        lines += ["| Vector | Level | Clause | Own | Reference | Title |", "|---|---|---|---|---|---|"]
        lines += [f"| {k} | {v['level']} | {v['clause']} | {v['own']} | {v['reference']} | {v['title']} |"
                  for k, v in r[key].items()]
        lines.append("")
    lines += ["## New since previous run", "", ", ".join(r["new_unexpected"]) or "None.", "",
              "## Stale documented entries", "", ", ".join(r["stale_documented"]) or "None.", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input")
    ap.add_argument("--documented", default=str(Path(__file__).with_name("documented_divergences.json")))
    ap.add_argument("--out", required=True)
    ap.add_argument("--version", required=True, help="report version, e.g. the run date or id")
    ap.add_argument("--previous", help="previous divergence-*.json to diff against")
    args = ap.parse_args(argv)

    data = json.loads(Path(args.input).read_text())
    if data.get("target_label") not in ALLOWED_LABELS:
        print(f"refusing target label {data.get('target_label')!r}; allowed: {sorted(ALLOWED_LABELS)}", file=sys.stderr)
        return 2
    documented = set(json.loads(Path(args.documented).read_text())["documented"])
    previous = set()
    if args.previous and Path(args.previous).exists():
        previous = set(json.loads(Path(args.previous).read_text())["unexpected"])

    report = build(data, documented, previous)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"divergence-{args.version}.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    (out / f"divergence-{args.version}.md").write_text(render_md(args.version, report))
    print(f"unexpected={len(report['unexpected'])} new={len(report['new_unexpected'])} "
          f"expected={len(report['expected'])} stale={len(report['stale_documented'])}")
    return 3 if report["new_unexpected"] else 0


if __name__ == "__main__":
    sys.exit(main())
