# V10.0.0 stable portfolio release checklist

“Stable” refers to the versioned software and its documented local/Compose workflows. It does not mean that the system is suitable for direct public production deployment or that synthetic predictions are validated against real Tunja WiFi demand.

## Acceptance gates

- [x] The five intermediate releases 0.9.1–0.9.5 are published and documented in `docs/roadmap-to-1.0.md`.
- [x] The 0.9.5 release-readiness review records the resolved dependency advisory, privacy/security controls, deployment limits, and remaining scope boundaries.
- [x] Product, package, Docker, README, changelog, and release record consistently identify V10.0.0 / 1.0.0.
- [x] Clean editable package installation succeeds; full `pytest -q`, `ruff check .`, and `black --check .` pass on the release candidate.
- [x] The runtime dependency lock passes pip-audit in exact-commit CI; local `pip check` and dependency compatibility checks pass. Local pip-audit cannot resolve Windows-incompatible `uvloop` from the Linux lock.
- [x] Compose configuration is valid, and exact-commit CI passes its Docker build/startup, API/dashboard/assistant smoke, and persistent-volume restart checks.
- [x] Main and assistant health/API contracts and supported dashboard workflows pass automated or CI smoke coverage.
- [x] README and technical-guide Markdown targets resolve; code examples and CLI commands match the tagged implementation.
- [x] English and Spanish overview, user, API, security, and release information are equivalent in scope.
- [x] Synthetic ML data remains separate from official MinTIC descriptive records; no real-world forecast-validity claim is added.
- [x] Public-deployment limitations and remaining evidence gaps are stated plainly.
- [x] The annotated tag `v1.0.0`, published GitHub Release, remote branch commit, and final validation record are independently verified.

## Release scope statement

This release packages the documented portfolio application as version 1.0.0. The classifier, regressor, scenario engine, and ML evaluation workflows use synthetic observations. MinTIC fixed-internet subscriptions are optional municipal descriptive records stored and analyzed separately; they are not WiFi telemetry, coverage, congestion, quality, saturation, or ground truth.

The supported Docker image targets Linux x86-64. The local Python workflow requires Python 3.11 or newer; the container lock targets Python 3.12/Linux x86-64. Authentication, authorization, TLS termination, managed secrets, distributed abuse controls, and penetration testing are not supplied. Do not expose the demo directly to the public internet or call it production-ready.

## Evidence record

The exact release commit, local checks, CI run URL/conclusion, tag target, and GitHub Release URL are recorded in [the V10.0.0 validation record](releases/v10.0.0.md) after publication is verified.
