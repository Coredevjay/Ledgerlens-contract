# Shared test generators (`ledgerlens_test_support::gen`)

Audit (#1400): the property-style tests in `ledgerlens-score`
(`test_aggregate_invariants.rs`, `test_gdpr_accumulator.rs`, `test_chaos_pause.rs`)
each carried a byte-identical `Xorshift64` plus ad hoc `score`/`weight`/`range`
helpers. `ledgerlens-aggregator` and `reference-provider` currently have no
property-style generators (no proptest/PRNG code), so there is nothing to migrate there yet;
new property tests in those crates should use this module.

| Generator | Domain (inclusive) | Boundaries |
|---|---|---|
| `Xorshift64(seed).next()` | full `u64`, seed must be non-zero | – |
| `range(lo, hi)` / `range_u32(lo, hi)` | `[lo, hi]`; both forms draw identically | both ends reachable |
| `score()` | `[0, 100]` (`SCORE_MIN..=SCORE_MAX`) | 0 and 100 reachable (tested) |
| `confidence()` | `[0, 100]` | 0 and 100 reachable |
| `weight()` | `[1, 10]` | 1 and 10 reachable |

The module uses only `core` arithmetic (no `soroban-sdk` types).

**Coverage preservation.** The algorithm and the `lo + next() % (hi - lo + 1)` mapping are
unchanged, so each migrated test sees the exact same case sequence for its seed (pinned by
`gen::tests::sequence_is_stable`). The PRNGs have no shrinking, so cases explored and shrink
behaviour are identical by construction. Suites keep their own seeds, case counts and
contract-specific helpers (`pair_sym`, `make_pairs`, operation selection), which stay local
because they depend on each contract's API.

Note: at the time of this change `ledgerlens-score` does not compile on `main`
(`parameter_governance.rs` is truncated at HEAD), so the score suites could not be re-run.
