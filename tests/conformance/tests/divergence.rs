//! Emits per-vector outcomes for `ledgerlens-score` and the reference provider as one
//! JSON file for `tools/divergence/diff.py` (issue #1401).
//!
//! Both providers run in-process in a Soroban test `Env`: no network, no deployed
//! instance, so this can never touch production state. `DIVERGENCE_TARGET_LABEL`
//! (default `test`) must additionally be `test` or `staging`.
//!
//! `DIVERGENCE_OUT` selects the output path (default `target/divergence/current.json`).

mod common;

use risk_registry_conformance::{run, Outcome, Report};

fn outcomes(report: &Report) -> serde_json::Value {
    let mut map = serde_json::Map::new();
    for r in &report.results {
        let detail = match &r.outcome {
            Outcome::Fail(why) => why.clone(),
            _ => String::new(),
        };
        map.insert(
            r.id.clone(),
            serde_json::json!({
                "level": r.level.to_string(),
                "clause": r.clause,
                "title": r.title,
                "outcome": r.outcome.to_string(),
                "detail": detail,
            }),
        );
    }
    serde_json::Value::Object(map)
}

#[test]
fn emit_divergence_input() {
    let label = std::env::var("DIVERGENCE_TARGET_LABEL").unwrap_or_else(|_| "test".into());
    assert!(
        label == "test" || label == "staging",
        "refusing to run against target label `{label}`: only `test` and `staging` are allowed"
    );

    let own = run(&mut common::ledgerlens::Adapter::new());
    let reference = run(&mut common::reference_provider::Adapter::new());

    let doc = serde_json::json!({
        "target_label": label,
        "own": outcomes(&own),
        "reference": outcomes(&reference),
    });
    let path =
        std::env::var("DIVERGENCE_OUT").unwrap_or_else(|_| "target/divergence/current.json".into());
    if let Some(dir) = std::path::Path::new(&path).parent() {
        std::fs::create_dir_all(dir).expect("create output dir");
    }
    std::fs::write(&path, serde_json::to_string_pretty(&doc).unwrap())
        .expect("write divergence input");
}
