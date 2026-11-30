---
name: flame-model-development
description: "Train and validate Flame QSAR models from curated data."
version: 0.1.0
author: Giacomo Ferretti, Hermes Agent
license: Apache-2.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flame, qsar, model-training, data-curation, validation]
---

# Develop Flame models

Build a development-version model from a curated, versioned training series, and assess its performance before any release. Training changes the Flame repository: never start it during prediction, auditing or chemical substitution without explicit authorization.

## When to Use
- The user explicitly requests training/retraining a Flame endpoint or testing a new curated dataset.
- Do not use for selecting existing models, inferring a new label from missing data, or publishing a version; release is a separate controlled task.

## Prerequisites
- Confirm the target Flame repository, model name, endpoint definition, activity property/class encoding and authoritative training dataset. Discover `flame` MCP via `tool_search`/`tool_describe`; use `check_flame_ready` and `list_models` to identify collisions before any write.
- Preserve an immutable source snapshot of training inputs, curation rules, parameters and dataset provenance outside the mutable Flame repository. Protect sensitive datasets and avoid copying credentials to artifacts.
- Define a held-out validation design *before* fitting: splits by appropriate scaffold/time/group, duplicate and analog leakage checks, class balance, external evaluation and acceptance criteria. Do not derive negatives from missing annotations.

## Procedure
1. Inspect the SDF activity field, parseability, structures, duplicates, labels, source and split assignments. Record exact input counts, exclusions and class counts; reconcile after curation. Never silently substitute a monomer for a mixture or remove a hazard-relevant component.
2. Read `get_model_parameters`, `get_model_documentation` and `get_model_validation` for any predecessor, plus `parameters_to_yaml` if needed. Choose descriptor, algorithm, conformal setup and validation settings deliberately; `parameters` passed to `build_model` is a JSON string delta, not an arbitrary Python object.
3. Only after the target and write scope are approved: call `create_model` for a new, noncolliding endpoint if necessary. For an existing endpoint, distinguish replacement from `incremental=true` (which adds compounds); never assume incremental preserves the intended evaluation split.
4. Submit `build_model(modelname=..., sdf_content=..., sdf_filename=..., parameters=<JSON string>, incremental=false)` unless explicitly performing an incremental build. Capture the returned build token as returned (it may be a string), poll `get_build_status(modelname, token)` to a terminal state, and archive the raw response/errors.
5. Re-read version 0 with `get_model_version_info`, `get_model_parameters`, `get_model_validation` and `get_model_documentation`. Evaluate per-class sensitivity/specificity, confusion matrix, MCC/appropriate regression metrics, calibration/conformal behavior, external holdout and applicability domain. Test positives and independently verified negatives; report all deficiencies and UNKNOWNs.
6. Deliver the dataset and split hashes, exact parameters, build token, validation outputs, documented limitations and a GO/NO-GO recommendation. Do **not** call `publish_model`, `refresh_model`, `update_model_labels`, `delete_model` or write prediction results to a regulatory database as a by-product.

## Pitfalls
- A strong cross-validation score from duplicated/related compounds is not external validation.
- Conformal coverage does not prove endpoint semantics or chemical-domain fit; p-values are not class probabilities.
- A model created or trained successfully is not automatically suitable for production or regulatory inference.
- Sparse negative classes can make specificity unusable despite high reported training metrics.

## Verification
- Match model name, build token, terminal build state and development-version metadata; compare post-build curation counts to the input ledger.
- Verify documented external tests and independent controls before proposing release; no release action occurs in this skill.
