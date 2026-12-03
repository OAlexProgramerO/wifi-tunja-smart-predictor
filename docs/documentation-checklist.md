# Documentation coverage checklist / Lista de cobertura documental

This checklist tracks evidence coverage, not a claim that every operational scenario has been independently tested.

| Area | English | Español | Evidence / follow-up |
| --- | --- | --- | --- |
| Purpose, audience, scope, limitations | README.md | README.es.md | Current release pages and limitations guide |
| Feature catalog and user journeys | README.md | README.es.md | Feature modules and dashboard routes |
| Architecture and data boundaries | docs/architecture.md | Shared architecture guide | Verify diagrams against current code per release |
| Data schema and ML lifecycle | docs/data_dictionary.md, docs/methodology.md, docs/ml-lifecycle.md | Linked source guides | Synthetic-only scope retained |
| API, assistant, and CLI | docs/api.md, docs/assistant.md, docs/user-guide.md, scripts | docs/api.es.md, docs/user-guide.es.md and assistant examples | Check commands against parser/help |
| Deployment and operations | docs/deployment.md, docs/docker-for-developers.md | README quick-start | Docker engine checks are machine-dependent |
| Security and privacy | docs/security.md, docs/limitations.md, docs/release-readiness.md | docs/release-readiness.es.md | Distinguish implemented controls from recommendations |
| Version history | docs/release-history.md | Same bilingual catalog | 56 tags; 45 release entries at V9.0.0 baseline |

## 0.9.1 release acceptance

- [x] README overview expanded with balanced English and Spanish information.
- [x] Tag inventory generated from repository Git metadata.
- [x] Published-release links included only when returned by GitHub Releases API.
- [x] Missing tags and release evidence gaps explicitly identified.
- [x] Glossary linked from both READMEs.
- [x] Verify local README links; no missing local targets found.
- [x] CLI entry points were checked with the installed `--help` output.

## V9.1.0 completed

Published product V9.1.0 / package 0.9.1 at tag v0.9.1; release: https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.1. See [roadmap-to-1.0.md](roadmap-to-1.0.md) for the verified commit and checks.

## V9.2.0 architecture coverage

- [x] Compose service/volume topology and permissions inspected against compose.yaml.
- [x] Main and assistant API route groups and security/error middleware checked against source.
- [x] Request lifecycles for scenarios, assistant, ML experiments, and official refresh documented.
- [x] Persistence and synthetic/official boundaries described.
- [x] English and Spanish README architecture summaries updated.

## V9.3.0 lifecycle coverage

- [x] Generator, schema, validator and preparation behavior documented against implementation.
- [x] Feature/target boundaries, chronology, metric scope and artifact provenance documented.
- [x] Experiment, policy, audit and drift context linked to existing guides.
- [x] English and Spanish README sections link to the lifecycle guide; synthetic-only limitation is explicit.

## V9.3.0 verified

Published as package 0.9.3 / product V9.3.0 at tag `v0.9.3`. `pytest -q`, `ruff check .`, `black --check .`, README link validation, and `git diff --check` passed. See [the roadmap record](roadmap-to-1.0.md) for the commit and release URL. Docker runtime was not exercised for this documentation release.

## V9.4.0 user and operations coverage

- [x] User guides list the actual dashboard sections and explain their purpose and limits.
- [x] English/Spanish assistant examples, API service groups, and representative request/response shapes are documented.
- [x] Windows PowerShell, local Python, and Compose startup paths are documented with platform limits.
- [x] Configuration, CLI workflows, persistent storage, safe cleanup, and common troubleshooting steps are linked.

## V9.4.0 verified

Published as package 0.9.4 / product V9.4.0 at tag `v0.9.4`. Full pytest, Ruff, Black, Markdown-link, documented request-schema, CLI-help, and diff checks passed. Docker runtime and native Linux/macOS were not independently exercised in this documentation release. See the [roadmap verification record](roadmap-to-1.0.md).

## V9.5.0 readiness evidence

- [x] API validation/security, privacy-safe logging, upload limits, and export boundaries reviewed against code and tests.
- [x] Pinned dependency ranges checked; `pip check` passed.
- [x] `pip-audit` identified CVE-2026-126360 in `opentelemetry-api 1.45.1`; lock and hashes updated to 1.45.2; follow-up audit found no known vulnerabilities.
- [x] `docker compose config --quiet` passed; exact-commit CI run 47221039007 completed Docker build/startup/smoke/persistence successfully.
- [x] Local `pytest -q`, Ruff, and Black passed after the V9.5.0 package bump; exact-commit CI run 47221039007 also passed both workflow jobs.
- [x] Public deployment limitations and synthetic/official data boundaries documented in English and Spanish.

## V9.5.0 verified

Published as package 0.9.5 / product V9.5.0 at annotated tag `v0.9.5`. Local tests/style, dependency audit, Compose configuration, and exact-commit CI passed. CI run 47221039007 includes successful container smoke and persistence. See the [readiness guide](release-readiness.md) and [roadmap record](roadmap-to-1.0.md). Production deployment and real-world prediction claims remain unsupported.

## V10.0.0 final release coverage

- [x] Stable scope, synthetic-data boundary, official-data separation, and public-deployment limitations have English and Spanish checklists.
- [x] Version/package consistency, final test/style results, exact-commit CI, and remote tag/release evidence are recorded after publication.
- [x] Final validation record and roadmap are marked complete after remote verification.

Published as Python/Docker 1.0.0 / product V10.0.0 at annotated tag `v1.0.0`. Full local pytest, Ruff, Black, `pip check`, Compose configuration, editable install, and API health/docs smoke passed. Exact-commit GitHub Actions run 47223380318 passed both jobs, including Linux dependency audit, full tests, Docker startup, API/dashboard/assistant smoke, and persistence across restart. Local pip-audit could not resolve Windows-incompatible `uvloop`; native Docker runtime was not available locally. See the [final validation record](releases/v10.0.0.md). No claim of production security certification or real-world forecast validation is made.

## V9.2.0 verified

Architecture documentation is published at package 0.9.2 / product V9.2.0, tag v0.9.2. Docker runtime was not independently validated for this documentation-only phase.
