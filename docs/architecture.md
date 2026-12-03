# System architecture

Originally introduced for product V9.2.0 / package 0.9.2, this guide documents the implementation-level architecture retained by V10.0.0 / package 1.0.0. It supplements the [V9 overview proposal](v9-architecture-proposal.md); the diagrams describe the current code and data boundaries, not a new architecture introduced by the stable-version bump.

V9.0 integrates existing workflows through the Overview navigation map; domain services, databases, and API contracts remain independent. See the [V9 architecture proposal](v9-architecture-proposal.md) for the scope and data-boundary rationale.

## Components

```mermaid
flowchart LR
    User[User] --> UI[Streamlit dashboard]
    UI -->|HTTP JSON| Main[Main FastAPI service]
    UI -->|HTTP JSON| Assistant[Assistant FastAPI service]
    Main -->|bounded request metrics| MainMetrics[(In-process metrics)]
    Assistant -->|bounded request metrics| AssistantMetrics[(In-process metrics)]
    UI -->|read-only operational summary| Main
    Main -->|health and metrics check| Assistant
    UI -->|read-only artifact inventory| Main
    Main --> Inventory[ML artifact inventory]
    Inventory --> Models[(Persisted classifier and regressor)]
    Inventory --> Metadata[(Training and evaluation metadata)]
    Main --> Synthetic[ Synthetic ML pipeline ]
    Synthetic --> Data[(Synthetic dataset volume)]
    Synthetic --> Models[(Persisted classifier and regressor)]
    Main --> Experiments[(SQLite experiment history)]
    Assistant --> Data
    Assistant --> Models
    UI -->|local refresh command| Ingestion[MinTIC ingestion script]
    Ingestion --> Source[Official MinTIC Socrata dataset]
    Ingestion --> Snapshot[(Official connectivity SQLite snapshot)]
    Main -->|read-only snapshot| Snapshot
    Assistant -->|read-only snapshot| Snapshot
    Init[runtime-init Compose service] --> Data
    Init --> Models
    Init --> Experiments
    Init --> Snapshot
```

The diagram shows data and request responsibilities, not current process health. Docker Compose starts `runtime-init` once, then starts the main API and assistant API after initialization completes. The dashboard waits for both APIs to pass their configured `/ready` health checks. Named volumes preserve generated datasets, model artifacts, reports, experiments, and the optional official-data snapshot.

## Responsibilities

- **Streamlit dashboard:** Presents the synthetic prediction and analysis workflows, saved experiments, assistant interface, and the optional Real Connectivity Intelligence section. It calls both FastAPI services over HTTP.
- **Main FastAPI service:** Serves synthetic predictions, model metadata, experiments, and read-only MinTIC analytics. Its `/ready` check verifies required runtime data/model assets are usable.
- **Assistant API:** Provides deterministic, tool-grounded chat and allowlisted dataset queries. It does not use an LLM. Its `/ready` check verifies its required synthetic data and model artifacts.
- **Synthetic ML pipeline:** Creates synthetic WiFi-demand data, prepares features, trains/evaluates the classifier and regressor, and persists their artifacts and diagnostics. Prediction APIs load those persisted models; they do not train models per request.
- **Official MinTIC ingestion:** `scripts/refresh_official_data.py` obtains the official fixed-internet dataset, validates/normalizes the municipality records, records provenance, and stores a local SQLite snapshot. Refresh is explicit/on demand; the source is not polled continuously.
- **SQLite persistence:** The experiment database stores saved synthetic scenario runs. A separate SQLite database stores raw and normalized MinTIC source records, validation, batch provenance, and refresh history. These datasets are not joined into ML training or predictions.
- **Docker Compose:** `runtime-init`, `main-api`, `assistant-api`, and `dashboard` are separate services. The three long-running services have HTTP health checks; Compose dependencies gate startup on runtime initialization and API readiness.
- **Operational observability:** Shared API middleware records bounded per-service request counts, HTTP response statuses, error counts, and monotonic durations in process memory. It stores no request content or sensitive headers. The dashboard reads a diagnostics summary through the main API, which probes the assistant using its health and metrics routes.

