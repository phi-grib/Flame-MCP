---
name: flame-chemical-space
description: "Explore Flame chemical spaces and profile compounds."
version: 0.1.0
author: Giacomo Ferretti, Hermes Agent
license: Apache-2.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flame, qsar, chemical-space, similarity, profiling]
---

# Explore Flame chemical space

Use Flame spaces, similarity search and multi-model profiling for exploration and candidate discovery. Similarity is not functional equivalence, and a space search does not by itself establish the applicability domain of a predictive model.

## When to Use
- Search an existing Flame space for structural neighbors or examine a compound across multiple models.
- Do not use similarity rankings to assert that an alternative is safer, suitable for the same industrial process or in-domain for a particular QSAR.

## Prerequisites
- Discover available `flame` MCP tools with `tool_search`/`tool_describe` and check `check_flame_ready`; record inaccessible spaces and models.
- Validate the query structure and whether it represents the actual substance rather than a monomer, generic polymer or one homologue of a mixture.

## Procedure
1. Call `list_spaces` and inspect `get_space_info`, `get_space_version_info` and `get_space_parameters` for the requested space/version. Record training collection, fingerprint/descriptors, similarity metric and version, or UNKNOWN when metadata is absent.
2. Use `search_similar_smiles`, `search_similar_smarts` or `search_sdf` as appropriate, with the exact exposed schema. Retain the returned search ID and call `get_search_result` until completion within a bounded timeout. Record raw query, parameters, rank, score and matched structure identifiers; reconcile returned and requested records.
3. For cross-model exploration, call `profile_smiles`, `profile_smiles_list` or `profile_sdf` with explicit model selection, then inspect `get_profile_summary` and `get_profile_result` for each relevant model, checking terminal completion and versioned endpoint semantics. Treat failures and missing model outputs as UNKNOWN.
4. For any claimed toxicological prediction, apply the `flame-prediction` suitability/interpretation checks if installed; otherwise verify model/version, validation, value semantics, uncertainty and domain independently. Do not infer hazard from a heatmap color or a similarity score.
5. Deliver a structure-resolved neighbor/profile table with space/model versions, similarity metric, missing metadata and limitations. Pass candidate identities to a separate functional alternatives assessment if substitution is the goal.

## Pitfalls
- A similar molecule can have a different functional role or toxicological profile; scaffold similarity is a discovery clue only.
- Chemical-space inclusion is not a validated model-specific applicability-domain result.
- `build_space`, `create_space`, `publish_space` and `delete_space` mutate repository state; do not call them in exploratory work.

## Verification
- Match each returned result to the exact input and returned task/space ID; reconcile item counts and annotate incomplete tasks.
- Qualify the difference between neighbor search, profiling and validated endpoint-specific prediction in the final report.
