# Roadmap to stable 1.0.0

This tracker follows the requested product/package mapping: V9.1.0/0.9.1, V9.2.0/0.9.2, V9.3.0/0.9.3, V9.4.0/0.9.4, V9.5.0/0.9.5, then V10.0.0/1.0.0. The roadmap's expected package-style tags (`v0.9.1` … `v1.0.0`) differ from the repository's historical product-style tags (`v9.0.0`); the new roadmap's explicit tag list is followed for these releases.

| Release | Status | Package / product | Validation, commits, tag |
| --- | --- | --- | --- |
| 0.9.1 | Checks passed; publication pending | 0.9.1 / V9.1.0 | 45-section bilingual READMEs, 56-tag catalog, glossary, checklist; pytest/Ruff/Black passed. |
| 0.9.2 | Pending | 0.9.2 / V9.2.0 | Architecture and technical documentation. |
| 0.9.3 | Pending | 0.9.3 / V9.3.0 | Data, ML, and experimentation documentation. |
| 0.9.4 | Pending | 0.9.4 / V9.4.0 | User guide, API, installation, and operations. |
| 0.9.5 | Pending | 0.9.5 / V9.5.0 | Quality, security, compatibility, release readiness. |
| 1.0.0 | Pending | 1.0.0 / V10.0.0 | Resolve blockers and verify stable release scope. |

## Baseline verification

At the start of 0.9.1, local `main` was clean at `465f583c8d5a22f95dd8844ef20a3f296fc71b60`, tag `v9.0.0` peeled to that commit, remote `main` matched, and GitHub's latest release API returned `v9.0.0`. The repository contained 56 tags and the Releases API returned 45 published releases. Tag gaps include V4.0, V4.2–V4.4, and V5.0; these are not recreated by this roadmap.

## Release records

Each release section will be updated only after checks and remote publication are verified. Docker runtime and external-service checks will be labeled as pending when not executed.