## Main data flows

1. **Synthetic prediction:** `runtime-init` creates the synthetic dataset and persisted model/report assets. The dashboard sends a scenario to the main API, which loads the persisted models and returns a prediction with traceability. Synthetic predictions and evaluation metrics do not validate real WiFi demand in Tunja.
2. **Assistant request:** The dashboard sends a chat or structured query to the assistant API. The deterministic assistant routes the request through existing tools and reads synthetic dataset/model resources as needed.
3. **Official connectivity:** An operator explicitly runs the refresh script. Validated source rows and provenance are persisted locally. The dashboard and both APIs read the local snapshot for municipal descriptive analysis, exports, period comparison, quality diagnostics, and provider concentration. Cached/stale snapshots are identified separately from live source access.

## API communication and health

The dashboard uses `MAIN_API_URL` (default `http://127.0.0.1:8000`) and `ASSISTANT_API_URL` (default `http://127.0.0.1:8001`) to communicate with the APIs. In Compose, service DNS names are used for these URLs. `/health` indicates that an API process responds; `/ready` checks required runtime assets. A health response alone does not establish model quality or real-world validity.

V7.6.0 adds `GET /architecture/diagnostics` to the main API. The endpoint reports component responsibilities with the result and scope of each available check. It does not inspect a Docker daemon. Unconfigured or unreachable dependencies are shown as unverified/unavailable, separate from a verified not-ready or failed check. It omits filesystem paths, credentials, and environment-variable values. The dashboard marks its own status only while its diagnostics section is rendering.

V7.7.0 operational observability flow: each API's shared middleware records its route-template, status, error count, and duration in a bounded in-process registry. Main API `GET /observability/diagnostics` returns its metrics and probes assistant `GET /observability/metrics` for availability, readiness, and metrics without exposing the configured URL. The existing dashboard presents a compact summary and labels an unavailable probe as unknown. Counters reset when a service restarts; they are not durable monitoring or an alerting system. Synthetic ML records and official MinTIC analytics remain separate.

V7.8.0 adds a read-only ML artifact inventory route and dashboard summary. It compares classifier/regressor files with validated training metadata and the saved evaluation report, reports missing/incomplete/stale compatibility states, and never loads a training command or changes model files. See the [model artifact inventory guide](model-artifact-inventory.md). This inventory covers only synthetic ML assets; official MinTIC records and snapshots are outside its scope.

V7.9.0 adds a read-only view over the persisted classifier and regressor candidate evaluation tables. Comparisons stay within one task and use the shared recorded train/validation/test windows; mismatched dataset fingerprints or windows suppress metric deltas. The dashboard and API do not train models or mutate artifacts. Only the latest candidate tables are retained, so this is not a historical training-run archive. See the [model run comparison guide](model-run-comparison.md).

V8.0.0 adds synthetic feature drift monitoring. It compares only allowlisted model input features from the chronological synthetic training partition and a selected validation/test partition; target columns are excluded before statistics are calculated. The GET endpoint computes without writing, while an explicit CLI command stores a versioned report. Official MinTIC data is outside this flow. See the [synthetic drift monitoring guide](synthetic-drift-monitoring.md).

## Data boundaries

Synthetic access points, locations, demand observations, model features, training labels, fitted model artifacts, predictions, and scenario results remain synthetic. MinTIC records are official descriptive fixed-internet subscription/access counts at Tunja municipal and quarterly granularity. They are persisted separately and are not inputs to the synthetic ML training or predictions. The official source does not measure public WiFi traffic, coverage, service quality, congestion, or saturation.

## Historical architecture and implementation notes

V8.1 adds a bounded synthetic ML experiment orchestration layer. A validated task-specific configuration passes from the API to a reusable service; it loads the synthetic dataset, applies the shared chronological split, fits one allowlisted candidate, calculates task-appropriate metrics, and stores lifecycle/provenance in an additive table in the existing SQLite experiment database. The dashboard submits configurations and reads persisted records/reports. Candidate pipelines are not persisted and production artifacts are not modified. See [experiment orchestration](experiment-orchestration.md).

