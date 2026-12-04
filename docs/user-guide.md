# User guide

This guide helps a first-time user start the dashboard, understand its sections, try the deterministic assistant, and find the API and command-line workflows. It describes the current repository implementation; the generated ML examples are synthetic demonstrations, not measurements or validated forecasts of public WiFi demand in Tunja.

## Choose a way to run the project

Docker Compose is the recommended first run because it initializes the generated dataset and model files before starting the APIs and dashboard. Install Docker Desktop (Windows/macOS) or Docker Engine and Compose v2 (Linux), start the engine, then use PowerShell, Terminal, or a shell from the repository root:

```text
git clone https://github.com/OAlexProgramerO/wifi-tunja-smart-predictor.git
cd wifi-tunja-smart-predictor
docker compose up --build
```

The first run can take longer while runtime initialization generates data and trains the demonstration models. When the services are healthy, open:

| What | URL |
| --- | --- |
| Streamlit dashboard | http://localhost:8501 |
| Main API interactive reference | http://localhost:8000/docs |
| Assistant API interactive reference | http://localhost:8001/docs |

The container image targets Linux x86-64. Docker Desktop can emulate this target on supported ARM hosts. The project does not include a separate native Windows model runtime; local Python commands are intended for Python 3.11 or newer. The pinned container runtime uses Python 3.12 on Linux x86-64.

## Local development

Use a virtual environment and install the project with its development tools. Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Linux or macOS shell (native execution depends on the local Python/platform dependency resolution; this release has not independently tested every distribution):

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
```

Generate and prepare data, then train and evaluate only when you intentionally want to create local synthetic artifacts:

```sh
python scripts/generate_synthetic_dataset.py
python scripts/prepare_data.py
python scripts/train_model.py
python scripts/evaluate_model.py
```

Start each service in a separate terminal from the repository root:

```sh
uvicorn api.main:app --reload --port 8000
uvicorn assistant_api.main:app --reload --port 8001
streamlit run app/dashboard.py
```

Keep both API processes available while using dashboard scenarios and chat. `python scripts/initialize_runtime.py` is the Docker initializer; for local development, the generation/preparation/training sequence above is easier to inspect step by step.

## Dashboard sections

| Section | What to explore |
| --- | --- |
| Overview | Project scope, current artifact readiness, and links into the main workflows. |
| Live Scenario | Submit a synthetic location/time scenario to the main API and inspect classification, connection estimate, explanation, and traceability. |
| Demand Explorer | Filter and summarize generated observations by time, demand, zone, or other supported fields. |
| Geospatial Intelligence | Explore simulated locations and zone-level patterns; coordinates and place labels are not an official AP inventory. |
| Scenario Workbench | Compare a baseline with bounded what-if assumptions for synthetic zones and capacity. |
| Network Analysis | Inspect generated network indicators and their relationship to the synthetic scenarios; this is not live telemetry. |
| Model Performance | Review saved classification/regression evaluation summaries and synthetic-data limitations. |
| AI Assistant | Ask supported questions in English or Spanish; answers use deterministic project data tools and no LLM service. |
| Advanced Prediction | Explore the existing prediction workflow with additional supported context. |
| Experiment History | Browse, inspect, compare, and export saved scenario/optimization experiment records. |
| Experiment Orchestration | Run allowlisted synthetic ML candidates and review their saved provenance. Runs do not replace production artifacts. |
| Real Connectivity Intelligence | Inspect official MinTIC municipal fixed-internet subscription records, their provenance, refresh history, quality, period comparison, and provider concentration. These records remain separate from synthetic ML workflows and do not measure WiFi traffic or quality. |
| About | Read architecture/system diagnostics, operational counters, and ML artifact inventory. Unavailable checks are distinguished from confirmed failures. |

Page and section names are taken from `app/dashboard.py`. Availability of data-dependent sections depends on successful runtime initialization and the relevant local snapshot.

## Try the assistant

The assistant is deterministic and tool-grounded. It does not need an LLM key, execute user code, or accept arbitrary SQL. Examples of supported questions include:

| English | Español |
| --- | --- |
| `How is demand historically?` | `¿Cómo es históricamente la demanda?` |
| `When is demand usually highest?` | `¿Cuándo suele ser más alta?` |
| `Compare two zones.` | `Compara dos zonas.` |
| `What day has the highest demand?` | `¿Qué día tiene mayor demanda?` |
| `Show experiment history.` | `¿Qué muestra el historial de experimentos?` |

You can also ask about the current dashboard section or a visible scenario. Predictions and assistant summaries about demand refer to the synthetic dataset. Official MinTIC fixed-internet counts are a separate descriptive source and are not interpreted as WiFi usage.

## API quick examples

The interactive OpenAPI pages at `/docs` and `/openapi.json` are the source of truth for full typed request and response schemas. The main API uses port 8000; the assistant uses port 8001. Example health response:

```sh
curl http://localhost:8000/health
```

```json
{"status":"ok","project":"WiFi Tunja Smart Predictor","version":"1.0.0"}
```

Ask the assistant:

```sh
curl -X POST http://localhost:8001/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"How is demand historically?"}'
```

The response contains a natural-language `answer`, an `intent`, and source/provenance fields when relevant. To query an allowlisted synthetic dataset aggregate, the assistant API accepts a bounded structured query:

```sh
curl -X POST http://localhost:8001/dataset/query \
  -H 'Content-Type: application/json' \
  -d '{"metric":"count","group_by":["demand_level"],"filters":{"hour":18}}'
