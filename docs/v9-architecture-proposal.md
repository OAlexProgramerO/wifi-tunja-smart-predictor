# V9.0 architecture proposal

## Goal

Unify navigation and result traceability at the application layer while keeping domain services, storage, and data boundaries intact. The release adds a single operational overview that directs users to existing scenario, experiment, drift, and evidence workflows; it does not create a second orchestration engine.

## Existing strengths and limits

The project already has reusable scenario, experiment orchestration, comparison, policy, drift, audit, and official-connectivity services. FastAPI routes and Streamlit pages expose these capabilities, with SQLite-backed histories and versioned provenance. The main gap is that the dashboard presents these workflows as separate destinations and users must infer which evidence supports each result. Avoid duplicating calculations or implying that local digests prove authenticity.

## Proposed integration

1. Add an Overview workflow map with direct navigation to scenario analysis, model evaluation, synthetic experiment history, drift reports, and audit evidence.
2. State data source and scope at each handoff: ML experiments and predictions use synthetic data; MinTIC is a separate municipal descriptive source.
3. Reuse the current API and service contracts. Keep API payloads backward-compatible and add no persistence.
4. Improve report provenance by linking users to existing report views and guides rather than recalculating results in the overview.

```mermaid
flowchart LR
  User --> Overview[Unified dashboard overview]
  Overview --> Scenario[Scenario service]
  Overview --> Experiments[Experiment and evaluation services]
  Overview --> Drift[Synthetic drift reports]
  Overview --> Evidence[Local audit evidence tools]
  Experiments --> Synthetic[(Synthetic ML data)]
  Drift --> Synthetic
  Scenario --> Synthetic
  Overview --> MinTIC[Separate descriptive connectivity page]
  MinTIC --> Official[(Municipal MinTIC snapshots)]
```

## V9.0 implementation increment

V9.0 begins with the navigation and scope integration in Overview and architecture documentation. Existing workflows remain available; no API contract, model behavior, storage schema, or MinTIC data flow changes are required for this increment.

## Validation and limitations

Test the new overview workflow links and preserve existing API/dashboard tests. Run the full pytest, Ruff, and Black checks. This proposal does not claim real-world forecast validity, production readiness, or tamper-proof evidence.