V6.1 adds a pure integer allocation optimizer to the existing scenario workbench. The main API orchestration obtains fixed regressor predictions and records allocation results in the current SQLite experiment JSON; no new service, database, table, model fit, or model artifact change is introduced. Shared JSON/Markdown reports expose schema 1.3 and tolerate historical records without optimization metadata. The Streamlit workbench offers comparison and optimization flows in the same section. Product release V6.1.0 is published as tag `v6.1.0`; package and Docker image versions are `0.6.1`. See the [optimization guide](optimization.md), [API reference](api.md), and [V6.1 validation record](releases/v6.1.0.md).

V6.2.0 extends the same workbench with bounded sensitivity analysis over saved optimization runs. It reuses stored synthetic demand and the V6.1 optimizer, persisting additive result JSON in the current SQLite store; it adds no table, migration, model fit, or model artifact. Report schema 1.4 exposes the optional analysis and reads historical records. Product V6.2.0 is published as tag `v6.2.0`; package and Docker image versions are `0.6.2`. See the [V6.2.0 validation record](releases/v6.2.0.md). See [sensitivity and robustness](robustness.md) and the [API reference](api.md).

Scenario experiment flow: dashboard/API request → existing `ScenarioPredictionService` for each synthetic zone → deterministic capacity allocation and aggregate metrics → SQLite transaction → compatible comparison and report serialization. The experiment database is initialized by `runtime-init`; no model training or model artifact mutation occurs inside scenario requests.

### ML experiment flow (V8.1)

The separate ML experiment API validates a task-specific configuration and idempotency key, then calls `MLExperimentOrchestrator` → synthetic dataset loader → shared chronological split → one allowlisted sklearn candidate → existing task metric function → additive `ml_experiments` SQLite table. The Streamlit orchestration page consumes create/list/detail/report routes; it does not fit models in callbacks. Classification and regression select their own target and candidate catalog. Only `MODEL_INPUT_COLUMNS` are passed to `.fit`; target values are passed as labels. The candidate pipeline remains in memory, so no candidate artifact fingerprint is claimed. This boundary is independent of scenario-planning history and official connectivity ingestion. Future V8 features can add orchestration policy or metadata behind the service/store contracts without moving execution into API or UI modules.

V8.2 adds `MLExperimentComparisonService` and a pure compatibility/metric engine over those persisted ML runs. It reads completed records without writes, validates provenance and chronological windows, and emits all pairwise comparisons; the API and existing orchestration page present those reports. It remains separate from scenario planning and the MinTIC pipeline and never declares a universal best model. This service boundary can be incorporated into a future V9 unified experiment workspace.

### Automated evaluation gates (V8.3)

`MLExperimentGateService` reads saved ML runs and delegates to a deterministic threshold engine. The engine reuses the V8.2 comparison compatibility contract to validate that selected runs share task, synthetic dataset fingerprint, runtime/configuration, and chronological evaluation windows before judging criteria. The API accepts task-specific metric thresholds and returns per-run `PASSED`, `FAILED`, or `INCONCLUSIVE` results with criterion explanations and versioned provenance. The existing Experiment Orchestration page configures criteria and displays/downloads the report. This flow is read-only: it does not retrain, modify artifacts, or promote candidates; official MinTIC data is not part of it.

### Reusable evaluation policy registry (V8.4)

The policy registry adds an immutable `ml_evaluation_policies` table to the existing SQLite store, keyed by `(policy_id, version)`. `MLEvaluationPolicyService` validates and writes new profiles/versions, retrieves the exact selected version, and delegates experiment evidence checks to the V8.3 gate engine. The API supports paginated profile/version retrieval and evaluation reports; the existing orchestration dashboard browses profiles, selects historical versions, and exports a report. Policy metadata and criteria are version-scoped; no update/delete operation exists. Policies evaluate persisted synthetic experiment evidence and remain separate from MinTIC analytics and production model artifacts.

