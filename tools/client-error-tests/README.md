# Generated client error-decoding tests (#1398)

`generate.py` parses the `Error` enum in `contracts/ledgerlens-score/src/errors.rs`
and emits one decode test per variant for the TypeScript client
(`generated/errors.decode.test.ts`) and the Python client
(`generated/test_errors_decode.py`). Both clients therefore share one variant list.

* Copy/sync `generated/` into the client packages' test directories at release time
  (`release-ts-client.yml` runs the TS file via `npm run test:conformance`).
* Generation **fails loudly** (non-zero exit, no output) on an empty enum, an enum line it
  cannot turn into a fixture, or duplicate/zero names or codes.
* CI (`client-error-tests.yml`) runs `generate.py --check` on every change to `errors.rs`,
  so a new variant makes CI fail until the regenerated tests are committed; the
  regenerated tests then cover it with no hand-written test.
* Adding a variant: edit `errors.rs`, run `python3 tools/client-error-tests/generate.py`,
  commit the diff in `generated/`.