```

Common main API groups include `GET /health`, `GET /ready`, `GET /model-info`, `GET /model-diagnostics`, `POST /predict`, `GET /locations`, `POST /scenario/predict`, `POST /evaluation/temporal`, and the `/experiments` and `/ml-experiments` history, report, comparison, policy, gate, and audit routes. The `/connectivity` routes read official MinTIC records and their saved provenance. For methods, parameters, filters, error codes, and complete examples, see the [API reference](api.md); Swagger UI shows the active schema for this checkout.

Successful `POST` creation routes generally return HTTP 201, schema validation errors return HTTP 422, unavailable required runtime resources may return HTTP 503, and missing saved IDs return HTTP 404. Use the route-specific schema in OpenAPI rather than guessing required fields. Do not send credentials or personal information in sample requests.

## Data and model commands

Run commands from the repository root. The generator creates synthetic source rows; preparation validates and engineers features; training writes local classifier/regressor artifacts; evaluation writes synthetic diagnostics. `python scripts/generate_drift_report.py --evaluation-split validation` produces a versioned distribution report without retraining. Drift is a statistical comparison, not proof of real-world model degradation.

Refresh official municipal data explicitly with `python scripts/refresh_official_data.py` when online access is available. It uses the existing source and local snapshot behavior. A cached snapshot may be stale and is labeled accordingly; a refresh failure preserves the last valid snapshot. It is never labeled as live data.

## Offline audit export verification CLI

Verify a downloaded JSON/CSV audit export against its matching manifest without starting the app or using a network/database:

```powershell
python scripts/verify_audit_export.py audit-export.json audit-export.manifest.json
python scripts/verify_audit_export.py audit-export.csv audit-export.manifest.json --save-history verification-history.sqlite
python scripts/verify_audit_export.py history summary --store verification-history.sqlite --format csv
```

The verifier exits `0` for `VALID`, `1` for `INVALID`, and `2` for `UNSUPPORTED` (history/storage errors are also nonzero). Saved history is opt-in and stores verification metadata, not exported rows. A valid local digest detects consistency with its manifest but does not prove authenticity or tamper-proof storage. See the [audit export guide](evaluation-audit-export.md) for filters, summary commands, snapshots, and comparison tools.

## Configuration, storage, and safe cleanup

Compose defaults work without an `.env` file. The primary settings are:

| Variable | Default | Purpose |
| --- | --- | --- |
| `RANDOM_SEED` | `42` | Existing synthetic generation/model seed. |
| `LOG_LEVEL` | `INFO` | Application log level. |
| `CORS_ALLOWED_ORIGINS` | Local dashboard origins | Browser origins allowed by the API. |
| `MAIN_API_HOST_PORT`, `ASSISTANT_API_HOST_PORT`, `DASHBOARD_HOST_PORT` | `8000`, `8001`, `8501` | Host loopback ports. |
| `MAIN_API_URL`, `ASSISTANT_API_URL` | Compose service URLs | Dashboard server-side API destinations. |
| `EXPERIMENT_DB_PATH`, `OFFICIAL_DATA_DB_PATH` | Internal project paths | SQLite locations for experiment and official connectivity stores. |
| `SOCRATA_APP_TOKEN` | Unset | Optional upstream request token; never paste a real token into documentation or commit it. |

Full Compose defaults and validation rules are in [deployment](deployment.md). Named volumes retain generated data, models, reports, experiment history, and connectivity snapshots across `docker compose down`. Back them up with the Docker volume mechanism appropriate to your host before maintenance. `docker compose down -v` removes all volumes belonging to this Compose project; use it only when you deliberately accept losing those local resources. It does not remove Git-tracked source files.

## Troubleshooting

| Symptom | First checks |
| --- | --- |
| Services do not start | `docker compose ps --all`, then inspect `docker compose logs runtime-init main-api assistant-api dashboard`. |
| Docker command cannot reach engine | Start Docker Desktop/Engine; run `docker info` and `docker compose version`. |
| Dashboard cannot call APIs | Inside Compose use `main-api:8000` and `assistant-api:8001`; do not use container-local `localhost`. Check health/readiness and port conflicts. |
| Models/data are unavailable | Check runtime initialization and volume state. Local training is explicit; API requests do not silently retrain. |
| Official connectivity endpoint has no data | Check refresh history/source availability. A cached snapshot may be stale; unavailable is not zero and cached is not live. |
| A CLI evidence file is rejected | Confirm that export and manifest are a matching pair and inspect the result/status. Do not edit evidence just to make verification pass. |

For full health/readiness semantics and deployment recovery steps, see [deployment](deployment.md) and [Docker development](docker-for-developers.md). Forecast metrics and predictions in this project are based on synthetic data only. MinTIC records are descriptive fixed-internet subscription statistics, not WiFi traffic, coverage, quality, congestion, or saturation measurements.
