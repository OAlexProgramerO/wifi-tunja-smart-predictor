# WiFi Tunja Smart Predictor — V10.0.0

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![pytest](https://img.shields.io/badge/pytest-tests-0A9EDC?logo=pytest&logoColor=white)](https://pytest.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Read this in [Español](README.es.md)

### Documentation map

- [Project purpose and features](#1-project-overview) · [Architecture](docs/architecture.md) · [API](docs/api.md)
- [Synthetic ML methodology](docs/methodology.md) · [Data dictionary](docs/data_dictionary.md) · [Limitations](docs/limitations.md)
- [Synthetic data and ML lifecycle](docs/ml-lifecycle.md)
- [User guide](docs/user-guide.md) · [API reference](docs/api.md) · [Deployment](docs/deployment.md)
- [V9.5 release readiness](docs/release-readiness.md)
- [Stable release checklist](docs/stable-release-checklist.md) · [Final validation record](docs/releases/v10.0.0.md)
- [Installation and Docker](#docker-quick-start) · [Troubleshooting](#40-troubleshooting-and-support)
- [Release catalog](docs/release-history.md) · [Glossary](docs/glossary.md) · [Coverage checklist](docs/documentation-checklist.md)
- [Roadmap to stable 1.0.0](docs/roadmap-to-1.0.md)

**Current version:** Product V10.0.0; Python package and Docker image `1.0.0`. Start with the [user guide](docs/user-guide.md), then see the [V9 architecture proposal](docs/v9-architecture-proposal.md), [architecture guide](docs/architecture.md), [synthetic data and ML lifecycle](docs/ml-lifecycle.md), [API reference](docs/api.md), [deployment](docs/deployment.md), [evaluation audit trail guide](docs/evaluation-audit-trail.md), [audit evidence export and offline verification guide](docs/evaluation-audit-export.md), [synthetic drift monitoring guide](docs/synthetic-drift-monitoring.md), [experiment orchestration guide](docs/experiment-orchestration.md), [advanced experiment comparison guide](docs/experiment-comparison.md), [automated evaluation gates guide](docs/experiment-evaluation-gates.md), [reusable evaluation policy guide](docs/evaluation-policy-registry.md), [ML artifact inventory guide](docs/model-artifact-inventory.md), [model run comparison guide](docs/model-run-comparison.md), [release-readiness review](docs/release-readiness.md), [stable release checklist](docs/stable-release-checklist.md), and [release history](docs/release-history.md).

V10.0.0 is the first stable software release for the documented synthetic-data portfolio scope. The release process and interfaces are versioned; that status does not certify production security or validate predictions against real public WiFi demand.

V9.5.0 records a code-based release-readiness review and resolves the pinned OpenTelemetry advisory found during dependency scanning. It lists the checks required before 1.0.0 and separates local portfolio scope from public production deployment requirements.

V9.4.0 adds a practical onboarding guide for the existing dashboard sections, local/Docker startup, supported assistant examples, API entry points, offline audit verification, configuration, storage safety, and troubleshooting. Full route schemas remain in the live OpenAPI pages.

V9.3.0 adds a source-based guide to the synthetic dataset, validation, target and feature boundaries, chronological evaluation, metrics, artifact provenance, experiments, and drift monitoring. These workflows use generated data only; they do not validate forecasts against real public WiFi demand in Tunja.

WiFi Tunja Smart Predictor combines its synthetic-data demonstration with descriptive analytics from an optional official MinTIC fixed-internet dataset. V7.5.0 summarizes provider concentration from reported municipal fixed-internet subscriptions; it does not characterize WiFi traffic or service performance. V7.6.0 adds sanitized architecture diagnostics; V7.7.0 adds privacy-safe operational counters; V7.8.0 inventories persisted synthetic model artifacts; V7.9.0 compares saved candidate evaluations; V8.0.0 monitors feature distribution shifts between synthetic chronological partitions.

V4.3.0 artifact fingerprint checks, V4.2.0 prediction traceability, and earlier validation improvements remain in place. See the [V4.4.0 diagnostics design](docs/model-diagnostics.md) for the report schema, metric semantics, time windows, and provenance checks.

V8.1.0 adds a modular foundation for reproducible ML experiments: synchronous runs of allowlisted synthetic candidates, persisted lifecycle and provenance, history/report APIs, and a focused orchestration page. See the [experiment orchestration guide](docs/experiment-orchestration.md) and [architecture](docs/architecture.md) for lifecycle and limitations.

V8.2.0 adds pairwise comparison of completed ML experiments, with compatibility checks, metric directions, provenance, and reasoned handling of missing or incompatible evidence. It does not select a universal best model. See the [advanced comparison guide](docs/experiment-comparison.md).

V8.3.0 adds configurable metric acceptance gates for compatible saved experiments. Results are `PASSED`, `FAILED`, or `INCONCLUSIVE` with criterion-level evidence and a versioned JSON report; gates are read-only and never promote models. See the [evaluation gates guide](docs/experiment-evaluation-gates.md).

V8.4.0 adds named, reusable evaluation policies with immutable versions, paginated registry APIs, historical version retrieval, and policy-based evaluation reports. The dashboard can create profiles and new versions, browse saved versions, and evaluate completed experiments against a selected policy version. See the [policy registry guide](docs/evaluation-policy-registry.md).

V8.5.0 persists each policy evaluation as an immutable run, adds filtered/paginated history, JSON detail reports, and compatibility-checked run comparison. The dashboard can filter, inspect, and compare saved runs without changing prior policy or experiment records. See the [policy run history guide](docs/evaluation-policy-registry.md).

V8.6.0 records a privacy-safe local audit event for each new policy evaluation, with a deterministic SHA-256 digest, paginated/filterable audit history, and verification of event/run consistency. `VERIFIED` indicates local consistency only; it is not cryptographic authenticity or tamper-proof storage. Older runs without audit events are reported as unverifiable and remain unchanged. See the [evaluation audit trail guide](docs/evaluation-audit-trail.md).

V8.7.0 adds filtered JSON and CSV downloads for the full set of matching audit records, including export metadata, local digests, and verification statuses. Downloads do not change saved records and use an explicit privacy-safe field allowlist. See the [audit evidence export guide](docs/evaluation-audit-export.md).

V8.8.0 adds a per-export manifest and an offline CLI verifier. The verifier checks JSON or CSV structure, filters, record count, and a shared canonical records digest without starting the application or accessing the network or database. For example: `python scripts/verify_audit_export.py policy-evaluation-audit.json policy-evaluation-audit.json.manifest.json`. A valid digest detects accidental or inconsistent changes; it does not establish authenticity or prevent a privileged operator from changing both the evidence and manifest.

V8.9.0 adds optional local verification history. Verify with `python scripts/verify_audit_export.py EXPORT MANIFEST --save-history history.sqlite`; list results with `python scripts/verify_audit_export.py history list --store history.sqlite --result VALID`; inspect a row with `python scripts/verify_audit_export.py history show VERIFICATION_ID --store history.sqlite`. The catalog stores only verification metadata, never exported record contents.

V8.10.0 adds read-only JSON summaries of saved verification history, grouping matching results by status and available file format with date ranges. Example: `python scripts/verify_audit_export.py history summary --store history.sqlite --from-utc 2026-11-01T00:00:00Z --result VALID`. Counts describe local verification outcomes only; they do not measure model quality, WiFi performance, or service reliability.

V8.11.0 preserves JSON as the default verification-history summary output and adds `--format csv`, with optional `--output summary.csv`. CSV exports aggregate metadata only and use stable columns and rows; see the [audit export guide](docs/evaluation-audit-export.md).

V8.12.0 adds the offline, read-only `history check` command. It compares the summary with aggregates recomputed from matching stored metadata and reports `CONSISTENT`, `INCONSISTENT`, or `INDETERMINATE`; for example: `python scripts/verify_audit_export.py history check --store history.sqlite --result VALID`. It checks local consistency only, not authenticity or tamper-proof storage.
V8.13.0 adds immutable, aggregate-only verification-history summary snapshots in the existing SQLite store. Create one with `python scripts/verify_audit_export.py history snapshot --store history.sqlite --result VALID`; list with `history snapshots list`, inspect with `history snapshots show ID`, or compare compatible scopes with `history snapshots compare OLD_ID NEW_ID`. Reads validate canonical SHA-256 digests and malformed snapshots fail explicitly. Digests detect local consistency issues only; they do not prove authenticity or tamper-proof storage. See the [audit export guide](docs/evaluation-audit-export.md).
V8.14.0 adds read-only diagnostics for the snapshot catalog, with validation counts, schema-version counts, UTC creation range, privacy-safe findings, and an optional non-destructive age preview. Example: `python scripts/verify_audit_export.py history snapshots diagnostics --store history.sqlite --older-than-days 90`. Diagnostics do not modify storage or establish digest authenticity; see the [audit export guide](docs/evaluation-audit-export.md).
V8.15.0 adds deterministic JSON/CSV export for snapshot diagnostics. JSON remains the default; CSV uses stable scalar columns and rows. Output files are created only when absent, and diagnostics do not change SQLite. See the [audit export guide](docs/evaluation-audit-export.md).

V8.16.0 adds offline comparison of exported snapshot diagnostics in JSON or CSV, with compatibility findings and field-level differences; it does not access SQLite or the network.

V8.17.0 strengthens offline report comparison with structured compatibility findings and safer input errors. V8.18.0 adds stable CSV and Markdown output while retaining JSON as the default. V8.19.0 adds a bounded dashboard workflow for local report comparison and downloads. Uploaded content is not persisted or sent to external services. See the [audit export guide](docs/evaluation-audit-export.md).

V9.0.0 integrates a bounded local comparison panel with filters and downloads. It preserves existing workflows and keeps official MinTIC descriptive data separate from synthetic model data.




See the [system architecture guide](docs/architecture.md) for the component map, request/data flows, Compose services, and separation between synthetic ML and official MinTIC records.

ML models, saved evaluations, experiments, and drift monitoring use synthetic data only; their metrics do not establish predictive performance for real public WiFi demand or municipal infrastructure in Tunja. Experiment runs record task, candidate configuration, chronological split, dataset fingerprint, and metrics without changing production artifacts. Drift comparisons use only allowlisted model input features and exclude targets, future information, and official MinTIC data. Statistical shift is not proof of model degradation. Official subscriptions and bandwidth categories are descriptive records, not evidence of traffic, congestion, or saturation. See the [official connectivity guide](docs/official-connectivity.md), [methodology](docs/methodology.md), [limitations](docs/limitations.md), [API guide](docs/api.md), [observability guide](docs/observability.md), and [assistant guide](docs/assistant.md).

**Security boundary:** API protections are a practical baseline. Authentication, authorization, production rate limiting, WAF protection, and penetration-tested deployment are not provided.

> **Synthetic data only.** Access points, coordinates, demand, weather, events, network metrics, and historical values are simulated. They do not represent actual public WiFi usage or municipal infrastructure in Tunja.

> **Official-data scope:** The optional MinTIC source reports fixed internet subscription records at municipal granularity. It does not provide neighborhood coverage, real-time availability, traffic, or saturation ground truth. Refresh it with `python scripts/refresh_official_data.py`; a validated local snapshot remains available during source outages.

## Docker quick start

Prerequisite: install and start Docker Desktop (or Docker Engine with Compose). No host Python, virtual environment, manual data generation, or model training is needed for the container demo.

```powershell
git clone https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor.git
cd wifi-tunja-smart-predictor
docker compose up --build --wait --wait-timeout 900
```

On its first run, the `runtime-init` service creates the synthetic dataset, trains both existing models, and evaluates them to create the diagnostics report in Compose-managed volumes. Wait for the APIs and dashboard to become healthy. Open the dashboard at <http://localhost:8501>, the main API docs at <http://localhost:8000/docs>, and assistant API docs at <http://localhost:8001/docs>. Inspect with `docker compose ps`, follow logs with `docker compose logs -f`, run the HTTP smoke checks from the dashboard container with `docker compose exec -T dashboard python scripts/smoke_test.py`, and stop with `docker compose down`. Data/model volumes persist after `down`; `docker compose down -v` removes only this Compose project's generated volumes.

The V5.3.0 verification record includes passing remote Docker build/startup, HTTP smoke, and persistence checks; this local machine did not have a running Docker engine. See the [V5.3.0 validation record](docs/releases/v5.3.0.md) for observed results and audit scope.

V7.0.0 adds the optional official-data snapshot on a dedicated Compose volume. Refresh from the running dashboard container with `docker compose exec dashboard python scripts/refresh_official_data.py`; the main API reads that persisted snapshot and Compose restarts preserve it. V7.1.0 added CSV/JSON exports; V7.2.0 added refresh history; V7.3.0 compares available periods; V7.4.0 reports data quality and coverage. V7.5.0 adds selected-period provider subscription shares and HHI, with incomplete inputs reported as unavailable.

## 1. Project overview

The project explores how an hourly WiFi demand classification system can be structured as maintainable software. A user can generate data, validate and prepare it, train and evaluate candidate classifiers, then use the selected pipeline through an API or dashboard.

## 2. Key features

- Deterministic synthetic data generator and structured data validation.
- Historical and network snapshot features with explicit prediction-time semantics.
- Chronological train, validation, and test periods.
- Five scikit-learn baselines and a persisted preprocessing/model pipeline.
- FastAPI endpoints with typed request and response contracts.
- Baseline API protections: bounded request bodies, controlled CORS, security headers, sanitized validation errors, and constrained assistant context.
- A deterministic scenario builder, synthetic access-point resolver, and historical analog context; no live telemetry or paid map key is required.
- Separate classification and regression artifacts trained and evaluated on the same chronological split.
- A deterministic tool-grounded assistant with a separate API on port 8001; no LLM credential is required.
- JSON request lifecycle records and safe operation events correlate through `X-Request-ID` without logging chat messages or request bodies.
- English and Spanish greetings, assistant identity, and capability questions with case- and punctuation-insensitive matching.
- Context-aware natural demand questions in English and Spanish, including zone/time aliases and follow-up location reuse through the existing scenario service.
- Dashboard-aware assistant explanations for the dashboard sections, current scenario results, indicators, and model metrics in English and Spanish.
- Historical demand analysis in English and Spanish, including zone comparisons, HIGH-demand rates, peak hours/weekdays, time-of-day comparisons, and supported monthly change summaries.
- Official MinTIC fixed-access ingestion, provenance-preserving local snapshots, and municipality-level Tunja descriptive analytics, separate from the synthetic dashboard and models.
- Thirteen dashboard pages, including Real Connectivity Intelligence, alongside the existing synthetic workflows.
- Reproducible capacity-planning experiments with SQLite persistence, deterministic budget allocation, paginated API history, and JSON/Markdown exports.
- Geospatial Intelligence filters and summarizes generated historical observations by inclusive date range, zone, hour, weekday, and demand class, with an offline synthetic access-point map.
- Scenario Workbench compares fixed model demand predictions against baseline and alternative capacity/budget assumptions, persists reproducible records, and exports scenario-aware reports.
- Scenario Workbench also offers V6.1 deterministic integer allocation optimization for total or explicitly weighted synthetic deficits; see the [optimization method and constraints](docs/optimization.md).
- V6.2.0 adds bounded one-factor synthetic demand sensitivity and budget sweeps to saved optimization runs; see the [sensitivity and robustness guide](docs/robustness.md). These selected tests do not estimate probabilities or real-world reliability.
- V6.3.0 adds a bounded temporal evaluation API and Model Performance workflow with versioned JSON/Markdown reporting; see the [guide](docs/temporal-evaluation.md). Results use synthetic data only.
- V6.5.0 adds concise hover explanations for the classification and regression metrics shown in Model Performance.
- Experiment History compares two saved scenarios through the existing compatibility-checked API and exports the comparison as JSON or Markdown with experiment provenance; all demand and capacity values remain synthetic, not real public WiFi measurements or operational recommendations.
- pytest, Ruff, Black, and GitHub Actions configuration.

## Local development quick start

For local development, install with `python -m pip install -e ".[dev]"`, train both models using `python scripts/train_model.py`, and run evaluation with `python scripts/evaluate_model.py`. Start the dashboard with `streamlit run app/dashboard.py`, the main API with `uvicorn api.main:app --reload --port 8000`, and the assistant API with `uvicorn assistant_api.main:app --reload --port 8001`. `pyproject.toml` is the dependency source of truth; the two requirements files are compatibility wrappers. Local development supports Python 3.11+, while CI and the container use Python 3.12. Docker's hash-locked runtime dependencies target Linux x86-64; Compose selects `linux/amd64` so Docker Desktop on ARM hosts can use emulation.

The scenario endpoint is `POST /scenario/predict`; evaluation includes `POST /evaluation/temporal`; experiment routes include `POST /experiments/scenarios`, V6 `POST /experiments/what-if`, V6.1 `POST /experiments/optimize`, V6.2.0 `POST /experiments/robustness`, paginated `GET /experiments`, `GET /experiments/{id}`, and JSON/Markdown `GET /experiments/{id}/report`. The history route supports `search`, `zone_id`, `start_date`, and `end_date` query filters and returns filtered analytics alongside the requested page. Filters are applied before pagination; date bounds are inclusive UTC creation dates. Analytics group filtered experiments by configured synthetic zone ID and UTC creation date, summarize configured zone capacity and per-experiment allocation budgets, and summarize persisted per-zone `result.zones[].demand` estimates. Numeric min/max/mean/median require at least two valid observations. Demand class is not available as a saved experiment field. These routes use port 8000. OpenAPI docs are available at each service's `/docs` path. See [temporal evaluation](docs/temporal-evaluation.md), [capacity planning](docs/capacity-planning.md), [experiments and reporting](docs/experiments.md), [the scenario workbench](docs/scenario-workbench.md), [optimization](docs/optimization.md), and [sensitivity and robustness](docs/robustness.md).

To create an experiment, open **Live Scenario**, choose a synthetic zone and time, run the prediction, set simulated capacity and an optional connection-count allocation budget, then choose **Run and save experiment**. **Experiment History** searches IDs and names, filters by synthetic zone ID and inclusive UTC creation-date range, and shows analytics for the entire filtered result set, not just the visible page. Use **Clear filters** to restore the full history. Analytics distinguish total matching records from observations available for each metric, group zone configuration IDs and `created_at_utc` dates (not scenario dates), summarize configured capacity, allocation budgets, and stored connection estimates, and report missing fields and integrity states. Invalid-integrity records remain counted and appear in the integrity summary, but are excluded from zone and numeric analytics. Demand class is unavailable because saved records do not store it. Select an experiment to inspect its saved scenario date/time, synthetic zone IDs and configured capacity, allocation budget, per-zone connection estimates, record-integrity status, dataset fingerprint, model versions, and artifact fingerprints when present. Missing fields are shown as unavailable rather than inferred. Individual JSON and Markdown reports remain downloadable, and two saved experiments can still be compared and exported as JSON or Markdown. Comparison compatibility requires matching scenario time, dataset fingerprint, model artifact fingerprints, and recorded versions. Saved experiments and shared-zone differences use synthetic data only; they are not real public WiFi measurements or operational recommendations.

See [Scenario Prediction](docs/scenario_prediction.md), [Assistant](docs/assistant.md), [Performance](docs/performance.md), [Geospatial Resolution](docs/geospatial.md), [Security Baseline](docs/security.md), and [Limitations, Privacy, and Security](docs/limitations.md).

## 3. Problem statement

The classifier predicts `demand_level` (`LOW` or `HIGH`) and the separate regressor estimates the existing `connections_next_hour` target. The scenario builder maps a synthetic location and time to historical context. This is a demonstration prototype, not a production or live forecast service.

## 4. Architecture

```text
Synthetic CSV → validation / deduplication → temporal split
                                      ↓
                         sklearn Pipeline (fit on train)
                           ↙                    ↘
                    FastAPI API          Streamlit dashboard
```

Reusable code lives in `src/wifi_tunja_smart_predictor/`; scripts orchestrate work, and the API and dashboard share model inference functions. The deployment contains a runtime initializer, main API, assistant API, and Streamlit dashboard connected through Compose-managed volumes. The guide documents service permissions, request lifecycles, persistence boundaries, route groups, and error handling. See [architecture](docs/architecture.md) and the [technical glossary](docs/glossary.md).

## 5. Dataset

The generator writes `data/raw/wifi_tunja_public.csv` (about 60,000 rows, 55 source columns, 30 synthetic access points, and 12 synthetic zones, covering 2024–2025). It includes expected missing values and injected exact duplicates. Run the generator to recreate the file; preparation removes duplicates in the processed copy and preserves the raw CSV.

## 6. Synthetic data disclaimer

**The dataset is synthetic and was generated for software development, machine learning experimentation, demonstration, and portfolio purposes.** Access points and coordinates are synthetic; demand observations, weather, events, network metrics, and historical values are simulated. Nothing in this repository should be interpreted as real Tunja WiFi usage.

## 7. Machine learning workflow

`prepare_data.py` validates the source, reports expected quality issues, removes exact duplicates, engineers documented ratios and cyclical features, and writes processed and sample datasets. Training uses a scikit-learn `Pipeline` containing a stateless feature transformer, a `ColumnTransformer`, and a classifier. Imputers, encoders, and scalers learn from the training period only.

## 8. Data leakage prevention

The row timestamp is the prediction time. Historical connection features refer to earlier hours; network snapshots summarize the preceding period. `demand_level` and `connections_next_hour` are never model inputs and are not used by inference preprocessing. Evaluation is chronological so later data cannot influence earlier training.

## 9. Models

Five classification candidates and two regression candidates are compared. The classifier is selected by validation F1 for the `HIGH` class; the regressor is selected by validation MAE. Both models use the same chronological split. The regression interval is calibrated from validation residuals with split conformal prediction. Test metrics do not select either model.

## 10. Evaluation

Metrics include accuracy, precision, recall, F1 for `HIGH`, ROC-AUC where available, and a confusion matrix. **The evaluation is based on synthetic data.** Current generated values are stored in [selected model test metrics](reports/metrics/selected_model_test_metrics.json), with split details in [model metadata](models/model_metadata.json); regenerate these artifacts after retraining. They are not evidence of real-world accuracy.

Model Performance presents the versioned [diagnostics report](docs/model-diagnostics.md), clearly surfacing the model version, evaluation date, headline classification and regression metrics, and synthetic-data disclaimer. Each chronological window fits on earlier synthetic rows only; none of these results validates real public WiFi demand.

## 11. Dashboard

Run `streamlit run app/dashboard.py`. The 13 pages include location/time scenario prediction, experiment history, experiment orchestration, official connectivity intelligence, and deterministic assistant chat. Geographic points are simulated. Predictions are estimates from synthetic data, not live telemetry; local sensitivity summaries are not causal explanations.

## 12. API

Run `uvicorn api.main:app --reload --port 8000`, then visit [Swagger UI](http://127.0.0.1:8000/docs). The main service preserves `GET /health`, `GET /model-info`, and `POST /predict`, and adds `GET /locations` and `POST /scenario/predict`. Start the deterministic assistant separately on port 8001. See [API documentation](docs/api.md).

## 13. Project structure

```text
api/                       FastAPI routes and schemas
app/                       Streamlit dashboard
data/{raw,processed,sample} generated datasets
docs/                      Architecture, methodology, API, and data docs
models/                    Persisted pipeline and metadata
notebooks/                 Exploration and analysis notebooks
reports/                   Generated metrics and figures
scripts/                   Generate, prepare, train, and evaluate
src/wifi_tunja_smart_predictor/ reusable package
tests/                     In-memory unit and API tests
```

## 14. Installation

Requires Python 3.11 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## 15. Dataset generation

```powershell
python scripts/generate_synthetic_dataset.py
```

This creates or replaces the generated raw CSV. Preparation writes separate files and does not alter the raw dataset.

## 16. Data preparation

```powershell
python scripts/prepare_data.py
```

## 17. Training

```powershell
python scripts/train_model.py
```

## 18. Evaluation

```powershell
python scripts/evaluate_model.py
```

## 19. API execution

```powershell
uvicorn api.main:app --reload --port 8000
```

Health and model metadata are available at `/health` and `/model-info`; interactive request documentation is at `/docs`.

## 20. Dashboard execution

```powershell
streamlit run app/dashboard.py
```

## 21. Testing and code quality

```powershell
pytest -q
ruff check .
black --check .
```

## 22. Project limitations

- Model training observations and evaluation results are synthetic. The optional official connectivity page reports fixed broadband access aggregates by municipality and reporting quarter; it is not WiFi telemetry, subscriber counts, or a real-world model validation set.
- Official data is retrieved on demand and cached locally. It does not provide neighborhood-level measurements, live network conditions, or model monitoring.
- Predicted probabilities are model scores, not calibrated operational confidence.
- Regression, capacity use, and intervals all describe synthetic targets; interval coverage may change under distribution shift.

## 23. Future improvements

Potential next steps include verified neighborhood-level connectivity sources, production deployment, monitoring, and persistent session storage.

## 24. Author

Created by [OAlexProgramerO](https://github.com/OAlexProgramerO). Repository: [wifi-tunja-smart-predictor](https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor).

## 25. Executive summary

This repository is a local-first software and ML portfolio demonstration. It combines synthetic hourly demand scenarios and model evaluation with a separate optional view of official municipal fixed-internet subscription records. The main product is useful for exploring software workflows, evaluation design, and data provenance; its synthetic metrics do not estimate public WiFi performance in Tunja.

## 26. Motivation and problem framing

Public WiFi planning involves time, place, capacity, and connectivity questions, but this repository does not have public WiFi telemetry. It therefore provides a controlled synthetic environment to demonstrate how a prediction workflow might be built and audited. Separately, it makes municipal MinTIC subscription records easier to inspect without treating them as WiFi usage measurements. This separation is central to the project's honest interpretation.

## 27. Intended audience and use cases

The project is intended for software reviewers, students, data/ML practitioners, and developers evaluating a portfolio implementation. Use it to inspect a synthetic end-to-end API/dashboard, compare chronological model runs, explore validation and provenance controls, or review descriptive connectivity records. Do not use the outputs for actual network planning or public-service decisions.

## 28. Objectives, scope, and non-goals

The objectives are reproducible examples, understandable evidence, and clear data boundaries. The system generates synthetic observations, trains demonstration models, serves scenario requests, and records experiment/audit metadata. It does not ingest public WiFi telemetry, locate real access points, predict real subscriber demand, guarantee availability, or certify models for deployment.

## 29. Dashboard feature catalog

- **Overview:** product scope, model availability, and workflow navigation.
- **Live Scenario / Scenario Prediction:** submits an illustrative request to the main API and displays class, connection estimate, and explanatory factors.
- **Demand Explorer, Geospatial Intelligence, and Network Analysis:** inspect generated history, simulated locations, and simulated network metrics.
- **Scenario Workbench:** compare synthetic scenarios and capacity allocation outputs.
- **Model Performance:** classification/regression diagnostics, chronological evaluation, and synthetic drift.
- **Experiment History and Experiment Orchestration:** browse saved scenario experiments and run allowlisted synthetic ML candidates.
- **Real Connectivity Intelligence:** inspect official municipal fixed-internet records separately from ML.
- **AI Assistant:** deterministic answers for supported project/data intents.
- **About:** architecture, operational, artifact, and audit diagnostics where available.

The app is `app/dashboard.py`; API-mediated operations use `src/wifi_tunja_smart_predictor/api_client.py`. Some views require generated runtime data or running local APIs.

## 30. Scenario prediction and target meaning

Scenario requests describe synthetic time and location categories. The classifier estimates the synthetic `demand_level`; the regressor estimates `connections_next_hour`. These outputs are demonstrations from fitted artifacts and generator assumptions. They are not connected-user counts, traffic measurements, or calibrated service-level forecasts. The API schemas and scenario service are documented in [scenario prediction](docs/scenario_prediction.md) and [the API guide](docs/api.md).

## 31. Deterministic assistant

The assistant uses a deterministic intent/provider structure rather than a hosted language model. Supported greetings, identity/capability questions, historical summaries, and scenario questions map to allowlisted tools and bounded context. Unsupported questions should receive a limitation or clarification response rather than an invented data result. See [assistant behavior and examples](docs/assistant.md).

## 32. Official connectivity records

The optional MinTIC integration retrieves municipality-level fixed-internet subscription/access records, validates the source shape, and uses a local snapshot when available. The dashboard can show reporting periods, provider/technology summaries, source refresh status, quality diagnostics, exports, and period comparisons where source data supports them. Subscription counts and provider concentration do not measure WiFi traffic, coverage, quality, congestion, or saturation. See [official connectivity](docs/official-connectivity.md).

## 33. Experiments, policies, and gates

The ML experiment orchestrator runs an allowlisted classifier or regressor against synthetic data using chronological partitions. Saved records carry configuration and provenance. Comparison rejects incompatible data/evaluation contexts; policy profiles define metric criteria; gates can report `PASSED`, `FAILED`, or `INCONCLUSIVE`. None of these workflows retrains production artifacts or promotes a model. See [orchestration](docs/experiment-orchestration.md), [comparison](docs/experiment-comparison.md), and [policy registry](docs/evaluation-policy-registry.md).

## 34. Drift, artifacts, and result traceability

Drift reports compare synthetic feature distributions and exclude targets/future information. Artifact inventory checks expected model files and metadata without silent retraining. Model-run reports carry fingerprints, versions, timestamps, and evaluation-window evidence where available. These controls improve local reproducibility; they do not demonstrate real-world accuracy or authenticity. See [drift monitoring](docs/synthetic-drift-monitoring.md), [artifact inventory](docs/model-artifact-inventory.md), and [model-run comparison](docs/model-run-comparison.md).

## 35. Audit evidence and offline tools

Policy evaluation history and audit records are stored locally in SQLite. Export manifests and verification-history commands support offline consistency checks and metadata summaries. Snapshot diagnostics and report comparison can inspect JSON/CSV evidence without using the application database. SHA-256 digests detect local inconsistencies under documented serialization; they do not prevent a privileged operator from rewriting records and digests. See [audit trail](docs/evaluation-audit-trail.md) and [audit exports](docs/evaluation-audit-export.md).

## 36. Data lifecycle and reproducibility

The local workflow generates raw synthetic CSV data, prepares features, trains classifier/regressor artifacts, and evaluates them. Docker `runtime-init` performs first-run initialization into named volumes; local scripts are available for development. Reproduction depends on source revision, dataset bytes, configuration, dependencies, and random seed—not merely on a model name. See [methodology](docs/methodology.md) and [data dictionary](docs/data_dictionary.md).

## 37. Configuration, environment, and dependencies

The package metadata in `pyproject.toml` defines Python dependencies and the supported minimum Python version. Runtime paths and application defaults are in `src/wifi_tunja_smart_predictor/config.py`; optional environment values are loaded by the application configuration. Never commit `.env` or Streamlit secrets. Docker uses Compose-defined service configuration and volumes. See [deployment](docs/deployment.md) and [Docker development notes](docs/docker-for-developers.md).

## 38. Persistence, retention, and backup

Compose named volumes retain generated datasets, models, and reports between normal `docker compose down` and restart. The SQLite experiment store and official-data snapshot have separate responsibilities and locations. Before deleting or backing up local volumes, stop services and identify which project data is needed. `docker compose down -v` removes this project's named volumes and causes synthetic initialization to run again; it does not preserve generated state.

## 39. Privacy and security status

Implemented measures include request-schema validation, allowlisted assistant data access, privacy-aware logs, local processing of uploaded diagnostics, and sanitized diagnostic responses in relevant modules. This is not a full production security program: authentication, authorization, TLS termination, managed secrets, rate limiting, and penetration testing are not supplied by the demo. Review [security](docs/security.md) and [limitations](docs/limitations.md) before deployment.

## 40. Troubleshooting and support

- If the dashboard cannot reach an API, check `docker compose ps` and `docker compose logs`; local development must start the expected API process first.
- If models or reports are missing, run the documented generator/preparation/training/evaluation sequence or initialize the Compose volumes.
- If official connectivity is unavailable, inspect refresh history and use a validated cached snapshot; cached data must not be described as live.
- If audit evidence is malformed or incompatible, inspect the CLI reason codes; do not edit saved historical evidence to make a check pass.

Report bugs and propose changes through the repository's GitHub Issues. Do not include credentials, user data, private exports, or local secrets in an issue.

## 41. Documentation navigation

Start with this README, then use [architecture](docs/architecture.md), [API reference](docs/api.md), [assistant guide](docs/assistant.md), [data dictionary](docs/data_dictionary.md), [methodology](docs/methodology.md), [deployment](docs/deployment.md), [security](docs/security.md), [limitations](docs/limitations.md), and the [complete release catalog](docs/release-history.md). The bilingual [glossary](docs/glossary.md) defines recurring terms. Documentation completeness is tracked in [the coverage checklist](docs/documentation-checklist.md).

## 42. Contributing and acknowledgements

Before proposing a change, identify the affected workflow and preserve the synthetic/official-data boundary. Add focused tests for behavior changes, update both language summaries and technical guides, and run `pytest -q`, `ruff check .`, and `black --check .`. Use focused Conventional Commits. The project is MIT licensed; see [LICENSE](LICENSE) from the repository root. Dataset and model outputs are generated for this project and are not official Tunja WiFi records.

## 43. Glossary

See the [bilingual project glossary](docs/glossary.md) for terms including chronological split, drift, provenance, synthetic data, MinTIC, and local verification digest.
