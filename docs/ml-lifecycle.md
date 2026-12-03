# Synthetic data and ML lifecycle

## Scope and data boundary

The generator, training/evaluation pipeline, scenario predictions, ML experiments, and drift monitor operate on synthetic observations only. The optional MinTIC flow is descriptive fixed-internet subscription data, stored separately. No official connectivity records are loaded into ML feature frames, labels, experiment comparisons, policy gates, or drift reports.

## Dataset generation and schema

Run `python scripts/generate_synthetic_dataset.py` from the repository root to write `data/raw/wifi_tunja_public.csv`. The generator is seeded (default seed 42), creates hourly observations for 30 synthetic access points in 12 generic synthetic zones over the configured 2024–2025 period, and includes warm-up history for valid lags. It deliberately injects a small amount of missingness and duplicate rows to exercise quality handling. Coordinates and place labels are simulated, not mapped to real APs or venues.

The source schema contains time/calendar fields, synthetic geography/zone identifiers, weather/event/activity features, network snapshot values, lagged historical features, and two targets: `demand_level` and `connections_next_hour`. The complete field list and role classification are in the [data dictionary](data_dictionary.md). Prediction `timestamp` is the start of the forecast hour; `connections_next_hour` covers that hour.

## Validation and preparation

`python scripts/prepare_data.py` loads the raw source, validates required columns, parseable timezone-naive timestamps, allowed categories, numeric ranges, finite values, target labels, expected-missing rates, duplicates, and temporal lag consistency. Critical contract violations fail preparation; generator-injected expected missingness/duplicates are reported. Preparation removes exact duplicate rows in the processed copy, engineers cyclical/calendar/history features, writes the processed dataset, and leaves the raw source intact.

## Features and leakage safeguards

The model input allowlist is `MODEL_INPUT_COLUMNS` in `config.py`; both baseline training and inference select this list explicitly. Targets and identifiers are not model inputs. Lag features are constructed from observations strictly before the row's prediction timestamp; network snapshot features refer to the hour that has just ended. The generator/validator reject known leaky columns and verify lag values against prior observations. Temporal drift monitoring independently selects the same allowlist and excludes target/future data.

## Chronological training and selection

`temporal_split` in `models/train.py` sorts by timestamp and applies configured cutoff boundaries to form training, validation, and test periods. The split does not randomly shuffle observations. Baseline candidates fit on training only; validation is used to select the classifier by F1 and the regressor by validation MAE. The test partition is held for final evaluation and should not be repeatedly used to tune candidates.

Run `python scripts/train_model.py` to fit the configured baseline candidates and save selected model artifacts plus metadata/metrics under `models/` and `reports/metrics/`. Randomized estimators receive the shared configured seed. `python scripts/evaluate_model.py` verifies model fingerprints against metadata, evaluates the temporal test partition, and writes diagnostics and plots. These generated files are runtime outputs and may be ignored by Git.

## Metrics and interpretation

Classification reports accuracy, positive-class precision/recall/F1, optional ROC-AUC, and confusion matrix details. Regression reports MAE, RMSE, R², and uncertainty diagnostics where available. Class balance and per-class metrics matter; regression error values are measured in the synthetic target's connection-count units. The test results characterize only generated observations and selected temporal windows. They are not evidence of real-world public WiFi forecast accuracy.

Temporal evaluation can also evaluate bounded expanding windows. Reports include window boundaries, counts, metrics, model/artifact provenance, and synthetic dataset fingerprints. The API route is `POST /evaluation/temporal`; it evaluates the existing stored models and does not retrain them.

## Persisted artifacts and provenance

Classifier and regressor artifacts are stored separately with metadata, model/runtime versions, feature contracts, training/evaluation windows, metrics, and SHA-256 fingerprints. Inventory checks report missing or inconsistent artifacts without silently retraining. A fingerprint identifies file bytes for local consistency; it is not a signature or proof of authorship. Training and model replacement are explicit script operations; API predictions load existing artifacts.

## Experiment workflows

`POST /ml-experiments` validates an allowlisted candidate/configuration, runs it synchronously against the synthetic dataset, and records lifecycle/configuration/provenance in SQLite without persisting a new candidate artifact. Saved runs can be compared only when task, dataset fingerprints, chronological windows, and relevant settings are compatible. Evaluation policies and gates judge saved evidence against explicit criteria; they do not promote models. Policy evaluation and audit records are additive historical evidence.

## Drift monitoring

The drift monitor compares training-reference feature distributions with a selected synthetic validation or test partition. It reports numeric and categorical summaries, unseen categories, missingness, and documented thresholds. API calculation is read-only; `scripts/generate_drift_report.py` explicitly writes a versioned report. Drift is a descriptive statistical signal; it does not establish model degradation, causation, or changing real public WiFi demand.

## Reproducible command sequence

```powershell
python scripts/generate_synthetic_dataset.py
python scripts/prepare_data.py
python scripts/train_model.py
python scripts/evaluate_model.py
python scripts/generate_drift_report.py --evaluation-split validation
pytest -q
```

A result is traceable when source revision, dataset bytes/fingerprint, configuration, random seed, dependency versions, model artifact, and evaluation interval are available. A report alone cannot guarantee exact replay if code or dependency state differs.

## References

See [methodology](methodology.md), [data dictionary](data_dictionary.md), [temporal evaluation](temporal-evaluation.md), [drift monitoring](synthetic-drift-monitoring.md), [experiment orchestration](experiment-orchestration.md), [model artifact inventory](model-artifact-inventory.md), [comparison](experiment-comparison.md), [policy/gates](evaluation-policy-registry.md), [limitations](limitations.md), and [API routes](api.md).
