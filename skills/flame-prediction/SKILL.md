---
name: flame-prediction
description: "Run and interpret version-pinned Flame QSAR predictions."
version: 0.1.0
author: Giacomo Ferretti, Hermes Agent
license: Apache-2.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flame, qsar, predictions, uncertainty, provenance]
---

# Predict with Flame

Run reproducible QSAR predictions only for a documented substance and a suitable, version-pinned model. Prediction is evidence of a computational estimate, not an experimental result or a safer-chemical recommendation. In an alternatives assessment, load this skill only for a defensible data gap; the assessment owns functional comparison and the final decision.

## When to Use
- Predict one or more identified molecules for a specified endpoint with a suitable Flame model.
- Interpret existing Flame prediction IDs and retain reproducible results.
- Do not use this for model development, publication, compliance certification or database gap-filling writes.

## Prerequisites
- Discover `flame` MCP and check `check_flame_ready` with `tool_search`/`tool_describe`; if unavailable, stop with an explicit UNKNOWN.
- Inspect `list_models`, then the selected model's `get_model_version_info`, `get_model_documentation`, `get_model_parameters` and `get_model_validation` for the pinned version. Apply the audit criteria in `flame-model-audit` if that skill is installed; otherwise perform the checks here. Do not choose by model name alone.
- Validate input identity and structure (salt, counterion, stereochemistry, mixture/homologue scope) independently; preserve the exact raw SMILES/SDF and any standardization. Do not invent a single molecular structure for an uncharacterized polymer or UVCB.

## Procedure
1. Write a gap-to-model decision **before** submitting: endpoint match, class/value semantics, model version, training-domain fit, validation, substance representation and evidence missing. If suitability fails, SKIP and report UNKNOWN, not a negative prediction.
2. Use `predict_smiles` for a single structure, `predict_smiles_list` for named SMILES objects (`[{"smiles": "...", "name": "..."}]`), or `predict_sdf` for an annotated SDF. Supply `modelname` and explicit published `version` (not development version 0 for scientific reporting) and record the returned task ID and input order. Submission is not completion.
3. Poll `get_prediction_result(prediction_name=<returned ID>)` with a bounded timeout; distinguish waiting, aborted and complete. Preserve raw request/response, model/version, timestamp and failure reasons. Retry only transient failures without duplicating an active task.
4. Reconcile result row count, input identifiers/order and any dropped/unprocessable structures. Parse output according to the model's documented classification/regression semantics; report values, units, p-values/uncertainty and applicability domain separately. Do not reinterpret p-values as probabilities or infer AD from conformal confidence.
5. Label every result **PREDICTED — NOT EXPERIMENTALLY CONFIRMED**. Record IN/OUT/UNKNOWN domain, performance, exact structure, model/version, execution ID and evidence ledger. Preserve conflicts with experimental/regulatory data; an out-of-domain or undocumented output cannot support a favorable conclusion.

## Pitfalls
- An empty result, no-hit, failed status or unsuitable model means UNKNOWN, not safe/negative.
- A row for a representative monomer or one homologue does not characterize a mixture or commercial grade.
- `profile_smiles`/`profile_sdf` run multiple models and are not a substitute for per-model endpoint review; do not turn their heatmap into a hazard conclusion.
- Do not call model-build, relabel, publish, delete or database-write tools while predicting.

## Verification
- Verify the task reached completion by reading `get_prediction_result` for the exact returned ID and reconcile requested versus returned structures.
- The final table must contain a row for every requested substance/endpoint, including skipped and failed cells with reasons, and exact model/version provenance for executed cells.
