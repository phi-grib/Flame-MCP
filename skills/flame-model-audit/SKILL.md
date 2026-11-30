---
name: flame-model-audit
description: "Inventory and assess Flame QSAR models for intended use."
version: 0.1.0
author: Giacomo Ferretti, Hermes Agent
license: Apache-2.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flame, qsar, model-inventory, validation, applicability-domain]
---

# Audit Flame models

Inventory the live Flame repository and determine whether a particular published model/version is fit for a specified endpoint, chemical and decision context. This is a read-only scientific audit, not model training or an automatic endorsement.

## When to Use
- Select a model to fill a documented data gap or assess an inherited model.
- Reconcile model/version inventories, endpoint definitions, validation and documentation.
- Do not use a name match or a successful API response as proof of scientific suitability.

## Prerequisites
- Discover the `flame` MCP server with `tool_search`/`tool_describe`; check `check_flame_ready`. If unavailable, report the blocker rather than inventing model data.
- Define the exact endpoint, units/class mapping, species/exposure context, substance representation and intended decision before selecting a model.
- Keep a dated local read-only evidence ledger; no database writes or changes to Flame configuration.

## Procedure
1. Call `list_models` and retain the complete raw response; enumerate *every* model/version (including version 0 when present) and reconcile the count against the response. Inventory failures and missing entries are not zero models.
2. For each relevant registered version call `get_model_version_info`, `get_model_documentation` (JSON), `get_model_parameters`, `get_model_validation` and, where applicable, `get_model_verification`. Do not infer version-level facts from `get_model_info`, which describes the development model. If the target is an **archived legacy family absent from `list_models`**, inspect a user-supplied canonical archive *read-only*: enumerate version directories, paths/hashes, safe YAML and SDF training series; do not deserialize pickles in the host process or import into the shared repository. Keep archive package/version/model ID distinct from registered endpoint/version and downstream database model IDs; a similar name is not a provenance link. A separate isolated diagnostic runtime may demonstrate technical execution but not biological semantics.
3. Record model name, exact version and ID if returned, endpoint/units, response encoding and positive-class meaning, algorithm, curation, training composition and label provenance, descriptor set, split/CV and external validation, calibration/conformal behavior, applicability-domain method, and known exclusions. Explicitly mark absent facts UNKNOWN.
4. Compare endpoint semantics, chemical coverage and performance against the proposed use. Examine sensitivity *and* specificity and independent negative controls; CV alone does not establish generalization. Check for duplicates/leakage, sparse classes and class inversion. In an archived SDF, cross-tab the raw endpoint field against `activity` and inspect repeated exact structures for conflicting labels; `Pending` or `No information` mapped to 0/1 requires source-level adjudication. Distinguish historical model-register metrics, retrospective database comparisons and truly external validation; a generated QMRF is not itself validation evidence.
5. Return a decision for each requested endpoint/model: FIT FOR EXPLORATORY PREDICTION, INSUFFICIENT EVIDENCE, or NOT FIT, with exact version, citations/raw payload references, reasons and remaining tests. For regulatory/high-stakes use, no prediction replaces measured or authoritative evidence.

## Pitfalls
- Model labels such as `ED` or `CMR` may hide component endpoints or composite logic; inspect model-specific documentation rather than applying an assumed universal rule.
- Conformal p-values are not posterior class probabilities; coverage does not demonstrate applicability-domain membership. Record AD as IN, OUT or UNKNOWN with separate supporting evidence.
- A generic polymer, UVCB, mixture or arbitrary monomer representation must not be silently treated as the commercial substance.
- Never invoke `create_model`, `build_model`, `publish_model`, `refresh_model`, `update_model_labels`, `delete_model` or other mutation tools during an audit.

## Verification
- Reconcile enumerated versions against `list_models` and record all failed metadata retrievals.
- For each suitability statement, identify the exact model/version, intended endpoint and supporting metadata/validation; otherwise abstain.