### Policy evaluation run history (V8.5)

Applying a policy now writes the complete versioned result into `ml_policy_evaluation_runs`, keyed by a unique run ID and indexed by timestamp, policy/version, and experiment. The append-only history row preserves policy criteria, criterion outcomes, and saved experiment/dataset/chronological provenance even after newer policy versions are created. Read APIs filter and paginate these records, return immutable details/JSON reports, and compare two runs through a pure compatibility service. Comparison suppresses criterion deltas when experiment, policy profile, task, synthetic fingerprint, evaluation window, evaluator version, or metric/operator criteria differ; missing criterion evidence produces a partial report. The dashboard consumes the same endpoints to browse, inspect, filter, and compare runs. No model artifacts or experiment records are changed, and official MinTIC data is excluded.

### Policy evaluation audit trail (V8.6)

Creating a policy run now inserts the existing run row and a privacy-safe event in the additive `ml_policy_evaluation_audit` table in one SQLite transaction. The event stores a link to the run plus the experiment, policy/version, UTC timestamp, application execution source, outcome, and synthetic task/dataset/split provenance. Canonical event JSON uses sorted keys, compact separators, unescaped Unicode, and rejects non-finite numbers; a local SHA-256 digest is calculated over the resulting UTF-8 bytes. Read APIs list/filter/paginate events and verify each event against its digest, indexed fields, and linked run/report; the existing orchestration dashboard displays history, details, and verification states. Missing events are `UNVERIFIABLE`; digest/reference inconsistencies are `INVALID`; consistent supported records are `VERIFIED`. Older runs are not rewritten, and official MinTIC records remain outside the audit flow. This local digest detects inconsistencies but cannot prove authenticity or prevent a privileged operator from changing both event and digest.

### Audit evidence exports (V8.7)

The existing policy-audit service now takes one full filtered, deterministically ordered snapshot for JSON or CSV export and applies the existing verifier to each event. JSON includes export schema, generation time, applied filters, count, and allowlisted audit/run/policy/experiment/digest/status/provenance fields. CSV has a metadata row followed by event rows; both formats retain metadata for empty results. The API uses the same filter semantics as audit history but removes page size/offset so all matches are exported. Dashboard download controls call these read-only endpoints. Serialization uses an explicit allowlist, never arbitrary event or run-report bodies. Invalid or malformed events remain labeled appropriately and do not break filtered export. Existing audit rows and SHA-256 digests are not modified; the documented local consistency limitations remain.

### Offline audit export verification (V8.8)

JSON and CSV exports have a separate downloadable manifest. The dashboard creates a matching manifest directly from the exact downloaded bytes, while the API exposes manifest metadata for external consumers. A standard-library command parses either format into the same validated allowlisted record objects, serializes the ordered record array with sorted keys/compact UTF-8 JSON, and checks the manifest SHA-256 without reading SQLite or making network calls. `VALID`, `INVALID`, and `UNSUPPORTED` distinguish matching evidence, malformed/altered evidence, and unknown schema/format/canonicalizer versions. The manifest covers records, count, and filters; it does not make the digest a signature or prevent replacing both files. All records remain synthetic ML audit evidence and are separate from official MinTIC data.

**The dataset is synthetic and was generated for software development, machine learning experimentation, demonstration, and portfolio purposes.** Coordinates and access-point identifiers do not correspond to real public WiFi infrastructure in Tunja.

Runtime and development dependency declarations live in `pyproject.toml`. `requirements.lock` is generated from the runtime dependencies for Python 3.12/Linux x86-64 and installed with hash verification in the image. Compose pins `linux/amd64`; local development supports Python 3.11+ and installs the `dev` extra without using the container-only lock.

## ASCII diagram

