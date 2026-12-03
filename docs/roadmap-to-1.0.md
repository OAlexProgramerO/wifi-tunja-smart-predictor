# Roadmap to stable 1.0.0

The requested mapping is V9.1.0/0.9.1, V9.2.0/0.9.2, V9.3.0/0.9.3, V9.4.0/0.9.4, V9.5.0/0.9.5, and V10.0.0/1.0.0. The roadmap specifies package-style tags (`v0.9.1` through `v1.0.0`), which differ from historical product-style tags (`v9.0.0`). This release sequence follows the explicit new tag list.

| Release | Status | Package / product | Validation and reference |
| --- | --- | --- | --- |
| 0.9.1 | Complete and verified | 0.9.1 / V9.1.0 | Commit `f6ece6a471b128768da9efd2942f8ce2ecd835a4`; tag `v0.9.1`; [release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.1); pytest/Ruff/Black passed. |
| 0.9.2 | Complete and verified | 0.9.2 / V9.2.0 | Commit `ebd0c6919b4ee90066a8ffb8816ec0f98c5d06af`; tag `v0.9.2`; [release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.2); pytest/Ruff/Black passed. |
| 0.9.3 | Complete and verified | 0.9.3 / V9.3.0 | Commit `1ab66ab7e3ead9b80a11a234ca281a03e3e9224a`; tag `v0.9.3`; [release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.3); pytest/Ruff/Black passed. |
| 0.9.4 | Complete and verified | 0.9.4 / V9.4.0 | Commit `310ab3663f8b0da768484906a936db54a691db9f`; tag `v0.9.4`; [release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.4); pytest/Ruff/Black passed. |
| 0.9.5 | Complete and verified | 0.9.5 / V9.5.0 | Commit `76c3310d182b857dbe33517cffa05aa3a285d736`; tag `v0.9.5`; [release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.5); local and CI pytest/Ruff/Black plus dependency/Docker smoke passed. |
| 1.0.0 | Complete and verified | 1.0.0 / V10.0.0 | Release commit `f1dcbb3f03dbe844a14a9fdc22d82ad460062c2f`; annotated tag `v1.0.0`; [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v1.0.0); local checks and exact-commit CI 47223380318 passed. |

## Baseline verification

Before 0.9.1, local `main` was clean at `465f583c8d5a22f95dd8844ef20a3f296fc71b60`; tag `v9.0.0` peeled to that commit; remote `main` matched; and GitHub's latest release API returned `v9.0.0`. The repository contained 56 tags and the Releases API returned 45 published releases. Tag gaps include V4.0, V4.2–V4.4, and V5.0; these are not recreated by this roadmap.

## 0.9.1 verification record

- Commits: `081d4c7` catalog/glossary; `bf1d355` READMEs/checklist; `b00044a` roadmap/changelog; `f6ece6a` version; `703fdc3` publication record.
- Checks: `pytest -q`, `ruff check .`, `black --check .`, local README link validation, CLI help, and `git diff --check` passed.
- Published tag `v0.9.1` points to `f6ece6a471b128768da9efd2942f8ce2ecd835a4`; release URL above. The follow-up tracker commit is on remote main.

## Release records

Each phase is recorded only after validation and publication are verified. Docker runtime or external-service checks remain labeled pending when not executed.
## 0.9.2 verification record

- Commits: `f480811` architecture/lifecycle; `9105e87` README links; `7916418` documentation scope; `ebd0c69` package version; `7de0ba1` publication tracker.
- `pytest -q`, `ruff check .`, `black --check .`, README local-link checks, and `git diff --check` passed. Compose runtime was not executed.
- Annotated tag `v0.9.2` points to `ebd0c6919b4ee90066a8ffb8816ec0f98c5d06af`; the published [GitHub Release](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.2) was verified.

## 0.9.3 status

The synthetic data and ML lifecycle guide, bilingual README updates, changelog, documentation checklist, and package/Docker version references are published.

## 0.9.3 verification record

- Commits: `b413d8e` lifecycle guide; `e9510c8` bilingual documentation; `1ab66ab` package/Docker version 0.9.3; tracker follow-up recorded after publication.
- Checks: `pytest -q`, `ruff check .`, `black --check .`, local README links, and `git diff --check` passed. Docker runtime was not exercised because this was a documentation and version-reference release.
- Tag `v0.9.3` points to `1ab66ab7e3ead9b80a11a234ca281a03e3e9224a`. Published release: https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.3.

## 0.9.4 verification record

- Commits: `07fed22` bilingual user guides; `e32ad92` README/API/deployment guidance; `f09dd0a` release notes/checklist; `310ab36` package/Docker version 0.9.4; tracker follow-up recorded after publication.
- Checks: `pytest -q`, `ruff check .`, `black --check .`, local Markdown links, documented request-schema validation, CLI help, and `git diff --check` passed. Docker runtime and native Linux/macOS execution were not independently tested in this documentation release.
- Tag `v0.9.4` points to `310ab3663f8b0da768484906a936db54a691db9f`. Published release: https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.4.

## 0.9.5 verification record

- Commits: `6b5b92a` patched the vulnerable OpenTelemetry runtime pin; `938207b` added the bilingual release-readiness guides; `4aab0ee` updated release documentation/checklists; `76c3310` bumped package/Docker version to 0.9.5; `b7128d8` recorded CI evidence.
- Local `pytest -q`, `ruff check .`, `black --check .`, `pip check`, dependency-range validation, `docker compose config --quiet`, and Markdown-link checks passed. pip-audit passed after the lock update.
- GitHub Actions run [47221039007](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/actions/runs/47221039007) passed both jobs, including Docker build/startup, HTTP smoke, and persistence across restart.
- Annotated tag `v0.9.5` points to CI-tested commit `76c3310d182b857dbe33517cffa05aa3a285d736`. Published release: https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v0.9.5.
- Final 1.0.0 validation is recorded below. Public production deployment and real-world prediction validity remain outside the supported claims.

## 1.0.0 verification record

- Commits: `91a1e6b` stable acceptance checklist and bilingual validation templates; `0b6c75a` V10.0 scope and release documentation; `f1dcbb3` package/Docker 1.0.0 version bump and current-version references.
- Local `pip install -e . --no-deps`, `pytest -q`, `ruff check .`, `black --check .`, `pip check`, `docker compose config --quiet`, and main/assistant API health and docs smoke checks passed. Markdown link checks and `git diff --check` passed.
- Local pip-audit could not resolve `uvloop`, which does not build on Windows. Exact-commit Linux CI run [47223380318](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/actions/runs/47223380318) passed both jobs, including pip-audit, Ruff, Black, full pytest, Docker build/startup, API/dashboard/assistant smoke, and persistence after restart. This workstation did not independently run Docker containers.
- Product/package/Docker versions are V10.0.0 / 1.0.0 / 1.0.0. Annotated tag `v1.0.0` peels to `f1dcbb3f03dbe844a14a9fdc22d82ad460062c2f`; remote `main` matched that release commit when verified. Published release: [V10.0.0](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor/releases/tag/v1.0.0).
- Remaining limitations: no public-production security certification; no forecast validation against real public WiFi demand; ML data is synthetic and official MinTIC subscription records remain separate descriptive data; Docker runtime target is Linux x86-64; native Linux/macOS Python workflows were not independently tested on this Windows host.
