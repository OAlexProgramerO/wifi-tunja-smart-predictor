# V9.5.0 release readiness review

This review checks the repository as a documented synthetic-data portfolio application. Passing this checklist does not certify a production service or the scientific validity of demand estimates.

## Evidence checklist

| Area | Status | Evidence and limits |
| --- | --- | --- |
| API input and error handling | Reviewed | Strict prediction/query schemas, allowlisted dataset fields, bounded API bodies (256 KiB main / 64 KiB assistant), explicit CORS origins, response security headers, and sanitized validation/unexpected errors are implemented and covered by tests. |
| Privacy-safe logging | Reviewed | HTTP completion events record request ID, service, method, route template, status, duration, and outcome. They do not record message bodies, request bodies, credentials, or sensitive headers. Assistant context is bounded and process-local; it is not a chat transcript store. |
| Upload and export boundaries | Reviewed | The dashboard accepts two JSON/CSV diagnostics reports for local comparison, limits each to 2 MiB, uses temporary files that are removed after comparison, and does not persist uploaded content. Audit exports serialize an explicit metadata allowlist. Relevant tests cover malformed inputs and privacy. |
| Docker configuration | Compose valid | `docker compose config --quiet` passed. The local Docker CLI is installed but `docker info` cannot connect to the Docker Desktop Linux engine, so local image build, startup, health, HTTP smoke, and persistence checks are unavailable. The CI container-smoke job is the release gate for those checks. |
| Dependency consistency | Passed | Runtime dependency ranges are in `pyproject.toml`; `requirements.lock` pins the Linux x86-64/Python 3.12 container set. Pinned direct requirements satisfy their declared ranges. `pip check` passed. Regenerating without constraints selects newer allowed versions by design and is not treated as a lock mismatch. |
| Dependency security review | Passed after fix | `pip-audit -r requirements.lock --disable-pip --no-deps` first identified CVE-2026-126360 in `opentelemetry-api 1.45.1`. The lock was updated to 1.45.2 with generated hashes; the same audit then reported no known vulnerabilities. The audit scope is the pinned runtime lock and does not claim a full host/container security assessment. |
| CI workflow | Configured | `.github/workflows/ci.yml` runs Ruff, Black, compileall, pinned-lock pip-audit, synthetic dataset generation, pytest, and a separate Docker build/startup, smoke, and persistence job. Record the run URL and conclusion for the exact release commit below; workflow configuration alone is not evidence of a pass. |
| Tests and edge cases | Passed locally | On package 0.9.5, the full `pytest -q`, `ruff check .`, and `black --check .` commands passed. The suite includes focused tests for security middleware, readiness, API errors, upload/report parsing, privacy-safe exports, and core workflows. The exact-commit CI result remains a separate gate. |
| Install and startup instructions | Reviewed | Windows PowerShell venv steps, Python local services, Compose startup, ports, initialization, CLI evidence verification, and safe volume cleanup are documented in both languages. Linux/macOS native Python dependency installation has not been independently exercised here. |
| English/Spanish docs | Reviewed | Both READMEs link to matched user guides; API and operations examples were checked against request models and route code. Local Markdown links must pass the release check. |

## Release gates for 1.0.0

- [x] Candidate code passes `pytest -q`, `ruff check .`, and `black --check .` locally; exact-commit CI remains a separate required gate.
- [ ] Exact candidate commit passes GitHub Actions, including dependency audit and container build/startup/smoke/persistence; save the run URL in the final validation record.
- [ ] Version metadata, README status, release history, and English/Spanish guides agree on product/package/Docker version.
- [ ] Documented routes, examples, and CLI commands match the tagged source; local Markdown links are valid.
- [ ] Synthetic/official data boundaries, privacy controls, and the no-real-world-accuracy limitation remain explicit.
- [ ] The final release notes state the supported scope and remaining limitations without calling the service production-ready.

## Blockers and scope limits

| Item | Effect | Classification |
| --- | --- | --- |
| A passing full CI run for the exact release commit is required. | Until confirmed, the release candidate is not fully verified; local Compose parsing is not a substitute for runtime smoke/persistence evidence. | Release blocker; close with CI evidence. |
| This host cannot reach the Docker Desktop Linux engine. | Docker execution cannot be independently run on this workstation. | Environment limitation; use the CI container-smoke job. |
| Authentication, authorization, TLS termination, managed secrets, distributed rate limiting, WAF, and penetration testing are not provided. | Do not expose the demo directly to the public internet or describe it as production-ready. | Blocks public production deployment; not a claim of a defect in the documented local portfolio scope. |
| ML observations, labels, coordinates, and metrics are synthetic. | No real-world WiFi forecast accuracy or municipal network behavior is established. MinTIC fixed-internet subscriptions remain descriptive and separate. | Scientific scope limitation; not resolved by a software version bump. |
| Native Linux/macOS local Python setup was not exercised on this workstation. | Docker Compose is the verified deployment path when its CI job passes; local dependency resolution may vary by platform. | Compatibility evidence gap; do not claim OS-specific validation. |

The software may be called a stable 1.0.0 portfolio release only after the release gates pass for its exact commit. “Stable” describes the project interface/release process, not production readiness or real-world forecast validation.