```
                    +------------------------------+
                    | scripts/generate_synthetic_  |
                    | dataset.py  (seed=42)        |
                    +--------------+---------------+
                                   | CSV
                                   v
                    data/raw/wifi_tunja_public.csv
                                   |
          +------------------------+------------------------+
          |                        |                        |
          v                        v                        v
   scripts/prepare_data.py   notebooks (EDA)         tests (fixtures)
          | load / validate / dedupe / engineer
          v
   data/processed/*.csv
          |
          v
   scripts/train_model.py
          | temporal split -> sklearn Pipeline fit on TRAIN only
          v
   models/wifi_demand_classifier.joblib + wifi_demand_regressor.joblib
          |                          \
          v                           v
   scripts/evaluate_model.py    src/.../models/predict.py
          | reports/                   |
          v                    +-------+--------+
   reports/metrics, figures    |                |
                               v                v
                         api/ (FastAPI)   app/dashboard.py
                               |                |
                               + assistant_api/ + tests/
```

## Layers

### Data layer (`src/wifi_tunja_smart_predictor/data/`)

- `loader.py` locates the CSV from the repository root and parses timestamps.
- `validator.py` separates **expected** quality issues (generator-injected missingness and a few duplicates) from **critical** contract violations (missing schema, invalid targets, unparsable timestamps).

### Feature engineering layer (`features/engineering.py`)

- Cyclical calendar encodings and prediction-time ratios.
- Implemented as a stateless sklearn transformer so the same code is persisted with the model.
- Never reads `demand_level` or `connections_next_hour`.

### Preprocessing layer (`preprocessing/pipeline.py`)

- `ColumnTransformer`: median imputation + optional scaling for numerics; most-frequent imputation + `OneHotEncoder(handle_unknown="ignore")` for categoricals.
- Fitted only after the temporal split, on training rows.

### Model layer (`models/train.py`, `models/regression.py`, `models/evaluate.py`)

- Five baseline classifiers with bounded hyperparameters.
- Comparison table written to `reports/metrics/model_comparison.csv`.
- Selection uses **validation F1** for class `HIGH`. Test metrics are reported for all models and are not used for selection.
- Separate next-hour connection regressors are selected by validation MAE and persisted with independent metadata.
- A split-conformal interval uses validation absolute residuals; test coverage is reported separately.

### Inference layer (`models/predict.py`)

- `load_model`, `predict_demand`, `predict_probability`.
- Shared by FastAPI and Streamlit.

### API layer (`api/`)

- The original `/health`, `/model-info`, and `/predict` contracts remain available; V3 adds `/locations` and `/scenario/predict`.
- OpenAPI at `/docs`.

### Dashboard layer (`app/dashboard.py`)

- Overview, scenario prediction, demand explorer, geographic analysis, network analysis, model performance, assistant, advanced prediction, and about.
- Location/time scenario construction runs through shared package services. Frames and model resources are cached.

### Assistant layer (`assistant/`, `assistant_api/`)

- Deterministic intent routing invokes fixed prediction, location, model metadata, and aggregate-query tools.
- Dataset queries use strict allowlists; assistant input is never executed as code or SQL.
- Session context is bounded, process-local, and non-durable.

### Testing layer (`tests/`)

- Fast unit tests with in-memory frames. CI does not train on 60,000 rows.

## End-to-end flow

1. Generate the immutable source CSV with `scripts/generate_synthetic_dataset.py`.
2. `scripts/prepare_data.py` validates it, removes exact duplicates in a derived copy, and writes processed data.
3. `scripts/train_model.py` splits chronologically, fits candidate pipelines on train, chooses by validation F1, and writes the selected artifact and metadata.
4. `scripts/evaluate_model.py` evaluates the saved artifact on the held-out test period and writes metrics and figures.
5. Scenario APIs, dashboard, and assistant use the same scenario builder and model service. Tests use small in-memory data and injected models.

## Modeling location of identifiers

`wifi_id`, `zone_id`, and `zone_name` are **not** model inputs. `zone_name` is a one-to-one proxy for `zone_id` and would act as a location dummy. **`zone_type`** is used instead: it describes synthetic land use and can generalise across access points.

