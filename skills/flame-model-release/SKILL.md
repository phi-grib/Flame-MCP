---
name: flame-model-release
description: "Publish and verify approved Flame model versions."
version: 0.1.0
author: Giacomo Ferretti, Hermes Agent
license: Apache-2.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flame, qsar, model-versioning, release, audit-trail]
---

# Release Flame models

Promote an explicitly approved Flame development model to a numbered version, preserving its evidence and a recoverable release record. Publication changes a live model repository; it is not part of routine prediction or an automatic consequence of a successful build.

## When to Use
- Publish a validated development version after the owner approves that exact model and target repository.
- Export an approved version for reproducibility and verify the resulting release.
- Do not use for deleting models/versions, rebuilding archived versions or signing on another person's behalf.

## Prerequisites
- Discover `flame` MCP, call `check_flame_ready`, and identify the exact repository and target model. Collect `list_models`, `get_model_version_info(version=0)`, `get_model_parameters`, `get_model_documentation` and `get_model_validation`.
- Obtain scientific acceptance and explicit authorization for the state-changing publication; record candidate model name, approval, validation/holdout evidence, dataset and parameter hashes, existing numbered versions and expected next version. If evidence or authority is missing, stop before writing.
- Prepare a rollback/forward-fix plan; never assume published versions can be safely deleted to undo a mistake.

## Procedure
1. Snapshot the candidate metadata/validation and current version inventory. If the official `export_model` route supports a pre-release backup, archive it and use `check_export_status` to confirm completion; otherwise record the backup limitation explicitly. Do not manually copy internal model repository files.
2. Reconcile planned versus live development metadata and version inventory immediately before mutation. Halt on drift, missing validation or a version collision.
3. Call `publish_model(modelname=...)` exactly once for the approved endpoint; archive the raw response. Re-call `list_models` and `get_model_version_info` for the *actual* new numbered version, and verify parameters, documentation and validation match the approved candidate. A success response alone is not proof of publication.
4. Call `export_model(modelname=..., version=<new version>)`, retain its `temp_dir`, and poll `check_export_status(modelname, version, temp_dir)` until a terminal state. Verify the archive exists and record its path/hash through `terminal` where accessible. Export completion is not a guarantee of archive integrity: test listing/extraction in an isolated temporary directory if available.
5. Produce a release manifest with approval, pre/post version inventory, exact model/version/ID, dataset and parameter hashes, validation evidence, export archive/hash, timestamps, read-back results and unresolved limitations. If read-back differs, report release as inconsistent and stop further writes.

## Pitfalls
- Version 0 is development, not a stable scientific reference; don't report it as published.
- `publish_model` must not be retried blindly after a timeout: inspect `list_models` first or a duplicate release may result.
- Never call `delete_model`, `delete_model_version`, `refresh_model`, `update_model_labels`, `delete_model_verification`, `sign_verification_report` or `set_flame_configuration` as an implicit cleanup step.
- A verification report signature is a regulated/attributed action; only an authorized named human may request it explicitly.

## Verification
- Read back the exact numbered version and reconcile it to the approved snapshot; verify export status and archive/hash if produced.
- If a check fails, state precisely whether publication happened and which verification is incomplete. Do not call the release complete on partial evidence.