## Runtime resource reuse (V3.6)

The API and dashboard retain their existing bounded service/model/data caches. The assistant owns one normalized `DatasetQueryEngine` and the dataset query route reuses it; it does not rebuild a full frame for each request. Scenario construction computes deterministic analog feature baselines alongside the scenario features, and the explanation step consumes those values rather than reselecting analog rows from a copied historical frame. No prediction model, features, endpoint schema, or dashboard behavior changed. See [performance notes](performance.md).

## Local container topology and runtime resources (V3.9 implementation)

```text
docker compose up --build
          |
          v
 runtime-init (only for empty named volumes)
   generate → prepare → train existing pipeline
          |
     successful exit
       /       \
      v         v
 main-api    assistant-api
   |  \          |
   |   \         | /chat
   |    v        v
   +-- dashboard (server-side Compose DNS clients)

runtime-data, runtime-models, runtime-reports
       initialized once, mounted read-only by app services
```

The initializer refuses to overwrite a partially initialized volume and validates complete existing model bundles before reuse; invalid artifacts fail initialization without being replaced. A failed initialization blocks API and dashboard startup; its stage output is available with `docker compose logs runtime-init`. Normal `docker compose down` preserves generated volumes and avoids retraining on the next start. `docker compose down -v` removes the Compose project's generated volumes for an explicit synthetic-data reset. See [deployment](deployment.md) for commands and failure recovery.

Both APIs retain `/health` as a process liveness check. `/ready` checks required datasets, model and metadata files, comparison reports, deserialization of both models, and consistency of model versions and feature metadata. `/model-info` separates the application package version from the classifier artifact version. Compose starts APIs after initialization succeeds and the dashboard only after both APIs pass readiness. A separate standard-library smoke script exercises the real HTTP APIs from the dashboard container's network context. This setup remains a local synthetic demonstration and does not imply real-world forecast validity.

## Observability (V3.7)

Both FastAPI services install the shared request observability middleware outside the existing body-limit, security-header, and CORS middleware. It validates or generates a request ID, places it in a request-scoped context, returns it in `X-Request-ID`, and emits one monotonic-timed lifecycle event. API routes and the assistant service emit safe business-operation events using that context. The shared formatter writes JSON records; no request body or conversation is persisted. See [observability](observability.md).

## Component module map (implementation reference)

| Area | Main modules | Responsibility |
| --- | --- | --- |
| Runtime/configuration | `config.py`, `deployment.py`, `initialize_runtime.py` | Resolve paths and versions; inspect runtime asset readiness; initialize generated assets in Compose. |
| Synthetic data/ML | `data/`, `features/`, `preprocessing/`, `models/` | Validate/load generated observations, engineer features, train/evaluate and load model artifacts. |
| Scenario/optimization | `scenarios/`, `capacity/`, `optimization/`, `simulation/` | Build scenario inputs, call existing estimators, allocate capacity, calculate synthetic scenario results. |
| Experiment records | `experiments/store.py`, `experiments/ml_store.py` and services | Persist scenario experiments separately from ML experiment/policy/audit records. |
| Official connectivity | `connectivity/mintic.py`, `connectivity/analysis.py`, `api/routes/connectivity.py` | Retrieve/validate MinTIC source records, maintain refresh history/snapshots, and report municipal descriptive analysis. |
| APIs | `api/main.py`, `api/routes/`, `assistant_api/main.py` | Expose prediction/experiments/connectivity and deterministic assistant contracts. |
| Presentation | `app/dashboard.py`, `api_client.py` | Render Streamlit pages and call API routes from the server side. |
| Cross-cutting | `observability/`, `api/security.py` | Correlate requests, emit bounded privacy-aware events, apply CORS, size limits, and response headers. |

## Compose services and volume permissions

Compose defines four services: `runtime-init`, `main-api`, `assistant-api`, and `dashboard`; named volumes are separate resources. The initializer writes the `runtime-data`, `runtime-models`, `runtime-reports`, `runtime-experiments`, and `runtime-connectivity` volumes. The main API mounts generated inputs/models/reports/connectivity read-only and experiment storage read-write; assistant mounts those sources read-only. Dashboard mounts most data read-only and connectivity read-write for refresh/snapshot operations. Service ports bind to loopback by default. The application image runs as an unprivileged UID with a read-only root filesystem, dropped capabilities, `no-new-privileges`, and a bounded temporary filesystem. These container settings are implemented in `compose.yaml`; they are not a substitute for an external production security review.

## Request lifecycles

### Scenario request

1. Streamlit validates a user selection and calls the main API client.
2. Request middleware applies configured CORS, body-size, security-header, and request-correlation behavior.
3. Pydantic validates the request; the route resolves synthetic location/time inputs and obtains the shared scenario service/model artifacts.
4. The service returns a response containing scenario outputs and traceability; safe operation logs include timing/request ID but not the full request body.

### Assistant request

1. Dashboard sends a validated chat or dataset-query schema to the assistant API.
2. The deterministic service selects an allowlisted intent/tool; aggregate queries use fixed data access operations.
3. Errors return bounded messages and structured codes; no external language model is called.
4. Conversation context, when used, is bounded process-local state, not durable cross-restart history.

### ML experiment request

1. Main API validates task, candidate, hyperparameters, and idempotency key.
2. `MLExperimentOrchestrator` loads the synthetic dataset, creates chronological partitions, fits an allowlisted candidate, calculates task metrics, and stores lifecycle/provenance metadata.
3. The dashboard reads list/detail/report endpoints. Candidate pipelines remain in memory and production artifacts are not replaced.

### Official-data refresh/read

1. Explicit dashboard refresh or the refresh script requests the configured official source.
2. Source records pass schema and municipality/period validation before the snapshot is updated; attempt history is recorded.
3. Analysis/API reads use the validated local snapshot when available. A stale snapshot is identified as cached, never live.
4. This flow remains separate from ML data loading, training, evaluation, and predictions.

## Persistence boundaries

The scenario experiment store, ML experiment/policy/audit store, and official connectivity store have distinct responsibilities even where the deployment groups experiment files on one volume. Existing store modules create their own SQLite tables lazily or during service initialization. Scenario records capture synthetic planning inputs/results; ML tables track candidate runs and policy evidence; connectivity tables retain source batches/rows and refresh attempts. No official rows are supplied to ML feature or target loading. Offline audit-export verification can run without opening any of these stores.

## API contracts and error behavior

The main API includes health/readiness/model diagnostics and prediction routes; scenario experiment routes; `/ml-experiments` plus compare/gate/policy/audit routes; `/drift/monitor`, `/model-runs/comparison`, `/model-artifacts/inventory`, architecture/observability diagnostics; and `/connectivity/*` routes for official descriptive records. The assistant API separately exposes chat, dataset query, health/readiness, and process metrics. Route names and schemas are authoritative in FastAPI source and generated `/docs`; this guide summarizes groups and is not a replacement for OpenAPI.

Request schema failures are returned as HTTP 422 with a bounded `invalid_request` detail in the main API. Missing model artifacts become 503; prediction-input processing errors become 400. The assistant maps unsupported aggregate queries to 422 and internal failures to a generic 500 message while logging a safe category. The body-limit middleware rejects oversized mutation requests with 413. Readiness is deeper than liveness and checks runtime assets/models; an unavailable dependency is not described as healthy. Dashboard clients surface service failures as messages rather than printing secrets or raw response bodies.

## Dependency and configuration management

`pyproject.toml` is the package source of truth for Python metadata and runtime/development dependency ranges. `requirements.lock` pins and hashes the container runtime dependency set for the configured Linux target; local development installs the `dev` extra. Docker Compose provides default service URLs and volume paths; `config.py` reads documented environment settings such as random seed, dataset/model paths, and store paths. Optional credentials must remain outside version control. See [deployment](deployment.md) and [security](security.md).
