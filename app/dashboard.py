"""Streamlit analytics dashboard for the synthetic WiFi demand prototype."""

from __future__ import annotations

import json
import logging
import re
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from uuid import uuid4

import pandas as pd
import plotly.express as px
import streamlit as st

from wifi_tunja_smart_predictor.analytics.geospatial import analyze_geospatial_demand
from wifi_tunja_smart_predictor.api_client import (
    ApiClientError,
    assistant_api_request,
    main_api_download,
    main_api_request,
    main_api_text_request,
)
from wifi_tunja_smart_predictor.assistant.schemas import AssistantContext, ChatRequest
from wifi_tunja_smart_predictor.config import (
    CATEGORICAL_ALLOWED_VALUES,
    MODEL_COMPARISON_PATH,
    MODEL_INPUT_COLUMNS,
    MODEL_METADATA_PATH,
    PROCESSED_DATASET_PATH,
    PROJECT_NAME,
    PROJECT_VERSION,
    RAW_DATASET_PATH,
    SELECTED_MODEL_METRICS_PATH,
    SYNTHETIC_DATA_DISCLAIMER,
    TARGET_COLUMN,
)
from wifi_tunja_smart_predictor.connectivity.analysis import (
    analyze_provider_concentration,
    available_tunja_periods,
    build_tunja_quality_report,
    compare_tunja_periods,
)
from wifi_tunja_smart_predictor.connectivity.exports import (
    build_connectivity_csv,
    build_connectivity_json,
    build_export_bundle,
)
from wifi_tunja_smart_predictor.connectivity.mintic import (
    get_refresh_history,
    latest_refresh_status,
    load_snapshot,
    refresh_official_data,
)
from wifi_tunja_smart_predictor.data.loader import load_raw_dataset
from wifi_tunja_smart_predictor.exceptions import DatasetNotFoundError, ModelNotFoundError
from wifi_tunja_smart_predictor.experiments.ml_policy_export_manifest import (
    create_policy_audit_manifest_from_bytes,
)
from wifi_tunja_smart_predictor.reporting.service import (
    build_experiment_comparison_report,
    render_experiment_comparison_markdown,
    serialize_experiment_json,
)
from wifi_tunja_smart_predictor.scenarios.builder import ScenarioRequest
from wifi_tunja_smart_predictor.scenarios.service import ScenarioPredictionService
from wifi_tunja_smart_predictor.simulation.metrics import METRIC_REGISTRY
from wifi_tunja_smart_predictor.visualization.plots import (
    plot_confusion_matrix_plotly,
    plot_demand_by_hour,
    plot_demand_by_weekday,
    plot_demand_by_zone,
    plot_demand_distribution,
    plot_demand_over_time,
    plot_network_metrics,
)

logger = logging.getLogger(__name__)
EXPERIMENT_COMPARISON_STATE_KEY = "experiment_history_comparison_report"
ML_EXPERIMENT_COMPARISON_STATE_KEY = "ml_experiment_comparison_report"
OFFICIAL_CONNECTIVITY_REFRESH_FUTURE_KEY = "official_connectivity_refresh_future"
OFFICIAL_CONNECTIVITY_REFRESH_RESULT_KEY = "official_connectivity_refresh_result"
DASHBOARD_PAGE_OBJECTS: dict[str, Any] = {}


@st.cache_resource(max_entries=1)
def _official_connectivity_refresh_executor() -> ThreadPoolExecutor:
    return ThreadPoolExecutor(max_workers=1, thread_name_prefix="official-connectivity-refresh")


def _refresh_official_connectivity_in_background() -> dict[str, str | bool]:
    try:
        snapshot = refresh_official_data()
        return {
            "status": "failed" if snapshot.get("refresh_error") else "success",
            "unchanged_source": bool(snapshot.get("unchanged_source")),
            "error_type": snapshot.get("refresh_error", ""),
        }
    except Exception as exc:
        logger.warning("Official connectivity refresh failed (%s)", type(exc).__name__)
        return {"status": "failed", "unchanged_source": False, "error_type": type(exc).__name__}


@st.fragment(run_every="1s")
def _render_official_connectivity_refresh_progress() -> None:
    future: Future | None = st.session_state.get(OFFICIAL_CONNECTIVITY_REFRESH_FUTURE_KEY)
    if future is None:
        return
    if not future.done():
        st.info(
            "Official data refresh is running in the background; the dashboard remains available."
        )
        return
    st.session_state[OFFICIAL_CONNECTIVITY_REFRESH_RESULT_KEY] = future.result()
    st.session_state[OFFICIAL_CONNECTIVITY_REFRESH_FUTURE_KEY] = None
    st.rerun()


def _render_official_refresh_history() -> None:
    """Show refresh attempts independently from cached snapshot freshness."""
    try:
        status = latest_refresh_status()
        offset = st.session_state.get("official_refresh_history_offset", 0)
        history = get_refresh_history(limit=10, offset=offset)
    except Exception as exc:
        st.error(f"Official refresh history is unavailable ({type(exc).__name__}).")
        return
    maximum_offset = max(0, ((history["total"] - 1) // 10) * 10)
    if offset > maximum_offset:
        offset = maximum_offset
        st.session_state["official_refresh_history_offset"] = offset
        history = get_refresh_history(limit=10, offset=offset)

    with st.expander("Official data refresh history"):
        snapshot = status["snapshot"]
        if snapshot["available"]:
            st.caption(
                f"Last available snapshot: {snapshot['retrieved_at_utc']} · "
                f"Reporting period: {snapshot['reporting_period'] or 'not recorded'} · "
                "Data are served from local cache, not a live connection."
            )
            if snapshot["stale"]:
                st.warning("The available local snapshot is stale; it is not live data.")
            else:
                st.info(
                    "A locally cached snapshot is available; source status changes only when refreshed."
                )
        else:
            st.info("No validated local MinTIC snapshot is currently available.")

        latest = status["latest_attempt"]
        if latest:
            st.markdown(f"**Latest refresh attempt: {latest['status'].title()}**")
            st.caption(
                f"Attempted: {latest['attempted_at_utc']} · Source: {latest['source_id']} · "
                f"Records retrieved: {latest['records_retrieved'] if latest['records_retrieved'] is not None else 'unknown'} · "
                f"Reporting period: {latest['reporting_period'] or 'unavailable'} · "
                f"Validation: {latest['validation_result']}"
            )
            if latest["status"] == "failure":
                st.error(
                    f"Latest refresh error: {latest['error_summary'] or 'details unavailable'}"
                )
        else:
            st.caption("No refresh attempts have been recorded yet.")

        if history["items"]:
            st.dataframe(
                pd.DataFrame(history["items"])[
                    [
                        "attempted_at_utc",
                        "source_id",
                        "status",
                        "records_retrieved",
                        "reporting_period",
                        "validation_result",
                        "error_summary",
                    ]
                ],
                hide_index=True,
                width="stretch",
                alt="Paginated history of official MinTIC refresh attempts, separate from the cached snapshot status.",
            )
            previous, page, next_page = st.columns([1, 2, 1])
            previous.button(
                "Previous",
                key="previous_official_refresh_history",
                disabled=offset == 0,
                on_click=lambda: st.session_state.update(
                    official_refresh_history_offset=max(
                        0, st.session_state.get("official_refresh_history_offset", 0) - 10
                    )
                ),
            )
            page.caption(
                f"Showing {offset + 1}–{offset + len(history['items'])} of {history['total']}"
            )
            next_page.button(
                "Next",
                key="next_official_refresh_history",
                disabled=offset + 10 >= history["total"],
                on_click=lambda: st.session_state.update(
                    official_refresh_history_offset=st.session_state.get(
                        "official_refresh_history_offset", 0
                    )
                    + 10
                ),
            )


def _render_tunja_period_comparison(records: list[dict[str, Any]]) -> None:
    """Render selected-period changes from complete, source-reported municipal rows."""
    periods = available_tunja_periods(records)
    with st.expander("Compare official reporting periods"):
        st.caption(
            "Official MinTIC fixed-access aggregates only. Changes in subscriptions do not measure "
            "WiFi traffic, congestion, or saturation; synthetic predictions remain separate."
        )
        if len(periods) < 2:
            st.info("At least two complete official reporting periods are required for comparison.")
            return
        baseline_column, comparison_column = st.columns(2)
        baseline_period = baseline_column.selectbox(
            "Baseline period",
            options=periods,
            index=len(periods) - 2,
            key="connectivity_comparison_baseline",
        )
        comparison_period = comparison_column.selectbox(
            "Comparison period",
            options=periods,
            index=len(periods) - 1,
            key="connectivity_comparison_period",
        )
        result = compare_tunja_periods(records, baseline_period, comparison_period)
        if result["status"] != "available":
            st.info(result["message"])
            return

        total = result["indicators"]["reported_accesses_total"]
        delta = f"{total['absolute_difference']:+,}"
        if total["percentage_difference"] is None:
            delta += " · percentage unavailable (zero baseline)"
        else:
            delta += f" · {total['percentage_difference']:+.1f}%"
        st.metric(
            "Reported fixed-access total · comparison period",
            f"{total['comparison_value']:,}",
            delta=f"vs baseline: {delta}",
        )
        trend = pd.DataFrame(
            [
                {"reporting_period": baseline_period, "reported_accesses": total["baseline_value"]},
                {
                    "reporting_period": comparison_period,
                    "reported_accesses": total["comparison_value"],
                },
            ]
        )
        st.plotly_chart(
            px.bar(
                trend,
                x="reporting_period",
                y="reported_accesses",
                title="Reported accesses in selected periods",
            ),
            width="stretch",
            alt="Comparison of MinTIC reported fixed-access totals for the two selected municipal quarters.",
        )

        indicator_labels = {
            "provider_reported_accesses": "Provider",
            "technology_reported_accesses": "Technology",
            "downstream_band_reported_accesses": "Downstream band (Mbps)",
            "upstream_band_reported_accesses": "Upstream band (Mbps)",
        }
        changes = []
        for indicator, label in indicator_labels.items():
            for item in result["indicators"][indicator]:
                changes.append(
                    {
                        "Indicator": label,
                        "Category": str(item["category"]),
                        "Baseline": item["baseline_value"],
                        "Comparison": item["comparison_value"],
                        "Absolute difference": item["absolute_difference"],
                        "Percentage difference": item["percentage_difference"],
                        "Status": item["status"],
                    }
                )
        if changes:
            st.dataframe(
                pd.DataFrame(changes),
                hide_index=True,
                width="stretch",
                alt="Provider, technology, and reported bandwidth category changes; absent categories are marked unavailable, not zero-filled.",
            )
        st.caption(
            "Percentage change is undefined when the baseline is zero. A category absent from either "
            "period is marked missing; its value is not inferred. No period is interpolated."
        )


def _render_official_data_quality(snapshot: dict[str, Any]) -> None:
    """Show source completeness and period coverage without imputing unavailable values."""
    batch = snapshot.get("batch") or {}
    try:
        rejection_reasons = json.loads(batch.get("error_summary") or "{}")
    except (TypeError, ValueError):
        rejection_reasons = {}
    provenance = {
        "accepted_count": batch.get("accepted_count", len(snapshot.get("records") or [])),
        "rejected_count": batch.get("rejected_count", 0),
        "rejection_reasons": rejection_reasons,
        "validation_status": batch.get("validation_status", "unknown"),
    }
    report = build_tunja_quality_report(
        snapshot.get("records") or [], snapshot.get("raw_records"), provenance
    )
    with st.expander("Official data quality and coverage"):
        cache_label = "stale cached snapshot" if snapshot.get("stale") else "local snapshot"
        st.caption(
            f"{cache_label} · validation: {report['validation_status']} · "
            f"quality: {report['quality_status']}. This describes official municipal records; "
            "synthetic ML data and predictions are separate."
        )
        count_columns = st.columns(4)
        count_columns[0].metric("Source records", f"{report['source_record_count']:,}")
        count_columns[1].metric("Accepted records", f"{report['accepted_record_count']:,}")
        count_columns[2].metric("Duplicate records", f"{report['duplicate_record_count']:,}")
        count_columns[3].metric("Incomplete periods", len(report["incomplete_periods"]))

        missing = [
            {"Source field": field, "Records missing": count}
            for field, count in report["missing_fields"].items()
            if count
        ]
        if missing:
            st.dataframe(
                pd.DataFrame(missing),
                hide_index=True,
                width="stretch",
                alt="Counts of source records missing each official MinTIC field.",
            )
        elif report["source_record_count"]:
            st.caption("No missing required source fields were found in retrieved rows.")
        else:
            st.info("No source records are available to assess; unavailable fields are not zeros.")

        periods = report["periods"]
        if periods:
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Reporting period": item["period"],
                            "Source records": item["record_count"],
                            "Status": "incomplete" if item["incomplete"] else "complete",
                            "Missing fields": ", ".join(sorted(item["missing_fields"])) or "None",
                            "Unavailable indicators": ", ".join(item["unavailable_indicators"])
                            or "None",
                        }
                        for item in periods
                    ]
                ),
                hide_index=True,
                width="stretch",
                alt="Observed reporting periods with completeness and indicator availability.",
            )
        else:
            st.caption(
                "No reporting periods could be identified from source year and quarter fields."
            )
        if report["unassigned_period_record_count"]:
            st.caption(
                f"{report['unassigned_period_record_count']:,} source rows could not be assigned "
                "to a reporting period because a valid year/quarter was unavailable."
            )

        if report["rejected_record_count"]:
            st.caption(
                f"Rejected records: {report['rejected_record_count']:,}. "
                f"Validation reasons: {rejection_reasons or 'not supplied'}."
            )
        st.caption(
            "Missing values remain unavailable and are never treated as numeric zero. "
            "No source records are changed or completed."
        )


def _render_provider_concentration(snapshot: dict[str, Any]) -> None:
    """Present provider shares and HHI for a selected official reporting period."""
    periods = available_tunja_periods(snapshot.get("records") or [])
    with st.expander("Provider concentration · fixed-internet subscriptions"):
        st.caption(
            "Descriptive municipal subscription statistics only. This indicator does not measure "
            "WiFi traffic, congestion, coverage, service quality, or saturation."
        )
        if not periods:
            st.info("No complete official reporting periods are available for this calculation.")
            return
        reporting_period = st.selectbox(
            "Reporting period",
            options=periods,
            index=len(periods) - 1,
            key="connectivity_provider_concentration_period",
        )
        result = analyze_provider_concentration(snapshot.get("raw_records") or [], reporting_period)
        if result["status"] != "available":
            st.info(result["message"])
            return
        st.caption(f"Period: {result['reporting_period']} · municipal granularity")
        columns = st.columns(3)
        columns[0].metric("Leading provider", result["leading_provider"])
        columns[1].metric(
            "Leading provider share", f"{result['leading_provider_share_percent']:.2f}%"
        )
        columns[2].metric("Providers included", result["provider_count"])
        st.metric("Herfindahl-Hirschman Index (HHI)", f"{result['hhi']:.2f} / 10,000")
        st.caption(
            "HHI is the sum of squared provider percentage shares (0–10,000). Higher values mean "
            "reported subscriptions are more concentrated among fewer providers; lower values mean "
            "they are more distributed. It is not a WiFi network-performance measure."
        )
        st.dataframe(
            pd.DataFrame(result["providers"]),
            hide_index=True,
            width="stretch",
            alt="Official fixed-internet reported subscription counts and percentage shares by provider.",
        )
        st.caption(result["message"])


def _clear_experiment_history_filters() -> None:
    st.session_state["experiment_history_search"] = ""
    st.session_state["experiment_history_zone"] = ""
    st.session_state["experiment_history_dates"] = ()
    st.session_state["experiment_history_page"] = 1


def _reset_experiment_history_page() -> None:
    st.session_state["experiment_history_page"] = 1


@st.cache_data(show_spinner=False, ttl="15m", max_entries=2)
def _load_frame() -> pd.DataFrame:
    path = PROCESSED_DATASET_PATH if PROCESSED_DATASET_PATH.is_file() else RAW_DATASET_PATH
    return load_raw_dataset(path)


@st.cache_resource(max_entries=1)
def _prediction_service() -> ScenarioPredictionService:
    return ScenarioPredictionService(_load_frame())


@st.cache_data(show_spinner=False, ttl="5m", max_entries=1)
def _load_location_catalog() -> pd.DataFrame:
    return pd.DataFrame(main_api_request("/locations")["locations"])


def _geospatial_zone_summary(frame: pd.DataFrame, start_date=None, end_date=None) -> pd.DataFrame:
    """Compatibility adapter over reusable historical synthetic analytics."""
    result = analyze_geospatial_demand(frame, start_date=start_date, end_date=end_date)
    return result.by_zone.rename(
        columns={
            "mean_observed_next_hour_connections": "mean_next_hour_connections",
            "high_demand_rate": "high_demand_share",
        }
    ).sort_values("mean_next_hour_connections", ascending=False)


def _json_file(path: Path) -> dict:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _section_header(title: str, subtitle: str | None = None) -> None:
    st.markdown(f"## {title}")
    if subtitle:
        st.caption(subtitle)


def _render_prediction_traceability(traceability: dict | None) -> None:
    if not traceability:
        return
    with st.expander("Prediction provenance"):
        st.caption(
            f"Prediction ID: {traceability.get('prediction_id', 'unavailable')} · "
            f"Generated: {traceability.get('predicted_at_utc', 'unavailable')}"
        )
        st.caption(
            f"Application version: {traceability.get('application_version', 'unavailable')} · "
            f"Request ID: {traceability.get('request_id') or 'local prediction'}"
        )
        for label, reference in (
            ("Classifier", traceability.get("classifier")),
            ("Regressor", traceability.get("regressor")),
        ):
            if not reference:
                continue
            st.markdown(
                f"**{label}:** {reference.get('selected_model') or 'model unavailable'} "
                f"(artifact model version {reference.get('model_version') or 'unknown'})"
            )
            digest = reference.get("artifact_sha256")
            if digest:
                st.code(f"SHA-256: {digest}", language=None)


def _render_scenario_result(result: dict) -> None:
    """Present class and numeric estimate as separate model outputs."""
    scenario = result["scenario"]
    location = scenario["location"]
    classification = result["classification"]
    regression = result["regression"]
    with st.container(border=True):
        st.subheader("Demand category · classification")
        st.success(
            f"{classification['predicted_demand_level']} demand · "
            f"{scenario['scenario_mode'].replace('_', ' ').title()}"
        )
        st.caption(
            f"{location['zone_name']} · {location['access_point_id']} · "
            f"{scenario['scenario_time']}"
        )
        st.metric("Probability of HIGH demand", f"{classification['probability_high']:.1%}")
        st.caption("LOW/HIGH is a category; it is not a connection count.")
    with st.container(border=True):
        st.subheader("Next-hour connection estimate · regression")
        c1, c2 = st.columns(2)
        c1.metric("Estimated connections", f"{regression['predicted_connections_next_hour']:.1f}")
        c2.metric(
            "Estimated capacity use",
            f"{result['capacity']['predicted_capacity_utilization_pct']:.1f}%",
        )
        st.caption(
            f"{regression['interval_confidence']:.0%} split-conformal interval: "
            f"{regression['prediction_interval_lower']:.1f}–"
            f"{regression['prediction_interval_upper']:.1f} connections. "
            "This synthetic estimate is not a guarantee; coverage can change under distribution shift."
        )
    st.markdown("**Factors associated with this output** · sensitivity proxy, not causal.")
    st.dataframe(pd.DataFrame(result["explanation"]["top_factors"]), hide_index=True)
    _render_prediction_traceability(result.get("traceability"))


def render_overview(frame: pd.DataFrame) -> None:
    _section_header("1. Dataset overview", SYNTHETIC_DATA_DISCLAIMER)
    low = (frame[TARGET_COLUMN] == "LOW").mean()
    high = (frame[TARGET_COLUMN] == "HIGH").mean()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Observations", f"{len(frame):,}")
    c2.metric("Synthetic access points", int(frame["wifi_id"].nunique()))
    c3.metric("Synthetic zones", int(frame["zone_id"].nunique()))
    c4.metric("Columns", frame.shape[1])
    c5, c6, c7 = st.columns(3)
    c5.metric("Date range start", str(pd.to_datetime(frame["timestamp"]).min().date()))
    c6.metric("Date range end", str(pd.to_datetime(frame["timestamp"]).max().date()))
    c7.metric("LOW / HIGH", f"{low:.1%} / {high:.1%}")


def render_demand(frame: pd.DataFrame) -> None:
    _section_header("2. Demand analysis", "Aggregated views of the synthetic demand_level target.")
    with st.expander("Filter observations", expanded=True):
        dates = pd.to_datetime(frame["timestamp"]).dt.date
        date_range = st.date_input(
            "Prediction date range",
            value=(dates.min(), dates.max()),
            min_value=dates.min(),
            max_value=dates.max(),
        )
        f1, f2, f3 = st.columns(3)
        zone_options = ["All"] + sorted(frame["zone_type"].dropna().unique().tolist())
        wifi_options = ["All"] + sorted(frame["wifi_id"].dropna().unique().tolist())
        weather_options = ["All"] + sorted(frame["weather_condition"].dropna().unique().tolist())
        zone_choice = f1.selectbox("Synthetic zone type", zone_options)
        wifi_choice = f2.selectbox("Synthetic access point", wifi_options)
        weather_choice = f3.selectbox("Simulated weather", weather_options)
        event_choice = st.selectbox("Simulated nearby event", ["All", "Event", "No event"])

    selected = frame.copy()
    if isinstance(date_range, tuple) and len(date_range) == 2:
        selected_dates = pd.to_datetime(selected["timestamp"]).dt.date
        selected = selected.loc[
            (selected_dates >= date_range[0]) & (selected_dates <= date_range[1])
        ]
    if zone_choice != "All":
        selected = selected.loc[selected["zone_type"] == zone_choice]
    if wifi_choice != "All":
        selected = selected.loc[selected["wifi_id"] == wifi_choice]
    if weather_choice != "All":
        selected = selected.loc[selected["weather_condition"] == weather_choice]
    if event_choice == "Event":
        selected = selected.loc[selected["event_nearby"] == 1]
    elif event_choice == "No event":
        selected = selected.loc[selected["event_nearby"] == 0]
    st.caption(f"Showing {len(selected):,} of {len(frame):,} historical synthetic observations.")
    if selected.empty:
        st.warning("No observations match these filters. Adjust the selections to continue.")
        return
    left, right = st.columns(2)
    with left:
        st.plotly_chart(plot_demand_distribution(selected), width="stretch")
        st.plotly_chart(plot_demand_by_weekday(selected), width="stretch")
    with right:
        st.plotly_chart(plot_demand_by_hour(selected), width="stretch")
        st.plotly_chart(plot_demand_by_zone(selected), width="stretch")
    st.plotly_chart(plot_demand_over_time(selected), width="stretch")
    daily = selected.assign(
        observation_date=pd.to_datetime(selected["timestamp"]).dt.date,
        is_high=selected[TARGET_COLUMN].eq("HIGH").astype(float),
    )
    daily_summary = daily.groupby("observation_date", as_index=False).agg(
        mean_connections=("connections_next_hour", "mean"), high_share=("is_high", "mean")
    )
    st.plotly_chart(
        px.line(
            daily_summary,
            x="observation_date",
            y="mean_connections",
            title="Daily mean next-hour connections (synthetic)",
        ),
        width="stretch",
    )
    period_summary = (
        selected.assign(
            month_start=pd.to_datetime(selected["timestamp"]).dt.to_period("M").dt.to_timestamp(),
            is_high=selected[TARGET_COLUMN].eq("HIGH").astype(float),
        )
        .groupby("month_start", as_index=False)
        .agg(mean_connections=("connections_next_hour", "mean"), high_share=("is_high", "mean"))
    )
    st.plotly_chart(
        px.line(
            period_summary,
            x="month_start",
            y="high_share",
            title="Monthly HIGH-demand share (synthetic)",
        ),
        width="stretch",
    )
    weekend_summary = selected.groupby("is_weekend", as_index=False).agg(
        mean_connections=("connections_next_hour", "mean"), rows=("timestamp", "size")
    )
    weekend_summary["period"] = weekend_summary["is_weekend"].map({0: "Weekday", 1: "Weekend"})
    st.plotly_chart(
        px.bar(
            weekend_summary,
            x="period",
            y="mean_connections",
            title="Weekday vs weekend mean connections",
        ),
        width="stretch",
    )


def render_map(frame: pd.DataFrame) -> None:
    _section_header(
        "3. Geographic view",
        "Synthetic coordinates only. These points do not represent real public WiFi infrastructure in Tunja.",
    )
    points = frame.groupby(["wifi_id", "zone_type", "latitude", "longitude"], as_index=False).agg(
        observations=("wifi_id", "size"),
        high_share=(TARGET_COLUMN, lambda s: (s == "HIGH").mean()),
    )
    fig = px.scatter_map(
        points,
        lat="latitude",
        lon="longitude",
        color="zone_type",
        size="observations",
        hover_name="wifi_id",
        hover_data={
            "high_share": ":.1%",
            "observations": True,
            "latitude": False,
            "longitude": False,
        },
        zoom=12,
        map_style="open-street-map",
        title="Synthetic WiFi access points (not real infrastructure)",
    )
    fig.update_layout(margin=dict(l=0, r=0, t=40, b=0), height=520)
    st.plotly_chart(fig, width="stretch")


def render_network(frame: pd.DataFrame) -> None:
    _section_header(
        "4. Network analysis",
        "Means by hour of day from the last completed hour (prediction-time network snapshot).",
    )
    st.plotly_chart(plot_network_metrics(frame), width="stretch")


MODEL_METRIC_HELP = {
    "accuracy": "Share of all predictions that are correct; higher is generally better.",
    "precision": "Share of HIGH predictions that are truly HIGH; higher means fewer false alarms.",
    "recall": "Share of true HIGH cases identified; higher means fewer missed cases.",
    "f1": "Balances HIGH precision and recall; higher is generally better.",
    "mae": "Average absolute prediction error in connections; lower is better.",
    "rmse": "Root mean squared prediction error in connections; lower is better and large errors count more.",
    "r2": "How much variation is explained; closer to 1 is generally better (negative values are possible).",
}


def render_performance() -> None:
    _section_header(
        "5. Model performance",
        "Metrics are computed on the synthetic temporal test holdout. They are not real-world accuracy.",
    )
    if MODEL_COMPARISON_PATH.is_file():
        comparison = pd.read_csv(MODEL_COMPARISON_PATH)
        st.dataframe(comparison, width="stretch")
        metric_cols = [
            c
            for c in ["accuracy", "precision", "recall", "f1", "roc_auc"]
            if c in comparison.columns
        ]
        if metric_cols:
            long = comparison.melt(
                id_vars=["model"], value_vars=metric_cols, var_name="metric", value_name="value"
            )
            fig = px.bar(
                long,
                x="model",
                y="value",
                color="metric",
                barmode="group",
                title="Test metrics by model",
            )
            fig.update_layout(template="plotly_white", yaxis_range=[0, 1])
            st.plotly_chart(fig, width="stretch")
    else:
        st.info("Train models first: python scripts/train_model.py")

    selected = _json_file(SELECTED_MODEL_METRICS_PATH) or _json_file(MODEL_METADATA_PATH)
    metadata = _json_file(MODEL_METADATA_PATH)
    if selected:
        st.markdown(f"**Selected model:** `{metadata.get('selected_model', 'Unavailable')}`")
        st.caption(
            "Selection uses validation F1 for HIGH. The cards below report the later synthetic test period."
        )
        metric_columns = st.columns(5)
        for column, key, label in zip(
            metric_columns,
            ("accuracy", "precision", "recall", "f1", "roc_auc"),
            ("Accuracy", "Precision · HIGH", "Recall · HIGH", "F1 · HIGH", "ROC-AUC"),
        ):
            value = selected.get(key)
            column.metric(
                label,
                f"{value:.3f}" if isinstance(value, (float, int)) else "N/A",
                help=MODEL_METRIC_HELP.get(key),
            )
        test_period = metadata.get("test_period", {})
        st.caption(
            f"Test period: {test_period.get('start', 'unknown')} to "
            f"{test_period.get('end', 'unknown')} · synthetic observations"
        )
    matrix = selected.get("confusion_matrix") or selected.get("test_metrics_selected_model")
    if isinstance(selected.get("confusion_matrix"), list):
        st.plotly_chart(
            plot_confusion_matrix_plotly(
                selected["confusion_matrix"],
                selected.get("confusion_matrix_labels") or selected.get("labels"),
            ),
            width="stretch",
            alt="Classification results for the selected model on held-out synthetic observations.",
        )
    elif matrix:
        st.write(selected.get("test_metrics_selected_model", selected))


def _default_row(frame: pd.DataFrame) -> pd.Series:
    numeric_medians = frame.select_dtypes(include="number").median(numeric_only=True)
    row = {
        col: numeric_medians.get(col, 0)
        for col in MODEL_INPUT_COLUMNS
        if col in numeric_medians.index
    }
    for col in MODEL_INPUT_COLUMNS:
        if col not in row:
            mode = frame[col].dropna().mode()
            row[col] = (
                mode.iloc[0]
                if len(mode)
                else sorted(CATEGORICAL_ALLOWED_VALUES.get(col, {"NONE"}))[0]
            )
    return pd.Series(row)


def render_prediction(frame: pd.DataFrame) -> None:
    _section_header(
        "6. Synthetic demand prediction",
        "Inputs are mapped to the same feature contract used at training time. This is not a causal explanation.",
    )
    defaults = _default_row(frame)
    with st.form("predict_form"):
        c1, c2, c3 = st.columns(3)
        zone_type = c1.selectbox(
            "Zone type", sorted(CATEGORICAL_ALLOWED_VALUES["zone_type"]), index=0
        )
        time_period = c2.selectbox("Time period", sorted(CATEGORICAL_ALLOWED_VALUES["time_period"]))
        weather_condition = c3.selectbox(
            "Weather", sorted(CATEGORICAL_ALLOWED_VALUES["weather_condition"])
        )
        c1, c2, c3, c4 = st.columns(4)
        hour = c1.slider("Hour", 0, 23, int(defaults.get("hour", 12)))
        day_of_week = c2.selectbox(
            "Day of week (Mon=0)",
            options=list(range(7)),
            format_func=lambda i: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][i],
            index=int(defaults.get("day_of_week", 2)),
        )
        month = c3.slider("Month", 1, 12, int(defaults.get("month", 6)))
        traffic_level = c4.selectbox(
            "Traffic level", sorted(CATEGORICAL_ALLOWED_VALUES["traffic_level"])
        )
        c1, c2, c3, c4 = st.columns(4)
        is_weekend = int(c1.checkbox("Weekend", value=bool(defaults.get("is_weekend", 0))))
        is_holiday = int(c2.checkbox("Holiday", value=bool(defaults.get("is_holiday", 0))))
        is_working_day = int(
            c3.checkbox("Working day", value=bool(defaults.get("is_working_day", 1)))
        )
        is_school_day = int(c4.checkbox("School day", value=bool(defaults.get("is_school_day", 1))))
        c1, c2, c3, c4 = st.columns(4)
        temperature_c = c1.number_input(
            "Temperature (°C)", value=float(defaults.get("temperature_c", 14.0))
        )
        humidity_percent = c2.slider(
            "Humidity %", 0.0, 100.0, float(defaults.get("humidity_percent", 70.0))
        )
        precipitation_mm = c3.number_input(
            "Precipitation mm", value=float(defaults.get("precipitation_mm", 0.0))
        )
        wind_speed_kmh = c4.number_input(
            "Wind km/h", value=float(defaults.get("wind_speed_kmh", 8.0))
        )
        c1, c2, c3 = st.columns(3)
        estimated_people_nearby = c1.number_input(
            "People nearby", value=float(defaults.get("estimated_people_nearby", 400))
        )
        public_transport_activity = c2.slider(
            "Public transport activity",
            0.0,
            100.0,
            float(defaults.get("public_transport_activity", 40.0)),
        )
        nearby_business_activity = c3.slider(
            "Business activity", 0.0, 100.0, float(defaults.get("nearby_business_activity", 40.0))
        )
        c1, c2 = st.columns(2)
        nearby_student_population = c1.number_input(
            "Nearby students", value=float(defaults.get("nearby_student_population", 200))
        )
        nearby_worker_population = c2.number_input(
            "Nearby workers", value=float(defaults.get("nearby_worker_population", 200))
        )
        c1, c2, c3 = st.columns(3)
        event_nearby = int(c1.checkbox("Event nearby", value=bool(defaults.get("event_nearby", 0))))
        event_type = c2.selectbox("Event type", sorted(CATEGORICAL_ALLOWED_VALUES["event_type"]))
        estimated_event_attendance = c3.number_input(
            "Event attendance", value=float(defaults.get("estimated_event_attendance", 0))
        )
        st.markdown("**Network snapshot (hour that just ended)**")
        n1, n2, n3, n4, n5 = st.columns(5)
        access_point_capacity = n1.number_input(
            "AP capacity", value=float(defaults.get("access_point_capacity", 100)), min_value=1.0
        )
        connected_devices = n2.number_input(
            "Connected devices", value=float(defaults.get("connected_devices", 40))
        )
        active_sessions = n3.number_input(
            "Active sessions", value=float(defaults.get("active_sessions", 30))
        )
        average_session_duration_min = n4.number_input(
            "Avg session min", value=float(defaults.get("average_session_duration_min", 20))
        )
        bandwidth_usage_mbps = n5.number_input(
            "Bandwidth Mbps", value=float(defaults.get("bandwidth_usage_mbps", 80))
        )
        n1, n2, n3, n4, n5 = st.columns(5)
        packet_loss_percent = n1.slider(
            "Packet loss %", 0.0, 100.0, float(defaults.get("packet_loss_percent", 1.0))
        )
        latency_ms = n2.number_input("Latency ms", value=float(defaults.get("latency_ms", 25)))
        signal_strength_dbm = n3.number_input(
            "Signal dBm", value=float(defaults.get("signal_strength_dbm", -60))
        )
        channel_utilization_percent = n4.slider(
            "Channel util %", 0.0, 100.0, float(defaults.get("channel_utilization_percent", 40.0))
        )
        network_uptime_percent = n5.slider(
            "Uptime %", 0.0, 100.0, float(defaults.get("network_uptime_percent", 99.0))
        )
        st.markdown("**Historical connections (strictly before prediction time)**")
        h1, h2, h3, h4 = st.columns(4)
        connections_previous_hour = h1.number_input(
            "Prev hour", value=float(defaults.get("connections_previous_hour", 50))
        )
        connections_previous_day = h2.number_input(
            "Prev day mean", value=float(defaults.get("connections_previous_day", 50))
        )
        connections_same_hour_previous_day = h3.number_input(
            "Same hour yesterday",
            value=float(defaults.get("connections_same_hour_previous_day", 50)),
        )
        connections_same_hour_previous_week = h4.number_input(
            "Same hour last week",
            value=float(defaults.get("connections_same_hour_previous_week", 50)),
        )
        h1, h2, h3 = st.columns(3)
        average_connections_last_3_hours = h1.number_input(
            "Avg last 3h", value=float(defaults.get("average_connections_last_3_hours", 50))
        )
        average_connections_last_24_hours = h2.number_input(
            "Avg last 24h", value=float(defaults.get("average_connections_last_24_hours", 50))
        )
        average_connections_last_7_days = h3.number_input(
            "Avg last 7d", value=float(defaults.get("average_connections_last_7_days", 50))
        )
        submitted = st.form_submit_button("Predict Demand")

    payload = {
        "zone_type": zone_type,
        "month": month,
        "day_of_week": day_of_week,
        "hour": hour,
        "is_weekend": is_weekend,
        "is_holiday": is_holiday,
        "is_working_day": is_working_day,
        "is_school_day": is_school_day,
        "time_period": time_period,
        "temperature_c": temperature_c,
        "humidity_percent": humidity_percent,
        "precipitation_mm": precipitation_mm,
        "wind_speed_kmh": wind_speed_kmh,
        "weather_condition": weather_condition,
        "estimated_people_nearby": estimated_people_nearby,
        "traffic_level": traffic_level,
        "public_transport_activity": public_transport_activity,
        "nearby_business_activity": nearby_business_activity,
        "nearby_student_population": nearby_student_population,
        "nearby_worker_population": nearby_worker_population,
        "event_nearby": event_nearby,
        "event_type": event_type,
        "estimated_event_attendance": estimated_event_attendance,
        "access_point_capacity": access_point_capacity,
        "connected_devices": connected_devices,
        "active_sessions": active_sessions,
        "average_session_duration_min": average_session_duration_min,
        "bandwidth_usage_mbps": bandwidth_usage_mbps,
        "packet_loss_percent": packet_loss_percent,
        "latency_ms": latency_ms,
        "signal_strength_dbm": signal_strength_dbm,
        "channel_utilization_percent": channel_utilization_percent,
        "network_uptime_percent": network_uptime_percent,
        "connections_previous_hour": connections_previous_hour,
        "connections_previous_day": connections_previous_day,
        "connections_same_hour_previous_day": connections_same_hour_previous_day,
        "connections_same_hour_previous_week": connections_same_hour_previous_week,
        "average_connections_last_3_hours": average_connections_last_3_hours,
        "average_connections_last_24_hours": average_connections_last_24_hours,
        "average_connections_last_7_days": average_connections_last_7_days,
    }

    if submitted:
        try:
            advanced_time = pd.Timestamp(year=2025, month=month, day=1, hour=hour).to_pydatetime()
            result = (
                _prediction_service()
                .predict(
                    ScenarioRequest(
                        datetime=advanced_time, zone=zone_type, context_overrides=payload
                    )
                )
                .to_dict()
            )
            st.session_state["last_scenario_result"] = result
            _render_scenario_result(result)
        except ModelNotFoundError:
            st.error("Model artifacts are unavailable. Initialize the runtime or train the models.")
        except Exception:
            logger.exception("Advanced prediction failed")
            st.error("Prediction could not be completed. Verify model readiness and try again.")

    with st.expander("Input variables used"):
        st.json(payload)
        st.caption(
            "These values use the same feature contract as training. Explanations are local sensitivity proxies, not causal effects."
        )


def render_scenario(frame: pd.DataFrame) -> None:
    _section_header(
        "Scenario prediction",
        "Choose where and when; context comes from deterministic synthetic historical analogs.",
    )
    try:
        catalog = _load_location_catalog()
    except ApiClientError as exc:
        st.error(str(exc))
        return
    zones = catalog[["zone_id", "zone_name"]].drop_duplicates().sort_values("zone_name")
    dates = pd.to_datetime(frame["timestamp"]).dt.date
    today = pd.Timestamp.now(tz="America/Bogota").date()
    selected_date = today if today > dates.max() else max(dates.min(), today)
    with st.form("scenario_form"):
        a, b, c = st.columns(3)
        zone_id = a.selectbox(
            "Synthetic location",
            zones["zone_id"],
            format_func=lambda z: zones.set_index("zone_id").loc[z, "zone_name"],
        )
        date_value = b.date_input("Date", value=selected_date)
        time_value = c.time_input(
            "Time",
            value=pd.Timestamp.now(tz="America/Bogota")
            .replace(minute=0, second=0, microsecond=0)
            .time(),
        )
        with st.expander("Optional context overrides"):
            use_context = st.checkbox("Override simulated traffic and weather")
            traffic = st.selectbox("Traffic", sorted(CATEGORICAL_ALLOWED_VALUES["traffic_level"]))
            weather = st.selectbox(
                "Weather", sorted(CATEGORICAL_ALLOWED_VALUES["weather_condition"])
            )
        submitted = st.form_submit_button("Estimate WiFi demand", type="primary")
    if submitted:
        overrides = {"traffic_level": traffic, "weather_condition": weather} if use_context else {}
        candidate_ap = st.session_state.get("scenario_selected_ap_id")
        if (
            candidate_ap
            and not (catalog["wifi_id"].eq(candidate_ap) & catalog["zone_id"].eq(zone_id)).any()
        ):
            candidate_ap = None
        request = ScenarioRequest(
            datetime=pd.Timestamp.combine(date_value, time_value).to_pydatetime(),
            zone_id=zone_id,
            access_point_id=candidate_ap,
            context_overrides=overrides,
        )
        try:
            st.session_state["last_scenario_result"] = main_api_request(
                "/scenario/predict",
                {
                    "datetime": request.datetime.isoformat(),
                    "location": (
                        {"access_point_id": request.access_point_id}
                        if request.access_point_id
                        else {"zone_id": request.zone_id}
                    ),
                    "advanced_context": overrides,
                },
            )
        except (ApiClientError, ModelNotFoundError, ValueError) as exc:
            st.error(str(exc))
    result = st.session_state.get("last_scenario_result")
    if result:
        _render_scenario_result(result)
        st.markdown("#### Save a reproducible capacity experiment")
        with st.form("save_capacity_experiment"):
            experiment_name = st.text_input("Experiment name", max_chars=120)
            capacity = st.number_input(
                "Simulated capacity (connections)", min_value=0.0, value=100.0
            )
            budget = st.number_input(
                "Additional allocation budget (connections)", min_value=0.0, value=0.0
            )
            save_experiment = st.form_submit_button("Run and save experiment")
        if save_experiment:
            scenario = result["scenario"]
            try:
                saved = main_api_request(
                    "/experiments/scenarios",
                    {
                        "name": experiment_name or "Scenario experiment",
                        "description": "Created from the dashboard scenario workflow.",
                        "datetime": scenario["scenario_time"],
                        "zones": [
                            {
                                "zone_id": scenario["location"]["zone_id"],
                                "capacity_connections": capacity,
                            }
                        ],
                        "resource_budget_connections": budget,
                    },
                )
                st.success(f"Experiment saved: {saved['id']}")
                st.session_state["last_experiment_id"] = saved["id"]
            except (ApiClientError, ValueError) as exc:
                st.error(str(exc))
    st.caption(SYNTHETIC_DATA_DISCLAIMER)


def _render_what_if_record(record: dict, *, spanish: bool = False) -> None:
    """Render persisted what-if outputs using the shared metric definitions."""
    result = record.get("result", {})
    what_if = result.get("what_if", {}) if isinstance(result, dict) else {}
    if not isinstance(what_if, dict):
        st.warning(
            "El registro no contiene una comparación V6."
            if spanish
            else "Saved record does not contain a V6 what-if comparison."
        )
        return
    if what_if.get("assessment_status") != "assessable":
        st.warning(
            ("La comparación no es evaluable: " if spanish else "Comparison is not assessable: ")
            + ", ".join(what_if.get("reason_codes", []))
        )
    baseline = what_if.get("baseline", {})
    baseline_aggregate = baseline.get("aggregate", {})
    language_key = "label_es" if spanish else "label_en"
    metric_label = METRIC_REGISTRY["predicted_demand_connections"][language_key]
    st.subheader(
        f"Referencia · {baseline.get('name', 'No registrado')}"
        if spanish
        else f"Baseline · {baseline.get('name', 'Not recorded')}"
    )
    first, second, third = st.columns(3)
    first.metric(metric_label, f"{baseline_aggregate.get('predicted_demand_connections', 0):.1f}")
    second.metric(
        METRIC_REGISTRY["effective_capacity_connections"][language_key],
        f"{baseline_aggregate.get('effective_capacity_connections', 0):.1f}",
    )
    third.metric(
        METRIC_REGISTRY["unallocated_budget_connections"][language_key],
        f"{baseline_aggregate.get('unallocated_budget_connections', 0):.1f}",
    )
    comparisons = what_if.get("comparisons", [])
    rows = []
    for comparison in comparisons:
        aggregate = comparison.get("aggregate_differences", {})
        rows.append(
            {
                ("Alternativa" if spanish else "Alternative"): comparison.get("alternative_name"),
                ("Evaluación" if spanish else "Assessment"): comparison.get("assessment_status"),
                ("Zonas afectadas" if spanish else "Affected zones"): comparison.get(
                    "affected_zone_count"
                ),
                (
                    "Cambio demanda (conexiones)" if spanish else "Demand Δ (connections)"
                ): aggregate.get("predicted_demand_difference_connections"),
                (
                    "Cambio capacidad (conexiones)" if spanish else "Capacity Δ (connections)"
                ): aggregate.get("effective_capacity_difference_connections"),
                (
                    "Cambio déficit (conexiones)" if spanish else "Deficit Δ (connections)"
                ): aggregate.get("overload_difference_connections"),
                (
                    "Cambio utilización (puntos porcentuales)"
                    if spanish
                    else "Utilization Δ (percentage points)"
                ): aggregate.get("utilization_proxy_difference_pct_points"),
            }
        )
    st.subheader("Escenarios alternativos" if spanish else "Alternative scenarios")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption(
        (
            "La demanda predicha permanece fija; solo cambian los supuestos de capacidad y presupuesto. "
            "La utilización es conexiones predichas sobre capacidad simulada efectiva, no una medición de red."
            if spanish
            else "Predicted demand is held constant across alternatives; only capacity and budget assumptions vary. "
            "Utilization is predicted connections divided by effective simulated capacity, not measured network use."
        )
    )
    for comparison in comparisons:
        with st.expander(
            f"{comparison.get('alternative_name')} · detalle por zona"
            if spanish
            else f"{comparison.get('alternative_name')} · zone details"
        ):
            st.dataframe(
                pd.DataFrame(comparison.get("zones", [])), hide_index=True, width="stretch"
            )
            st.json(comparison.get("alternative", {}).get("aggregate", {}))
    if record.get("id"):
        experiment_id = record["id"]
        try:
            json_report = main_api_request(f"/experiments/{experiment_id}/report?format=json")
            markdown_report = main_api_text_request(
                f"/experiments/{experiment_id}/report?format=markdown"
            )
        except ApiClientError as exc:
            st.error(str(exc))
        else:
            st.download_button(
                "Descargar informe JSON" if spanish else "Download JSON report",
                json.dumps(json_report, indent=2, ensure_ascii=False),
                file_name=f"what-if-{experiment_id}.json",
                mime="application/json",
                key="what_if_json_download",
            )
            st.download_button(
                "Descargar informe Markdown" if spanish else "Download Markdown report",
                markdown_report,
                file_name=f"what-if-{experiment_id}.md",
                mime="text/markdown",
                key="what_if_markdown_download",
            )


def _render_optimization_record(record: dict, *, spanish: bool = False) -> None:
    result = record.get("result", {})
    optimization = result.get("optimization", {}) if isinstance(result, dict) else {}
    if not isinstance(optimization, dict):
        st.warning(
            "No hay resultado de optimización."
            if spanish
            else "No optimization result is available."
        )
        return
    st.subheader("Asignación seleccionada" if spanish else "Selected allocation")
    objective_definition = optimization.get("objective_definition", {})
    objective_label = objective_definition.get("label_es" if spanish else "label_en")
    if objective_label:
        st.markdown(f"**{('Objetivo' if spanish else 'Objective')}:** {objective_label}")
    st.caption(
        optimization.get("selection_explanation_es" if spanish else "selection_explanation", "")
    )
    st.caption(
        (
            f"Estados evaluados: {optimization.get('candidates_evaluated', 0)} · "
            f"factibles/no factibles: {optimization.get('feasible_candidates', 0)}/"
            f"{optimization.get('infeasible_candidates', 0)} · "
            f"pasos: {optimization.get('allocation_steps_evaluated', 0)}/"
            f"{optimization.get('max_allocation_steps', 0)}"
            if spanish
            else f"States evaluated: {optimization.get('candidates_evaluated', 0)} · "
            f"feasible/infeasible: {optimization.get('feasible_candidates', 0)}/"
            f"{optimization.get('infeasible_candidates', 0)} · "
            f"steps: {optimization.get('allocation_steps_evaluated', 0)}/"
            f"{optimization.get('max_allocation_steps', 0)}"
        )
    )
    configuration = record.get("configuration", {})
    optimization_input = (
        configuration.get("optimization", {}) if isinstance(configuration, dict) else {}
    )
    if isinstance(optimization_input, dict):
        budget = optimization_input.get("total_budget_connections", "?")
        limits = "; ".join(
            f"{zone.get('zone_id')}: {zone.get('minimum_allocation_connections', 0)}–"
            f"{zone.get('maximum_allocation_connections', '?')}"
            for zone in optimization_input.get("zones", [])
            if isinstance(zone, dict)
        )
        st.caption(
            (
                f"Presupuesto: {budget} · límites mín–máx: {limits}"
                if spanish
                else f"Budget: {budget} · min–max bounds: {limits}"
            )
        )
    reason_codes = optimization.get("reason_codes", [])
    if reason_codes:
        st.caption(
            ("Códigos de estado: " if spanish else "Status codes: ") + ", ".join(reason_codes)
        )
    missing_metrics = optimization.get("missing_metrics", [])
    if missing_metrics:
        st.caption(
            ("Métricas no evaluadas: " if spanish else "Metrics not assessed: ")
            + ", ".join(missing_metrics)
        )
    if not optimization.get("optimality_proven"):
        st.warning("La optimalidad no está demostrada." if spanish else "Optimality is not proven.")
    baseline = optimization.get("baseline", {})
    candidate = optimization.get("selected_candidate")
    if candidate:
        first, second, third = st.columns(3)
        first.metric(
            "Déficit referencia" if spanish else "Baseline deficit",
            f"{baseline.get('total_deficit_connections', 0):.1f}",
        )
        second.metric(
            "Déficit seleccionado" if spanish else "Selected deficit",
            f"{candidate.get('total_deficit_connections', 0):.1f}",
        )
        third.metric(
            "Mejora del objetivo" if spanish else "Objective improvement",
            f"{optimization.get('objective_improvement') or 0:.2f}",
        )
        baseline_allocations = {
            row.get("zone_id"): row.get("allocation_connections", 0)
            for row in baseline.get("zones", [])
        }
        candidate_rows = candidate.get("zones", [])
        chart_data = pd.DataFrame(
            [
                {
                    "Zone": row["zone_id"],
                    "Baseline allocation": baseline_allocations.get(row["zone_id"], 0),
                    "Selected allocation": row["allocation_connections"],
                }
                for row in candidate_rows
            ]
        ).set_index("Zone")
        st.bar_chart(
            chart_data,
            horizontal=True,
            x_label="Connections allocated" if not spanish else "Conexiones asignadas",
            y_label="Synthetic zone" if not spanish else "Zona sintética",
        )
        zone_frame = pd.DataFrame(candidate_rows).rename(
            columns=(
                {
                    "zone_id": "Zona sintética",
                    "predicted_demand_connections": "Demanda predicha (conexiones)",
                    "capacity_connections": "Capacidad base (conexiones)",
                    "allocation_connections": "Asignación (conexiones)",
                    "effective_capacity_connections": "Capacidad efectiva (conexiones)",
                    "deficit_connections": "Déficit (conexiones)",
                }
                if spanish
                else {
                    "zone_id": "Synthetic zone",
                    "predicted_demand_connections": "Predicted demand (connections)",
                    "capacity_connections": "Base capacity (connections)",
                    "allocation_connections": "Allocation (connections)",
                    "effective_capacity_connections": "Effective capacity (connections)",
                    "deficit_connections": "Deficit (connections)",
                }
            )
        )
        st.dataframe(zone_frame, hide_index=True, width="stretch")
    else:
        st.error(
            "Problema inviable; no se recomienda asignación."
            if spanish
            else "Infeasible problem; no allocation is recommended."
        )
    st.caption(
        "Los resultados son sintéticos e hipotéticos; no validan demanda WiFi real en Tunja."
        if spanish
        else "Results are synthetic and hypothetical; they do not validate real WiFi demand in Tunja."
    )
    experiment_id = record.get("id")
    if experiment_id:
        try:
            json_report = main_api_request(f"/experiments/{experiment_id}/report?format=json")
            markdown_report = main_api_text_request(
                f"/experiments/{experiment_id}/report?format=markdown"
            )
        except ApiClientError as exc:
            st.error(str(exc))
        else:
            st.download_button(
                "Descargar informe JSON" if spanish else "Download JSON report",
                json.dumps(json_report, indent=2, ensure_ascii=False),
                file_name=f"optimization-{experiment_id}.json",
                mime="application/json",
                key="optimization_json_download",
            )
            st.download_button(
                "Descargar informe Markdown" if spanish else "Download Markdown report",
                markdown_report,
                file_name=f"optimization-{experiment_id}.md",
                mime="text/markdown",
                key="optimization_markdown_download",
            )


def _render_optimization_workflow(
    selected_zones: list[str], zone_capacity: dict, end, start, *, spanish: bool
) -> None:
    with st.form("allocation_optimization_form"):
        name = st.text_input(
            "Nombre" if spanish else "Name",
            value="Optimización de capacidad" if spanish else "Capacity optimization",
            max_chars=120,
        )
        date_value = st.date_input(
            "Fecha" if spanish else "Date", value=end, min_value=start, max_value=end
        )
        hour_value = st.time_input(
            "Hora" if spanish else "Hour", value=pd.Timestamp("2025-01-01 12:00").time()
        )
        objective_label = st.selectbox(
            "Objetivo" if spanish else "Objective",
            [
                "Minimizar déficit total" if spanish else "Minimize total deficit",
                "Minimizar déficit ponderado" if spanish else "Minimize weighted deficit",
            ],
        )
        budget = st.number_input(
            "Presupuesto total (unidades enteras)" if spanish else "Total budget (integer units)",
            min_value=0,
            max_value=100_000,
            value=100,
            step=1,
        )
        max_steps = st.number_input(
            "Máximo de pasos de búsqueda" if spanish else "Maximum search steps",
            min_value=1,
            max_value=100_000,
            value=10_000,
            step=1,
        )
        zone_inputs = []
        columns = st.columns(2)
        for index, zone_id in enumerate(selected_zones):
            with columns[index % 2]:
                capacity = st.number_input(
                    f"Capacidad base · {zone_id}" if spanish else f"Base capacity · {zone_id}",
                    min_value=0.0,
                    max_value=100_000.0,
                    value=min(100_000.0, max(0.0, float(zone_capacity.get(zone_id, 100.0)))),
                    key=f"opt_capacity_{zone_id}",
                )
                baseline = st.number_input(
                    (
                        f"Asignación referencia · {zone_id}"
                        if spanish
                        else f"Baseline allocation · {zone_id}"
                    ),
                    min_value=0,
                    max_value=100_000,
                    value=0,
                    step=1,
                    key=f"opt_baseline_{zone_id}",
                )
                minimum = st.number_input(
                    f"Mínimo · {zone_id}" if spanish else f"Minimum · {zone_id}",
                    min_value=0,
                    max_value=100_000,
                    value=0,
                    step=1,
                    key=f"opt_min_{zone_id}",
                )
                maximum = st.number_input(
                    f"Máximo · {zone_id}" if spanish else f"Maximum · {zone_id}",
                    min_value=0,
                    max_value=100_000,
                    value=100_000,
                    step=1,
                    key=f"opt_max_{zone_id}",
                )
                weight = st.number_input(
                    (
                        f"Prioridad positiva · {zone_id}"
                        if spanish
                        else f"Positive priority · {zone_id}"
                    ),
                    min_value=0.01,
                    max_value=10_000.0,
                    value=1.0,
                    key=f"opt_weight_{zone_id}",
                )
                zone_inputs.append(
                    {
                        "zone_id": zone_id,
                        "capacity_connections": capacity,
                        "baseline_allocation_connections": baseline,
                        "minimum_allocation_connections": minimum,
                        "maximum_allocation_connections": maximum,
                        "priority_weight": weight,
                    }
                )
        submitted = st.form_submit_button(
            "Optimizar y guardar" if spanish else "Optimize and save",
            type="primary",
            disabled=not selected_zones,
        )
    if submitted:
        payload = {
            "name": name,
            "description": "Deterministic bounded integer allocation optimization",
            "datetime": pd.Timestamp.combine(date_value, hour_value).isoformat(),
            "objective": (
                "MINIMIZE_WEIGHTED_DEFICIT"
                if "weighted" in objective_label.lower() or "ponderado" in objective_label.lower()
                else "MINIMIZE_TOTAL_DEFICIT"
            ),
            "total_budget_connections": budget,
            "max_allocation_steps": max_steps,
            "zones": zone_inputs,
        }
        if payload["objective"] == "MINIMIZE_TOTAL_DEFICIT":
            for zone in payload["zones"]:
                zone.pop("priority_weight")
        try:
            saved = main_api_request("/experiments/optimize", payload)
            st.session_state["optimization_experiment_record"] = saved
            st.session_state["optimization_experiment_id"] = saved["id"]
        except ApiClientError as exc:
            st.error(str(exc))
    record = st.session_state.get("optimization_experiment_record")
    experiment_id = st.session_state.get("optimization_experiment_id")
    if experiment_id:
        try:
            record = main_api_request(f"/experiments/{experiment_id}")
            st.session_state["optimization_experiment_record"] = record
        except ApiClientError as exc:
            st.error(str(exc))
    if record:
        _render_optimization_record(record, spanish=spanish)


def _render_robustness_record(record: dict, *, spanish: bool) -> None:
    analysis = record.get("result", {}).get("robustness_analysis", {})
    if not analysis:
        st.info("No hay análisis guardado." if spanish else "No saved robustness analysis.")
        return
    status = analysis.get("analysis_status", "partial")
    st.subheader("Sensibilidad y robustez" if spanish else "Sensitivity and robustness")
    if status == "partial":
        st.warning(
            (
                "Análisis parcial: se alcanzó un límite de evaluación o de pasos del optimizador."
                if spanish
                else "Partial analysis: an evaluation or optimizer-step limit was reached."
            )
        )
    if analysis.get("assessment_status") != "assessable":
        st.warning(
            "La integridad/procedencia del experimento base no está verificada."
            if spanish
            else "The parent experiment integrity/provenance is not verified."
        )
    st.metric(
        "Casos factibles / evaluados" if spanish else "Feasible / evaluated cases",
        f"{analysis.get('feasible_scenario_count', 0)} / {analysis.get('feasibility_rate_denominator_count', 0)}",
    )
    st.caption(
        "Es una tasa descriptiva del conjunto de escenarios sintéticos seleccionados, no una probabilidad ni una medida de confiabilidad real."
        if spanish
        else "This is descriptive for the selected synthetic scenarios, not a probability or measure of real-world reliability."
    )
    scenarios = analysis.get("scenario_results", [])
    if scenarios:
        st.dataframe(
            [
                {
                    "Tipo" if spanish else "Type": row.get("scenario_type"),
                    "Parámetro" if spanish else "Parameter": row.get("varied_parameter"),
                    "Zona" if spanish else "Zone": row.get("varied_zone_id"),
                    "Demanda ×" if spanish else "Demand ×": row.get("demand_multiplier"),
                    "Presupuesto" if spanish else "Budget": row.get("budget_connections"),
                    "Factibilidad" if spanish else "Feasibility": row.get("feasibility_status"),
                    "Objetivo original" if spanish else "Original objective": row.get(
                        "original_allocation_objective_value"
                    ),
                    "Objetivo reoptimizado" if spanish else "Reoptimized objective": row.get(
                        "reoptimized_objective_value"
                    ),
                    (
                        "Presupuesto adicional mínimo" if spanish else "Minimum additional budget"
                    ): row.get("minimum_additional_budget_connections"),
                }
                for row in scenarios
            ],
            use_container_width=True,
            hide_index=True,
        )
    frontier = analysis.get("budget_frontier", [])
    plotted = [
        {
            "budget_connections": row["budget_connections"],
            "objective_value": row["objective_value"],
        }
        for row in frontier
        if row.get("objective_value") is not None
    ]
    if plotted:
        st.line_chart(plotted, x="budget_connections", y="objective_value")
    if analysis.get("zone_stability"):
        st.dataframe(analysis["zone_stability"], use_container_width=True, hide_index=True)
    st.caption(analysis.get("synthetic_data_disclaimer", SYNTHETIC_DATA_DISCLAIMER))
    experiment_id = record.get("id")
    if experiment_id:
        try:
            json_report = main_api_request(f"/experiments/{experiment_id}/report?format=json")
            markdown_report = main_api_text_request(
                f"/experiments/{experiment_id}/report?format=markdown"
            )
        except ApiClientError as exc:
            st.error(str(exc))
        else:
            st.download_button(
                "Descargar informe JSON" if spanish else "Download JSON report",
                json.dumps(json_report, indent=2, ensure_ascii=False),
                file_name=f"robustness-{experiment_id}.json",
                mime="application/json",
                key="robustness_json_download",
            )
            st.download_button(
                "Descargar informe Markdown" if spanish else "Download Markdown report",
                markdown_report,
                file_name=f"robustness-{experiment_id}.md",
                mime="text/markdown",
                key="robustness_markdown_download",
            )


def _render_robustness_workflow(*, spanish: bool) -> None:
    with st.form("robustness_analysis_form"):
        parent_id = st.text_input(
            "ID de optimización guardada" if spanish else "Saved optimization ID",
            value=st.session_state.get("optimization_experiment_id", ""),
        )
        name = st.text_input(
            "Nombre del análisis" if spanish else "Analysis name",
            value="Análisis de robustez" if spanish else "Robustness analysis",
        )
        columns = st.columns(3)
        low_demand = columns[0].number_input(
            "Multiplicador demanda mínimo" if spanish else "Minimum demand multiplier",
            min_value=0.25,
            max_value=2.0,
            value=0.8,
            step=0.05,
        )
        high_demand = columns[1].number_input(
            "Multiplicador demanda máximo" if spanish else "Maximum demand multiplier",
            min_value=0.25,
            max_value=2.0,
            value=1.2,
            step=0.05,
        )
        demand_step = columns[2].number_input(
            "Paso demanda" if spanish else "Demand step",
            min_value=0.01,
            max_value=1.0,
            value=0.2,
            step=0.05,
        )
        columns = st.columns(3)
        low_budget = columns[0].number_input(
            "Presupuesto mínimo" if spanish else "Minimum budget",
            min_value=0,
            max_value=100_000,
            value=0,
            step=50,
        )
        high_budget = columns[1].number_input(
            "Presupuesto máximo" if spanish else "Maximum budget",
            min_value=0,
            max_value=100_000,
            value=1_000,
            step=50,
        )
        budget_step = columns[2].number_input(
            "Paso de presupuesto" if spanish else "Budget step",
            min_value=1,
            max_value=100_000,
            value=100,
            step=50,
        )
        max_evaluations = st.number_input(
            "Máximo de escenarios evaluados" if spanish else "Maximum evaluated scenarios",
            min_value=1,
            max_value=100,
            value=100,
            step=1,
        )
        max_steps = st.number_input(
            (
                "Máximo de pasos del optimizador por escenario"
                if spanish
                else "Optimizer steps per scenario"
            ),
            min_value=1,
            max_value=10_000,
            value=10_000,
            step=100,
        )
        submitted = st.form_submit_button(
            "Ejecutar y guardar análisis" if spanish else "Run and save analysis",
            type="primary",
            disabled=not parent_id.strip(),
        )
    if submitted:
        payload = {
            "name": name,
            "parent_experiment_id": parent_id.strip(),
            "demand_multiplier_min": low_demand,
            "demand_multiplier_max": high_demand,
            "demand_multiplier_step": demand_step,
            "budget_min_connections": low_budget,
            "budget_max_connections": high_budget,
            "budget_step_connections": budget_step,
            "max_evaluations": max_evaluations,
            "max_allocation_steps_per_evaluation": max_steps,
        }
        try:
            saved = main_api_request("/experiments/robustness", payload)
            st.session_state["robustness_experiment_record"] = saved
            st.session_state["robustness_experiment_id"] = saved["id"]
        except ApiClientError as exc:
            st.error(str(exc))
    experiment_id = st.session_state.get("robustness_experiment_id")
    record = st.session_state.get("robustness_experiment_record")
    if experiment_id:
        try:
            record = main_api_request(f"/experiments/{experiment_id}")
            st.session_state["robustness_experiment_record"] = record
        except ApiClientError as exc:
            st.error(str(exc))
    if record:
        _render_robustness_record(record, spanish=spanish)


def render_scenario_workbench(frame: pd.DataFrame) -> None:
    """Collect explicit capacity assumptions, execute, persist, compare, and export."""
    language = st.radio(
        "Language / Idioma", ["English", "Español"], horizontal=True, key="what_if_language"
    )
    es = language == "Español"
    _section_header(
        "Banco de escenarios" if es else "Scenario Workbench",
        (
            "Compara predicciones fijas del modelo con supuestos sintéticos de capacidad y presupuesto."
            if es
            else "Compare fixed model predictions under alternative synthetic capacity and budget assumptions."
        ),
    )
    st.caption(SYNTHETIC_DATA_DISCLAIMER)
    all_zones = sorted(frame["zone_id"].dropna().astype(str).unique().tolist())
    if not all_zones:
        st.info(
            "No hay zonas sintéticas disponibles."
            if es
            else "No synthetic zones are available for planning."
        )
        return
    selected_zones = st.multiselect(
        "Zonas sintéticas (1–12)" if es else "Synthetic zones (1–12)",
        all_zones,
        default=all_zones[: min(2, len(all_zones))],
        max_selections=12,
        key="what_if_zones",
    )
    workflow = st.radio(
        "Flujo" if es else "Workflow",
        [
            "Comparar escenarios" if es else "Compare scenarios",
            "Optimizar asignación" if es else "Optimize allocation",
            "Analizar robustez" if es else "Analyze robustness",
        ],
        horizontal=True,
        key="scenario_workflow",
    )
    if workflow in {"Analizar robustez", "Analyze robustness"}:
        _render_robustness_workflow(spanish=es)
        return
    if workflow in {"Optimizar asignación", "Optimize allocation"}:
        dates = pd.to_datetime(frame["timestamp"], errors="coerce").dropna()
        if dates.empty:
            st.info(
                "No hay observaciones con fecha."
                if es
                else "No timestamped observations are available."
            )
            return
        capacities = (
            frame.groupby("zone_id")["access_point_capacity"].median().to_dict()
            if "access_point_capacity" in frame
            else {}
        )
        if not selected_zones:
            st.info("Selecciona al menos una zona." if es else "Select at least one zone.")
            return
        _render_optimization_workflow(
            selected_zones, capacities, dates.max().date(), dates.min().date(), spanish=es
        )
        return
    alternative_count = st.selectbox(
        "Escenarios alternativos" if es else "Alternative scenarios",
        [1, 2, 3, 4, 5],
        index=0,
        key="what_if_alternative_count",
    )
    dates = pd.to_datetime(frame["timestamp"], errors="coerce").dropna()
    if dates.empty:
        st.info(
            "No hay observaciones históricas con fecha."
            if es
            else "No timestamped historical observations are available."
        )
        return
    start, end = dates.min().date(), dates.max().date()
    zone_capacity = (
        frame.groupby("zone_id")["access_point_capacity"].median().to_dict()
        if "access_point_capacity" in frame
        else {}
    )
    with st.form("what_if_simulation_form"):
        name = st.text_input(
            "Nombre del experimento" if es else "Experiment name",
            value="Comparación hipotética de capacidad" if es else "Capacity what-if comparison",
            max_chars=120,
        )
        description = st.text_input("Descripción" if es else "Description", max_chars=500)
        when_date = st.date_input(
            "Fecha del escenario" if es else "Scenario date",
            value=end,
            min_value=start,
            max_value=end,
        )
        when_time = st.time_input(
            "Hora del escenario" if es else "Scenario hour",
            value=pd.Timestamp("2025-01-01 12:00").time(),
        )
        st.markdown("#### Supuestos de referencia" if es else "#### Baseline assumptions")
        baseline_name = st.text_input(
            "Etiqueta de referencia" if es else "Baseline label",
            value="Referencia" if es else "Baseline",
            max_chars=80,
        )
        baseline_budget = st.number_input(
            (
                "Presupuesto adicional de referencia (conexiones)"
                if es
                else "Baseline additional budget (connections)"
            ),
            min_value=0.0,
            max_value=100_000.0,
            value=0.0,
        )
        baseline_capacities = {}
        if selected_zones:
            columns = st.columns(2)
            for index, zone_id in enumerate(selected_zones):
                baseline_capacities[zone_id] = columns[index % 2].number_input(
                    (
                        f"Capacidad de referencia · {zone_id}"
                        if es
                        else f"Baseline capacity · {zone_id}"
                    ),
                    min_value=0.0,
                    max_value=100_000.0,
                    value=min(100_000.0, max(0.0, float(zone_capacity.get(zone_id, 100.0)))),
                    key=f"what_if_baseline_capacity_{zone_id}",
                )
        alternatives = []
        for alt_index in range(alternative_count):
            with st.expander(
                f"Alternativa {alt_index + 1}" if es else f"Alternative {alt_index + 1}",
                expanded=alt_index == 0,
            ):
                alt_name = st.text_input(
                    (
                        f"Etiqueta de alternativa {alt_index + 1}"
                        if es
                        else f"Alternative {alt_index + 1} label"
                    ),
                    value=f"Alternativa {alt_index + 1}" if es else f"Alternative {alt_index + 1}",
                    max_chars=80,
                    key=f"what_if_alt_name_{alt_index}",
                )
                alt_description = st.text_input(
                    (
                        f"Descripción de alternativa {alt_index + 1}"
                        if es
                        else f"Alternative {alt_index + 1} description"
                    ),
                    max_chars=500,
                    key=f"what_if_alt_description_{alt_index}",
                )
                alt_budget = st.number_input(
                    (
                        f"Presupuesto adicional alternativa {alt_index + 1} (conexiones)"
                        if es
                        else f"Alternative {alt_index + 1} additional budget (connections)"
                    ),
                    min_value=0.0,
                    max_value=100_000.0,
                    value=0.0,
                    key=f"what_if_alt_budget_{alt_index}",
                )
                capacities = {}
                if selected_zones:
                    columns = st.columns(2)
                    for zone_index, zone_id in enumerate(selected_zones):
                        capacities[zone_id] = columns[zone_index % 2].number_input(
                            (
                                f"Capacidad alternativa {alt_index + 1} · {zone_id}"
                                if es
                                else f"Alternative {alt_index + 1} capacity · {zone_id}"
                            ),
                            min_value=0.0,
                            max_value=100_000.0,
                            value=min(
                                100_000.0, max(0.0, float(zone_capacity.get(zone_id, 100.0)))
                            ),
                            key=f"what_if_alt_capacity_{alt_index}_{zone_id}",
                        )
                alternatives.append((alt_name, alt_description, alt_budget, capacities))
        submitted = st.form_submit_button(
            "Ejecutar y guardar comparación" if es else "Run and save comparison",
            type="primary",
            disabled=not selected_zones,
        )
    if submitted:
        payload = {
            "name": name,
            "description": description,
            "datetime": pd.Timestamp.combine(when_date, when_time).isoformat(),
            "baseline": {
                "name": baseline_name,
                "description": "User-defined baseline assumptions.",
                "zones": [
                    {"zone_id": zone_id, "capacity_connections": capacity}
                    for zone_id, capacity in baseline_capacities.items()
                ],
                "resource_budget_connections": baseline_budget,
            },
            "alternatives": [
                {
                    "name": alt_name,
                    "description": alt_description,
                    "zones": [
                        {"zone_id": zone_id, "capacity_connections": capacity}
                        for zone_id, capacity in capacities.items()
                    ],
                    "resource_budget_connections": budget,
                }
                for alt_name, alt_description, budget, capacities in alternatives
            ],
        }
        try:
            saved = main_api_request("/experiments/what-if", payload)
            st.session_state["what_if_experiment_id"] = saved["id"]
            st.session_state["what_if_experiment_record"] = saved
            st.success(
                f"Experimento reproducible guardado: {saved['id']}."
                if es
                else f"Saved reproducible experiment {saved['id']}."
            )
        except ApiClientError as exc:
            st.error(str(exc))
    saved_record = st.session_state.get("what_if_experiment_record")
    experiment_id = st.session_state.get("what_if_experiment_id")
    if experiment_id:
        try:
            saved_record = main_api_request(f"/experiments/{experiment_id}")
            st.session_state["what_if_experiment_record"] = saved_record
        except ApiClientError as exc:
            st.error(str(exc))
    if saved_record:
        _render_what_if_record(saved_record, spanish=es)


def render_geography(frame: pd.DataFrame) -> None:
    _section_header(
        "Geospatial intelligence",
        "Historical synthetic observations by place and time; these are not model predictions.",
    )
    language = st.radio(
        "Language / Idioma", ["English", "Español"], horizontal=True, key="geo_language"
    )
    spanish = language == "Español"
    dates = pd.to_datetime(frame["timestamp"], errors="coerce").dropna()
    if dates.empty:
        st.info(
            "No timestamped synthetic observations are available."
            if not spanish
            else "No hay observaciones sintéticas con fecha."
        )
        return
    start_default, end_default = dates.min().date(), dates.max().date()
    first, second = st.columns(2)
    date_range = first.date_input(
        "Observation dates" if not spanish else "Fechas de observación",
        value=(start_default, end_default),
        min_value=start_default,
        max_value=end_default,
        key="geo_date_range",
    )
    zone_ids = ["All", *sorted(frame["zone_id"].dropna().astype(str).unique())]
    zone_choice = second.selectbox(
        "Synthetic zone" if not spanish else "Zona sintética",
        zone_ids,
        format_func=lambda value: (
            ("All zones" if not spanish else "Todas las zonas") if value == "All" else value
        ),
        key="geo_zone_filter",
    )
    c1, c2, c3 = st.columns(3)
    hour_choice = c1.selectbox(
        "Hour" if not spanish else "Hora", ["All", *range(24)], key="geo_hour_filter"
    )
    weekdays_en = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekdays_es = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    weekday_labels = weekdays_es if spanish else weekdays_en
    weekday_choice = c2.selectbox(
        "Weekday" if not spanish else "Día de la semana",
        ["All", *weekday_labels],
        key="geo_weekday_filter",
    )
    demand_choice = c3.selectbox(
        "Demand category" if not spanish else "Categoría de demanda",
        ["All", "LOW", "HIGH"],
        key="geo_demand_filter",
    )
    selected_dates = (
        date_range
        if isinstance(date_range, (tuple, list)) and len(date_range) == 2
        else (start_default, end_default)
    )
    try:
        analysis = analyze_geospatial_demand(
            frame,
            start_date=selected_dates[0],
            end_date=selected_dates[1],
            zone_ids=None if zone_choice == "All" else [zone_choice],
            hour=None if hour_choice == "All" else int(hour_choice),
            weekday=None if weekday_choice == "All" else weekday_labels.index(weekday_choice),
            demand_level=None if demand_choice == "All" else demand_choice,
        )
    except ValueError as exc:
        st.error(str(exc))
        return
    st.caption(
        f"{len(analysis.observations):,} {('historical synthetic observations' if not spanish else 'observaciones históricas sintéticas')} · "
        f"{selected_dates[0]}–{selected_dates[1]} · "
        f"{('all hours' if hour_choice == 'All' else f'hour {hour_choice}')} · "
        f"{('all weekdays' if weekday_choice == 'All' else weekday_choice)}"
    )
    if analysis.observations.empty:
        st.info(
            "No observations match these filters. Adjust the selections."
            if not spanish
            else "Ninguna observación coincide con los filtros. Cambia las selecciones."
        )
        return
    mean_connections = analysis.observations["connections_next_hour"].mean()
    high_rate = analysis.observations["demand_level"].dropna().eq("HIGH").mean()
    m1, m2, m3 = st.columns(3)
    m1.metric("Observations" if not spanish else "Observaciones", f"{len(analysis.observations):,}")
    m2.metric(
        (
            "Mean observed next-hour connections"
            if not spanish
            else "Media observada de conexiones próxima hora"
        ),
        f"{mean_connections:.1f}",
    )
    m3.metric(
        "HIGH observation rate" if not spanish else "Proporción de observaciones HIGH",
        f"{high_rate:.1%}",
    )
    st.caption(
        "The connection value is an observed synthetic target, not a prediction."
        if not spanish
        else "Las conexiones son un objetivo sintético observado, no una predicción."
    )

    if analysis.access_points.empty:
        st.warning(
            "No valid synthetic coordinates remain after filtering."
            if not spanish
            else "No quedan coordenadas sintéticas válidas tras filtrar."
        )
    else:
        points = analysis.access_points
        global_max = pd.to_numeric(frame["connections_next_hour"], errors="coerce").max()
        fig = px.scatter_geo(
            points,
            lat="latitude",
            lon="longitude",
            color="mean_observed_next_hour_connections",
            size="observations",
            hover_name="wifi_id",
            hover_data={
                "zone_id": True,
                "observations": True,
                "mean_observed_next_hour_connections": ":.1f",
                "high_demand_rate": ":.1%",
                "latitude": False,
                "longitude": False,
            },
            color_continuous_scale="Viridis",
            range_color=(0, max(1.0, float(global_max) if pd.notna(global_max) else 1.0)),
            labels={
                "mean_observed_next_hour_connections": "Mean observed connections",
                "observations": "Observation count",
                "high_demand_rate": "HIGH observation rate",
                "wifi_id": "Synthetic AP",
            },
            title=(
                "Synthetic access-point observed demand"
                if not spanish
                else "Demanda observada en puntos sintéticos"
            ),
        )
        fig.update_geos(scope="south america", fitbounds="locations", showcountries=True)
        fig.update_layout(
            margin={"l": 0, "r": 0, "t": 45, "b": 0}, coloraxis_colorbar_title="Avg connections"
        )
        st.plotly_chart(fig, width="stretch", key="geospatial_demand_map")
        selected_ap = st.selectbox(
            "Access-point detail" if not spanish else "Detalle del punto de acceso",
            points["wifi_id"].tolist(),
            key="geo_selected_ap",
        )
        detail = points.loc[points["wifi_id"] == selected_ap].iloc[0]
        st.write(
            f"**{selected_ap} · {detail.get('zone_id', 'unknown')}** — "
            f"{detail['mean_observed_next_hour_connections']:.1f} mean observed connections, "
            f"{int(detail['observations'])} observations, "
            f"{detail['high_demand_rate']:.1%} HIGH rate."
        )

    left, right = st.columns(2)
    hourly = px.line(
        analysis.by_hour,
        x="hour",
        y="mean_observed_next_hour_connections",
        markers=True,
        title="Mean observed connections by hour" if not spanish else "Media observada por hora",
        labels={"hour": "Hour of day", "mean_observed_next_hour_connections": "Mean connections"},
    )
    hourly.update_layout(xaxis={"dtick": 1}, yaxis_title="Connections / hour")
    left.plotly_chart(hourly, width="stretch")
    weekdays = analysis.by_weekday.copy()
    weekdays["weekday_name"] = weekdays["weekday"].map(dict(enumerate(weekday_labels)))
    weekday_fig = px.bar(
        weekdays,
        x="weekday_name",
        y="mean_observed_next_hour_connections",
        title=(
            "Mean observed connections by weekday"
            if not spanish
            else "Media observada por día de semana"
        ),
        labels={
            "weekday_name": "Weekday" if not spanish else "Día",
            "mean_observed_next_hour_connections": "Mean connections",
        },
    )
    right.plotly_chart(weekday_fig, width="stretch")
    if not analysis.zone_by_hour.empty:
        heatmap_rows = analysis.zone_by_hour.reset_index()
        zone_display = "zone_name" if "zone_name" in heatmap_rows.columns else "zone_id"
        hours = sorted(column for column in heatmap_rows.columns if isinstance(column, int))
        heatmap = px.imshow(
            heatmap_rows.set_index(zone_display)[hours],
            aspect="auto",
            color_continuous_scale="Blues",
            title=(
                "Mean observed connections by zone and hour"
                if not spanish
                else "Media observada por zona y hora"
            ),
            labels={"x": "Hour of day", "y": "Synthetic zone", "color": "Connections"},
        )
        st.plotly_chart(heatmap, width="stretch")
    st.subheader("Zone demand and HIGH rates" if not spanish else "Demanda y tasas HIGH por zona")
    st.dataframe(analysis.by_zone, hide_index=True, width="stretch")
    if analysis.peak_hour is not None:
        peak_day = (
            weekday_labels[analysis.peak_weekday] if analysis.peak_weekday is not None else "—"
        )
        st.info(
            f"Peak mean observed hour: {analysis.peak_hour}:00 · peak weekday: {peak_day}."
            if not spanish
            else f"Hora pico de media observada: {analysis.peak_hour}:00 · día pico: {peak_day}."
        )
    st.caption(SYNTHETIC_DATA_DISCLAIMER)


def render_assistant() -> None:
    _section_header("AI Assistant", "Deterministic, tool-grounded answers. No LLM key is required.")
    st.session_state.setdefault("assistant_session_id", None)
    st.session_state.setdefault("assistant_messages", [])
    suggestions = [
        "What is the demand downtown?",
        "Will demand be high in the north at 6 PM?",
        "How many connections are expected in the south?",
        "¿Cuál es la demanda en el centro?",
        "How many access points are in the dataset?",
        "What are the model limitations?",
        "Explain this dashboard section.",
        "What does this prediction mean?",
        "Why is demand high?",
        "Explain the capacity indicator.",
        "What does this graph show?",
        "Explain model performance.",
        "Explícame esta sección.",
        "¿Qué significa esta predicción?",
        "¿Por qué la demanda es alta?",
        "¿Qué muestra este gráfico?",
        "How is demand historically?",
        "When is demand usually highest?",
        "Compare two zones.",
        "Which zone has higher demand?",
        "What day has the highest demand?",
        "¿Cómo es históricamente la demanda?",
        "¿Cuándo suele ser más alta?",
        "Compara dos zonas.",
        "¿Qué zona tiene mayor demanda?",
        "¿Qué día tiene mayor demanda?",
    ]
    for start in range(0, len(suggestions), 5):
        row = suggestions[start : start + 5]
        columns = st.columns(len(row))
        for column, suggestion in zip(columns, row):
            if column.button(suggestion, key=f"suggest_{suggestion}"):
                st.session_state["assistant_pending"] = suggestion
    for message in st.session_state["assistant_messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("sources"):
                st.caption("Sources: " + ", ".join(message["sources"]))
    prompt = st.chat_input("Ask about demand, a location, the dataset, or model")
    prompt = prompt or st.session_state.pop("assistant_pending", None)
    if prompt:
        st.session_state["assistant_messages"].append({"role": "user", "content": prompt})
        section = st.session_state.get("assistant_dashboard_section")
        scenario = st.session_state.get("last_scenario_result")
        context_values = {"dashboard_section": section} if section else {}
        if scenario:
            loc = scenario["scenario"]["location"]
            context_values.update(
                zone_id=loc["zone_id"],
                access_point_id=loc["access_point_id"],
                datetime=pd.Timestamp(scenario["scenario"]["scenario_time"]).to_pydatetime(),
                scenario_result=scenario,
            )
        context = AssistantContext(**context_values) if context_values else None
        chat_request = ChatRequest(
            message=prompt, session_id=st.session_state["assistant_session_id"], context=context
        )
        try:
            answer = assistant_api_request(
                "/chat", chat_request.model_dump(mode="json", exclude_none=True)
            )
        except ApiClientError as exc:
            st.error(str(exc))
            return
        st.session_state["assistant_session_id"] = answer.session_id
        st.session_state["assistant_messages"].append(
            {"role": "assistant", "content": answer.answer, "sources": answer.sources}
        )
        st.rerun()


def _render_temporal_evaluation_lab() -> None:
    _section_header("Temporal evaluation and synthetic drift lab")
    st.caption(
        "Runs bounded expanding-window fits on synthetic observations. Distribution differences are descriptive; they do not establish model degradation or real-world drift."
    )
    with st.form("temporal_evaluation_form"):
        window_count = st.slider("Chronological windows", 2, 5, 3)
        features = st.multiselect(
            "Features for distribution comparison",
            MODEL_INPUT_COLUMNS,
            default=[
                column
                for column in ("hour", "zone_type", "temperature_c")
                if column in MODEL_INPUT_COLUMNS
            ],
            max_selections=12,
        )
        run_evaluation = st.form_submit_button("Run temporal evaluation")
    if run_evaluation:
        if not features:
            st.warning("Select at least one feature for distribution comparison.")
        else:
            try:
                temporal = main_api_request(
                    "/evaluation/temporal",
                    {"window_count": window_count, "features": features},
                )
                st.session_state["temporal_evaluation_report"] = temporal
            except ApiClientError as exc:
                st.error(str(exc))
    temporal = st.session_state.get("temporal_evaluation_report")
    if temporal:
        from wifi_tunja_smart_predictor.models.temporal_evaluation import render_temporal_markdown

        st.caption(
            f"Report schema {temporal['schema_version']} · dataset SHA-256 {temporal['dataset']['sha256']} · synthetic dataset only."
        )
        rows = []
        for window in temporal["windows"]:
            metrics = window.get("metrics", {})
            rows.append(
                {
                    "window": window["window"],
                    "test_start": window["test_start"],
                    "test_end": window["test_end"],
                    "train_rows": window["train_rows"],
                    "test_rows": window["test_rows"],
                    "status": window["status"],
                    "accuracy": metrics.get("classification", {}).get("accuracy"),
                    "mae": metrics.get("regression", {}).get("mae"),
                }
            )
        st.dataframe(
            pd.DataFrame(rows),
            width="stretch",
            hide_index=True,
            alt="Chronological evaluation metrics by test window",
        )
        st.markdown("**Feature distribution comparisons**")
        st.dataframe(
            pd.DataFrame(temporal["feature_diagnostics"]),
            width="stretch",
            hide_index=True,
            alt="Synthetic feature distribution changes by evaluation window",
        )
        st.info("\n".join(temporal["summary"]["limitations"]), title="Interpretation limits")
        st.download_button(
            "Download versioned JSON report",
            data=json.dumps(temporal, indent=2, ensure_ascii=False, allow_nan=False),
            file_name="temporal-evaluation-v1.json",
            mime="application/json",
        )
        st.download_button(
            "Download Markdown summary",
            data=render_temporal_markdown(temporal),
            file_name="temporal-evaluation-v1.md",
            mime="text/markdown",
        )


def _render_synthetic_drift_monitor() -> None:
    """Display an explicitly selected, read-only synthetic feature drift report."""
    _section_header("Synthetic data drift monitor")
    st.caption(
        "Compares training inputs with a separate chronological validation/test split. "
        "Targets and official MinTIC records are excluded. Drift is descriptive, not proof of model degradation."
    )
    with st.form("synthetic_drift_monitor_form"):
        evaluation_split = st.selectbox(
            "Synthetic evaluation partition",
            ("validation", "test"),
            index=1,
        )
        analyze = st.form_submit_button("Analyze feature distributions")
    if analyze:
        try:
            st.session_state["synthetic_drift_report"] = main_api_request(
                f"/drift/monitor?evaluation_split={evaluation_split}"
            )
        except ApiClientError as exc:
            st.error(str(exc))
            return

    report = st.session_state.get("synthetic_drift_report")
    if not report:
        st.info("Choose a synthetic evaluation partition and run the read-only analysis.")
        return
    status = report.get("status", "WARNING")
    if status == "STABLE":
        st.success(f"{status}: no feature exceeded the configured descriptive thresholds.")
    elif status == "DRIFT_DETECTED":
        st.warning(f"{status}: one or more synthetic feature distributions exceeded thresholds.")
    else:
        st.info(f"{status}: some features warned or had insufficient samples.")
    st.caption(
        f"Generated {report.get('generated_at_utc', 'unknown')} · "
        f"evaluation partition {report.get('evaluation_split', 'unknown')} · synthetic only"
    )
    st.caption(
        f"Reference fingerprint: {report.get('dataset_fingerprints', {}).get('reference_features_sha256', 'unavailable')} · "
        f"evaluation fingerprint: {report.get('dataset_fingerprints', {}).get('evaluation_features_sha256', 'unavailable')}"
    )
    st.dataframe(
        pd.DataFrame(report.get("feature_results", [])),
        hide_index=True,
        width="stretch",
        alt="Synthetic training versus evaluation feature distribution metrics and statuses",
    )
    with st.expander("Interpretation and limitations"):
        st.json(report.get("configuration", {}))
        for limitation in report.get("limitations", []):
            st.caption(limitation)
        st.caption(
            "Targets excluded: "
            + ", ".join(report.get("target_exclusion", {}).get("excluded_target_columns", []))
        )
    st.download_button(
        "Download versioned drift report",
        data=json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
        file_name=f"synthetic-drift-v{report.get('schema_version', '1.0')}-{report.get('evaluation_split', 'test')}.json",
        mime="application/json",
    )


def render_performance_v3() -> None:
    _render_synthetic_drift_monitor()
    _render_temporal_evaluation_lab()
    render_performance()
    regression_comparison_path = (
        Path(__file__).resolve().parents[1]
        / "reports"
        / "metrics"
        / "regression_model_comparison.csv"
    )
    if regression_comparison_path.is_file():
        _section_header(
            "Regressor candidates",
            "Candidate selection uses validation MAE; test metrics are reported separately.",
        )
        comparison = pd.read_csv(regression_comparison_path)
        st.dataframe(comparison, width="stretch", hide_index=True)
        if "validation_mae" in comparison and "model" in comparison:
            st.plotly_chart(
                px.bar(
                    comparison,
                    x="model",
                    y="validation_mae",
                    title="Validation MAE by regressor (lower is better)",
                ),
                width="stretch",
            )
    regression = _json_file(
        Path(__file__).resolve().parents[1] / "models" / "regression_metadata.json"
    )
    _section_header("Regression and uncertainty")
    metrics = regression.get("test_metrics", {})
    for column, key, label in zip(
        st.columns(4),
        ("mae", "rmse", "r2", "test_interval_coverage"),
        ("MAE", "RMSE", "R²", "Interval coverage"),
    ):
        value = regression.get(key) if key == "test_interval_coverage" else metrics.get(key)
        column.metric(
            label,
            f"{value:.3f}" if isinstance(value, (float, int)) else "Train models to populate",
            help=MODEL_METRIC_HELP.get(key),
        )
    if regression:
        st.caption(
            f"{regression.get('interval_confidence', .9):.0%} nominal interval; calibration radius {regression.get('calibration_radius', 'unavailable')} connections. Test coverage may differ under distribution shift."
        )
    from wifi_tunja_smart_predictor.models.diagnostics import load_valid_diagnostics

    _section_header("Prediction quality diagnostics")
    try:
        report = load_valid_diagnostics()
    except (OSError, ValueError):
        st.warning("Diagnostics are unavailable or stale. Run `python scripts/evaluate_model.py`.")
        return
    st.caption(
        f"Report schema {report['schema_version']} · model {report.get('model_version') or 'unavailable'} · "
        f"evaluated {report['generated_at_utc']} · "
        f"test rows {report['test']['rows']} · all observations are synthetic."
    )
    classification = report["test"]["classification"]
    columns = st.columns(5)
    for column, key, label in zip(
        columns,
        ("accuracy", "precision", "recall", "f1", "roc_auc"),
        ("Accuracy", "Precision (HIGH)", "Recall (HIGH)", "F1 (HIGH)", "ROC-AUC"),
    ):
        value = classification.get(key)
        column.metric(
            label,
            f"{value:.3f}" if isinstance(value, (float, int)) else "N/A",
            help=MODEL_METRIC_HELP.get(key),
        )
    st.dataframe(
        pd.DataFrame.from_dict(classification["class_metrics"], orient="index")
        .rename_axis("class")
        .reset_index(),
        width="stretch",
        hide_index=True,
    )
    st.plotly_chart(
        plot_confusion_matrix_plotly(
            classification["confusion_matrix"], classification["confusion_labels"]
        ),
        width="stretch",
    )
    st.markdown("**Chronological expanding-window evaluation**")
    st.dataframe(pd.DataFrame(report["rolling_windows"]), width="stretch", hide_index=True)
    regression_test = report["test"]["regression"]
    columns = st.columns(4)
    for column, key, label in zip(
        columns,
        ("mae", "rmse", "r2", "mean_prediction_bias"),
        ("MAE", "RMSE", "R²", "Mean prediction bias"),
    ):
        value = regression_test.get(key)
        column.metric(
            label,
            f"{value:.3f}" if isinstance(value, (float, int)) else "N/A",
            help=MODEL_METRIC_HELP.get(key),
        )
    for warning in report["warnings"]:
        st.caption(f"⚠️ {warning}")


def _render_experiment_comparison(
    comparison_payload: dict, baseline_record: dict, comparison_record: dict
) -> None:
    comparisons = comparison_payload.get("comparisons")
    if not isinstance(comparisons, list) or not comparisons or not isinstance(comparisons[0], dict):
        st.error("The comparison API returned an incomplete result. Please try again.")
        return

    comparison = comparisons[0]
    baseline_result = baseline_record.get("result", {})
    comparison_result = comparison_record.get("result", {})
    baseline_configuration = baseline_record.get("configuration", {})
    comparison_configuration = comparison_record.get("configuration", {})
    if not all(
        isinstance(value, dict)
        for value in (
            baseline_result,
            comparison_result,
            baseline_configuration,
            comparison_configuration,
        )
    ):
        st.error("The saved experiment details are incomplete. No comparison is shown.")
        return
    st.markdown("#### Selected experiments")
    st.caption(
        f"Baseline: {baseline_record.get('name', 'Unnamed experiment')} · "
        f"{baseline_configuration.get('datetime', 'time unavailable')}"
    )
    st.caption(
        f"Compared with: {comparison_record.get('name', 'Unnamed experiment')} · "
        f"{comparison_configuration.get('datetime', 'time unavailable')}"
    )

    status = comparison.get("comparison_status")
    if status == "no_shared_zones":
        detail = comparison.get("interpretation_detail")
        st.warning(
            detail
            if isinstance(detail, str)
            else "These experiments share no zones, so there are no values to compare."
        )
        return
    if status != "comparable":
        st.warning("The comparison result is not assessable; no values are shown.")
        return

    detail = comparison.get("interpretation_detail")
    st.info(
        detail
        if isinstance(detail, str)
        else "Differences describe synthetic scenarios only; they are not real-network forecasts."
    )
    st.caption(
        "Differences equal comparison minus baseline; positive values are higher and negative "
        "values are lower. Values are estimated connection counts."
    )
    baseline_zones = (
        {
            zone.get("zone_id"): zone
            for zone in baseline_result.get("zones", [])
            if isinstance(zone, dict) and zone.get("zone_id")
        }
        if isinstance(baseline_result.get("zones", []), list)
        else {}
    )
    comparison_zones = (
        {
            zone.get("zone_id"): zone
            for zone in comparison_result.get("zones", [])
            if isinstance(zone, dict) and zone.get("zone_id")
        }
        if isinstance(comparison_result.get("zones", []), list)
        else {}
    )
    changes = comparison.get("changes", {})
    shared_zones = comparison.get("shared_zones", [])
    if not isinstance(changes, dict) or not isinstance(shared_zones, list):
        st.error("The comparison API returned incomplete zone data. No values are shown.")
        return
    rows = []
    for zone_id in shared_zones:
        if not isinstance(zone_id, str):
            continue
        baseline_zone = baseline_zones.get(zone_id, {})
        comparison_zone = comparison_zones.get(zone_id, {})
        change = changes.get(zone_id, {})
        if not isinstance(change, dict):
            change = {}
        rows.append(
            {
                "Zone ID": zone_id,
                "Demand · baseline": baseline_zone.get("demand"),
                "Demand · comparison": comparison_zone.get("demand"),
                "Demand difference": change.get("demand_connections"),
                "Effective capacity · baseline": baseline_zone.get("effective_capacity"),
                "Effective capacity · comparison": comparison_zone.get("effective_capacity"),
                "Effective capacity difference": change.get("capacity_connections"),
                "Overload · baseline": baseline_zone.get("overload_connections"),
                "Overload · comparison": comparison_zone.get("overload_connections"),
                "Overload difference": change.get("overload_connections"),
            }
        )
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    else:
        st.info("The API returned no shared-zone values to display.")


def _recorded_value(value) -> str:
    """Format optional persisted values without treating zero or false as missing."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return "Not recorded"
    if isinstance(value, (dict, list)) and not value:
        return "Not recorded"
    return str(value)


def _render_experiment_detail(record: dict) -> None:
    """Show persisted experiment context, results, validation, and provenance."""
    if not isinstance(record, dict):
        st.error("The experiment detail response is malformed.")
        return

    configuration = record.get("configuration")
    configuration = configuration if isinstance(configuration, dict) else {}
    result = record.get("result")
    result = result if isinstance(result, dict) else {}
    st.subheader("Selected experiment details")
    st.caption(f"Experiment ID: {_recorded_value(record.get('id'))}")
    metadata_columns = st.columns(3)
    metadata_columns[0].metric("Created (UTC)", _recorded_value(record.get("created_at_utc")))
    metadata_columns[1].metric("Status", _recorded_value(record.get("status")))
    metadata_columns[2].metric("Experiment type", _recorded_value(record.get("experiment_type")))

    st.markdown("**Recorded scenario context**")
    scenario_time = configuration.get("datetime") or result.get("time_window")
    st.caption(f"Scenario date and time: {_recorded_value(scenario_time)}")
    st.caption(f"Description: {_recorded_value(configuration.get('description'))}")
    budget = configuration.get("resource_budget_connections")
    st.caption(f"Allocation budget (connections): {_recorded_value(budget)}")
    configured_zones = configuration.get("zones")
    if isinstance(configured_zones, list) and configured_zones:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Synthetic zone ID": _recorded_value(zone.get("zone_id")),
                        "Configured capacity (connections)": _recorded_value(
                            zone.get("capacity_connections")
                        ),
                    }
                    for zone in configured_zones
                    if isinstance(zone, dict)
                ]
            ),
            hide_index=True,
            width="stretch",
        )
    else:
        st.info("Synthetic zone configuration was not recorded for this experiment.")

    st.markdown("**Stored scenario results**")
    st.info("Demand classification: Not recorded for this experiment.")
    result_zones = result.get("zones")
    if isinstance(result_zones, list) and result_zones:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Synthetic zone ID": _recorded_value(zone.get("zone_id")),
                        "Estimated next-hour connections": _recorded_value(zone.get("demand")),
                        "Effective capacity (connections)": _recorded_value(
                            zone.get("effective_capacity", zone.get("capacity"))
                        ),
                        "Overload (connections)": _recorded_value(
                            zone.get(
                                "overload_connections", zone.get("capacity_deficit_connections")
                            )
                        ),
                        "Recorded status": _recorded_value(zone.get("status")),
                    }
                    for zone in result_zones
                    if isinstance(zone, dict)
                ]
            ),
            hide_index=True,
            width="stretch",
        )
    else:
        st.info("Per-zone prediction results were not recorded for this experiment.")
    if not result:
        st.info("No result payload was recorded for this experiment.")

    provenance = result.get("provenance")
    if isinstance(provenance, dict) and provenance:
        st.markdown("**Recorded data and model provenance**")
        st.caption(f"Dataset version: {_recorded_value(provenance.get('dataset_version'))}")
        st.caption(
            "Dataset fingerprint: "
            f"{_recorded_value(provenance.get('dataset_sha256'))} · algorithm: "
            f"{_recorded_value(provenance.get('dataset_fingerprint_algorithm'))}"
        )
        model_traces = provenance.get("models")
        if isinstance(model_traces, list) and model_traces:
            for index, trace in enumerate(model_traces, start=1):
                if not isinstance(trace, dict):
                    st.caption(f"Model trace {index}: Not recorded")
                    continue
                st.caption(
                    f"Model trace {index} · application version: "
                    f"{_recorded_value(trace.get('application_version'))} · "
                    f"prediction ID: {_recorded_value(trace.get('prediction_id'))}"
                )
                for role in ("classifier", "regressor"):
                    reference = trace.get(role)
                    reference = reference if isinstance(reference, dict) else {}
                    st.caption(
                        f"{role.title()}: {_recorded_value(reference.get('selected_model'))} · "
                        f"version {_recorded_value(reference.get('model_version'))} · "
                        f"artifact SHA-256 {_recorded_value(reference.get('artifact_sha256'))}"
                    )
        else:
            st.caption("Model artifact provenance: Not recorded")
    else:
        st.info("Dataset and model provenance was not recorded for this experiment.")

    integrity = record.get("integrity")
    if isinstance(integrity, dict):
        reasons = integrity.get("reason_codes")
        st.caption(
            f"Record validation: {_recorded_value(integrity.get('status'))} · "
            f"assessment: {_recorded_value(integrity.get('assessment_status'))} · "
            f"reason codes: {_recorded_value(reasons)}"
        )
    else:
        st.caption("Record validation: Not recorded")
    st.caption("Comparison compatibility is evaluated when two saved experiments are compared.")
    st.caption(
        "This saved experiment uses synthetic data and does not represent measured public WiFi "
        "demand in Tunja or an operational recommendation."
    )
    with st.expander("Complete stored scenario configuration"):
        st.json(configuration)
    with st.expander("Complete stored result and validation details"):
        st.json({"result": result, "integrity": integrity})


def _render_experiment_history_analytics(analytics: dict) -> None:
    """Present API-calculated analytics for the complete filtered history."""
    with st.expander("Filtered experiment history analytics", expanded=True):
        total = analytics.get("total_experiment_count")
        if not isinstance(total, int) or total < 0:
            st.info("History analytics are unavailable because the response is incomplete.")
            return

        st.metric("Experiments in filtered history", total)
        st.caption(
            "Aggregated across all matching valid records, including records on other pages. "
            "Trend dates use created_at_utc normalized to UTC; they are not scenario dates."
        )
        if total == 0:
            st.info("No saved experiments match the current filters.")
            return

        zone_rows = analytics.get("experiments_by_zone")
        date_rows = analytics.get("experiments_by_creation_date_utc")
        chart_columns = st.columns(2)
        if isinstance(zone_rows, list) and zone_rows:
            chart_columns[0].plotly_chart(
                px.bar(
                    pd.DataFrame(zone_rows),
                    x="zone_id",
                    y="experiment_count",
                    title="Experiments by synthetic zone ID",
                    labels={
                        "zone_id": "Synthetic zone ID",
                        "experiment_count": "Experiments",
                    },
                ),
                width="stretch",
            )
        else:
            chart_columns[0].info("No valid synthetic zone IDs are available for grouping.")
        if isinstance(date_rows, list) and date_rows:
            chart_columns[1].plotly_chart(
                px.line(
                    pd.DataFrame(date_rows),
                    x="date_utc",
                    y="experiment_count",
                    markers=True,
                    title="Experiments by creation date (UTC)",
                    labels={"date_utc": "Creation date (UTC)", "experiment_count": "Experiments"},
                ),
                width="stretch",
            )
        else:
            chart_columns[1].info("No valid creation dates are available for the trend.")

        numeric_summaries = analytics.get("numeric_summaries")
        summary_labels = {
            "configured_capacity_connections": "Configured capacity · connections per zone",
            "allocation_budget_connections": "Allocation budget · connections per experiment",
            "estimated_next_hour_connections": "Stored next-hour estimates · connections per zone",
        }
        summary_rows = []
        if isinstance(numeric_summaries, dict):
            for key, label in summary_labels.items():
                summary = numeric_summaries.get(key)
                if not isinstance(summary, dict):
                    continue
                observation_count = summary.get("observation_count", 0)
                statistics = summary.get("statistics")
                if isinstance(statistics, dict) and observation_count >= 2:
                    rendered_statistics = ", ".join(
                        f"{name}: {statistics[name]:.2f}"
                        for name in ("minimum", "maximum", "mean", "median")
                        if isinstance(statistics.get(name), (int, float))
                    )
                elif observation_count > 0:
                    rendered_statistics = "Insufficient observations for summary statistics"
                else:
                    rendered_statistics = "No numeric observations"
                summary_rows.append(
                    {
                        "Metric": label,
                        "Valid observations": observation_count,
                        "Summary (min, max, mean, median)": rendered_statistics,
                    }
                )
        if summary_rows:
            st.dataframe(pd.DataFrame(summary_rows), hide_index=True, width="stretch")

        integrity_counts = analytics.get("record_integrity_counts")
        if isinstance(integrity_counts, dict) and integrity_counts:
            st.caption(
                "Filtered record integrity counts: "
                + ", ".join(f"{status}: {count}" for status, count in integrity_counts.items())
            )
        missing_counts = analytics.get("missing_experiment_counts")
        missing_labels = {
            "zone_configuration": "no valid zone configuration",
            "configured_capacity": "no valid configured capacity",
            "configured_capacity_values": "missing/invalid capacity entries",
            "allocation_budget": "no valid allocation budget",
            "connection_estimates": "no valid stored connection estimate",
            "dataset_fingerprint": "no stored dataset fingerprint",
            "model_provenance": "no stored model provenance",
            "invalid_records_excluded_from_field_analytics": "integrity-invalid records excluded from zone/numeric analytics",
        }
        if isinstance(missing_counts, dict) and any(missing_counts.values()):
            st.caption(
                "Missing/incomplete analytical fields: "
                + "; ".join(
                    f"{missing_labels.get(key, key)}: {count}"
                    for key, count in missing_counts.items()
                    if count
                )
            )
        else:
            st.caption("No missing analytical fields were found in the filtered records.")
        st.caption(
            "Capacity and estimate summaries count persisted zone values; allocation budgets "
            "count per experiment. Statistics require at least two valid numeric observations."
        )


def _render_page(title: str, kind: str) -> None:
    section_names = {
        "Overview": "Overview",
        "Scenario": "Live Scenario",
        "WhatIf": "Scenario Workbench",
        "Demand": "Demand Explorer",
        "Geography": "Geographic Analysis",
        "Network": "Network Analysis",
        "Performance": "Model Performance",
        "Assistant": "AI Assistant",
        "Advanced": "Advanced Prediction",
        "About": "About",
        "Experiments": "Experiment History",
        "MLExperiments": "Experiment Orchestration",
        "RealConnectivity": "Real Connectivity Intelligence",
    }
    if kind != "Assistant":
        st.session_state["assistant_dashboard_section"] = section_names.get(kind)
    st.title(title)
    product_scope = (
        "official municipal source records · separate from synthetic models"
        if kind == "RealConnectivity"
        else "synthetic decision-support prototype"
    )
    st.caption(f"WiFi Tunja Smart Predictor · v{PROJECT_VERSION} · {product_scope}")
    if kind == "About":
        _render_architecture_diagnostics()
        _render_operational_observability()
        _render_model_artifact_inventory()
    if kind == "Overview":
        frame = _load_frame()
        render_overview(frame)
        metadata = _json_file(MODEL_METADATA_PATH)
        regression = _json_file(
            Path(__file__).resolve().parents[1] / "models" / "regression_metadata.json"
        )
        m1, m2, m3 = st.columns(3)
        m1.metric(
            "Classifier",
            (
                "Ready"
                if (
                    Path(__file__).resolve().parents[1] / "models" / "wifi_demand_classifier.joblib"
                ).is_file()
                else "Train required"
            ),
        )
        m2.metric(
            "Regressor",
            (
                "Ready"
                if (
                    Path(__file__).resolve().parents[1] / "models" / "wifi_demand_regressor.joblib"
                ).is_file()
                else "Train required"
            ),
        )
        m3.metric(
            "Selected models",
            f"{metadata.get('selected_model', '—')} / {regression.get('selected_model', '—')}",
        )
        st.markdown(
            "Start with a location and time in Scenario Prediction to get a class, connection estimate, interval, capacity proxy, and associated factors."
        )
        st.subheader("Explore the workflow")
        st.caption(
            "Synthetic ML and scenario analysis are separate from official municipal connectivity data."
        )
        workflow = st.columns(3)
        workflow[0].page_link(
            DASHBOARD_PAGE_OBJECTS["Live Scenario"],
            label="Scenario analysis",
            icon=":material/route:",
        )
        workflow[1].page_link(
            DASHBOARD_PAGE_OBJECTS["Experiment Orchestration"],
            label="Run synthetic evaluation",
            icon=":material/science:",
        )
        workflow[2].page_link(
            DASHBOARD_PAGE_OBJECTS["Model Performance"],
            label="Review model and drift reports",
            icon=":material/monitoring:",
        )
        evidence = st.columns(3)
        evidence[0].page_link(
            DASHBOARD_PAGE_OBJECTS["Experiment History"],
            label="Inspect experiment history",
            icon=":material/history:",
        )
        evidence[1].page_link(
            DASHBOARD_PAGE_OBJECTS["About"],
            label="Inspect audit and system evidence",
            icon=":material/fact_check:",
        )
        evidence[2].page_link(
            DASHBOARD_PAGE_OBJECTS["Real Connectivity Intelligence"],
            label="View official descriptive data",
            icon=":material/public:",
        )
    elif kind == "Scenario":
        render_scenario(_load_frame())
    elif kind == "WhatIf":
        render_scenario_workbench(_load_frame())
    elif kind == "Demand":
        render_demand(_load_frame())
    elif kind == "Geography":
        render_geography(_load_frame())
    elif kind == "Network":
        render_network(_load_frame())
    elif kind == "Performance":
        render_performance_v3()
        _render_model_run_comparison()
    elif kind == "Assistant":
        render_assistant()
    elif kind == "Experiments":
        st.caption(
            "Saved synthetic capacity-planning experiments. Values are estimates in connection counts."
        )
        try:
            page_size = 25
            search = st.text_input(
                "Search experiment ID or name",
                key="experiment_history_search",
                on_change=_reset_experiment_history_page,
            )
            zone_id = st.text_input(
                "Synthetic zone ID",
                key="experiment_history_zone",
                on_change=_reset_experiment_history_page,
            )
            date_range = st.date_input(
                "Creation date range (UTC, inclusive)",
                value=(),
                key="experiment_history_dates",
                on_change=_reset_experiment_history_page,
            )
            st.button("Clear filters", on_click=_clear_experiment_history_filters)
            page_number = st.number_input(
                "History page",
                min_value=1,
                value=1,
                step=1,
                key="experiment_history_page",
            )
            offset = (page_number - 1) * page_size
            params = {"limit": page_size, "offset": offset}
            if search.strip():
                params["search"] = search.strip()
            if zone_id.strip():
                params["zone_id"] = zone_id.strip()
            if isinstance(date_range, tuple) and len(date_range) == 2:
                params["start_date"] = date_range[0].isoformat()
                params["end_date"] = date_range[1].isoformat()
            page = main_api_request(f"/experiments?{urlencode(params)}")
            experiments = page["items"]
            warnings = page.get("integrity_warnings", [])
            total_count = page.get("total_count", len(experiments) + offset)
            analytics = page.get("analytics")
            if isinstance(analytics, dict):
                _render_experiment_history_analytics(analytics)
            elif "analytics" in page:
                st.info("History analytics are unavailable because the response is malformed.")
            for warning in warnings:
                st.warning(
                    f"Record {warning.get('experiment_id', 'unknown')} omitted: {warning.get('reason_code', 'INTEGRITY_WARNING')}"
                )
            if not experiments:
                if search.strip() or zone_id.strip() or date_range:
                    st.info(
                        "No experiments match these filters. Clear filters to restore the full history."
                    )
                elif offset:
                    st.info(
                        "No experiments on this page. Choose an earlier page to view saved history."
                    )
                else:
                    st.info("No saved experiments yet. Run and save one from Scenario Prediction.")
            else:
                st.caption(
                    f"Showing {len(experiments)} of {total_count} matching records · "
                    "synthetic scenario history"
                )
                integrity_labels = {
                    "verified": "Verified · assessment possible",
                    "incomplete": "Incomplete · assessment not possible",
                    "invalid": "Invalid · assessment not possible",
                }
                for item in experiments:
                    integrity = item.get("integrity", {})
                    status = integrity.get("status", "incomplete")
                    if status != "verified":
                        reasons = ", ".join(integrity.get("reason_codes", []))
                        st.warning(
                            f"{item.get('name', item['id'])}: {integrity_labels.get(status, status)}. "
                            f"Reason codes: {reasons or 'not recorded'}. / "
                            f"{item.get('name', item['id'])}: Incompleto o inválido; evaluación no posible. "
                            f"Códigos: {reasons or 'sin registro'}."
                        )
                selected_id = st.selectbox(
                    "Experiment",
                    [item["id"] for item in experiments],
                    format_func=lambda value: next(
                        f"{item['name']} · {item['created_at_utc']}"
                        for item in experiments
                        if item["id"] == value
                    ),
                )
                with st.spinner("Loading saved experiment details…"):
                    record = main_api_request(f"/experiments/{selected_id}")
                if isinstance(record, dict):
                    _render_experiment_detail(record)
                else:
                    st.error("The experiment detail response is malformed.")
                selected_integrity = (
                    record.get("integrity")
                    if isinstance(record, dict) and isinstance(record.get("integrity"), dict)
                    else {}
                )
                compare_ids = [
                    item["id"]
                    for item in experiments
                    if item["id"] != selected_id
                    and item.get("integrity", {}).get("status") == "verified"
                    and selected_integrity.get("status") == "verified"
                ]
                comparison_id = st.selectbox(
                    "Compare with",
                    [None, *compare_ids],
                    format_func=lambda value: next(
                        (
                            item.get("name", item["id"])
                            for item in experiments
                            if item["id"] == value
                        ),
                        "Select a verified experiment",
                    ),
                )
                baseline_name = next(
                    item.get("name", selected_id)
                    for item in experiments
                    if item["id"] == selected_id
                )
                comparison_name = next(
                    (
                        item.get("name", comparison_id)
                        for item in experiments
                        if item["id"] == comparison_id
                    ),
                    "no comparison selected",
                )
                st.caption(f"Selected: {baseline_name} ↔ {comparison_name}")
                if st.button("Compare selected experiments", disabled=comparison_id is None):
                    st.session_state.pop(EXPERIMENT_COMPARISON_STATE_KEY, None)
                    try:
                        with st.spinner("Comparing saved synthetic experiments…"):
                            comparison = main_api_request(
                                "/experiments/compare",
                                {"experiment_ids": [selected_id, comparison_id]},
                            )
                            comparison_record = main_api_request(f"/experiments/{comparison_id}")
                        comparison_state = {
                            "baseline_id": selected_id,
                            "comparison_id": comparison_id,
                            "comparison": comparison,
                            "baseline_record": record,
                            "comparison_record": comparison_record,
                        }
                        st.session_state[EXPERIMENT_COMPARISON_STATE_KEY] = comparison_state
                        try:
                            report_envelope = build_experiment_comparison_report(
                                record, comparison_record, comparison
                            )
                            comparison_state["json_report"] = serialize_experiment_json(
                                report_envelope
                            )
                            comparison_state["markdown_report"] = (
                                render_experiment_comparison_markdown(report_envelope)
                            )
                        except (TypeError, ValueError, OverflowError):
                            comparison_state["report_error"] = True
                    except ApiClientError as exc:
                        if "HTTP 409" in str(exc):
                            st.warning(
                                "These experiments are incompatible. Comparison requires the "
                                "same scenario time, dataset fingerprint, model artifact "
                                "fingerprints, and recorded versions."
                            )
                        else:
                            st.error(str(exc))
                comparison_state = st.session_state.get(EXPERIMENT_COMPARISON_STATE_KEY)
                if (
                    isinstance(comparison_state, dict)
                    and comparison_state.get("baseline_id") == selected_id
                    and comparison_state.get("comparison_id") == comparison_id
                ):
                    _render_experiment_comparison(
                        comparison_state["comparison"],
                        comparison_state["baseline_record"],
                        comparison_state["comparison_record"],
                    )
                    if comparison_state.get("report_error"):
                        st.error(
                            "The comparison is visible, but its reports could not be generated "
                            "from the returned data."
                        )
                    elif isinstance(comparison_state.get("json_report"), str) and isinstance(
                        comparison_state.get("markdown_report"), str
                    ):
                        st.caption(
                            "JSON contains the comparison response, compatibility details, "
                            "scenario context, dataset/model provenance, and synthetic-data "
                            "disclaimer. Markdown presents the same information in a readable form."
                        )
                        safe_ids = [
                            re.sub(r"[^A-Za-z0-9_-]+", "-", experiment_id).strip("-") or "unknown"
                            for experiment_id in (selected_id, comparison_id)
                        ]
                        file_stem = f"experiment-comparison-{safe_ids[0]}-{safe_ids[1]}"
                        json_column, markdown_column = st.columns(2)
                        json_column.download_button(
                            "Download JSON comparison report",
                            comparison_state["json_report"],
                            file_name=f"{file_stem}.json",
                            mime="application/json",
                        )
                        markdown_column.download_button(
                            "Download Markdown comparison report",
                            comparison_state["markdown_report"],
                            file_name=f"{file_stem}.md",
                            mime="text/markdown",
                        )
                json_column, markdown_column = st.columns(2)
                try:
                    report = main_api_request(f"/experiments/{selected_id}/report?format=json")
                    json_column.download_button(
                        "Download JSON report",
                        json.dumps(report, indent=2, ensure_ascii=False),
                        file_name=f"experiment-{selected_id}.json",
                        mime="application/json",
                    )
                except ApiClientError as exc:
                    json_column.error(f"Individual JSON report unavailable: {exc}")
                try:
                    markdown_report = main_api_text_request(
                        f"/experiments/{selected_id}/report?format=markdown"
                    )
                    markdown_column.download_button(
                        "Download Markdown report",
                        markdown_report,
                        file_name=f"experiment-{selected_id}.md",
                        mime="text/markdown",
                    )
                except ApiClientError as exc:
                    markdown_column.error(f"Individual Markdown report unavailable: {exc}")
        except ApiClientError as exc:
            st.error(str(exc))
    elif kind == "MLExperiments":
        render_ml_experiment_orchestration()
    elif kind == "RealConnectivity":
        _render_real_connectivity()
    elif kind == "Advanced":
        render_prediction(_load_frame())
    else:
        st.markdown(
            "This prototype uses synthetic access points, coordinates, contexts, and outcomes. It has no live telemetry or real-time provider. Classification predicts `demand_level`; regression estimates `connections_next_hour`. The conformal interval is calibrated on validation residuals. Feature sensitivity does not establish causation. See `docs/` for methodology, API, privacy, and limitations."
        )


def render_ml_experiment_orchestration() -> None:
    """Submit a bounded synthetic training run and inspect saved reports."""
    with st.expander("Compare snapshot diagnostics reports", expanded=False):
        st.caption(
            "Offline comparison only. Reports are processed locally and are not saved or uploaded."
        )
        left, right = st.columns(2)
        report_a = left.file_uploader(
            "First diagnostics report", type=["json", "csv"], key="snapshot_compare_a"
        )
        report_b = right.file_uploader(
            "Second diagnostics report", type=["json", "csv"], key="snapshot_compare_b"
        )
        if report_a is not None and report_b is not None:
            first_bytes, second_bytes = report_a.getvalue(), report_b.getvalue()
            max_size = 2 * 1024 * 1024
            if len(first_bytes) > max_size or len(second_bytes) > max_size:
                st.error("Each report must be 2 MiB or smaller.")
            else:
                import tempfile

                from wifi_tunja_smart_predictor.experiments.ml_policy_export_history import (
                    compare_snapshot_diagnostics_reports,
                    render_history_json,
                    render_snapshot_comparison_csv,
                    render_snapshot_comparison_markdown,
                )

                try:
                    with tempfile.TemporaryDirectory(prefix="snapshot-compare-") as directory:
                        first_path = Path(directory) / Path(report_a.name).name
                        second_path = Path(directory) / Path(report_b.name).name
                        first_path.write_bytes(first_bytes)
                        second_path.write_bytes(second_bytes)
                        comparison = compare_snapshot_diagnostics_reports(first_path, second_path)
                    st.write(
                        f"Compatibility: **{comparison['compatibility_status']}** · "
                        f"Result: **{comparison['result_status']}**"
                    )
                    changes = [
                        {"status": status, **item}
                        for status in ("added", "removed", "changed", "unchanged", "unavailable")
                        for item in comparison[status]
                    ]
                    status_filter = st.multiselect(
                        "Show comparison states",
                        sorted({row["status"] for row in changes}),
                        default=sorted({row["status"] for row in changes}),
                    )
                    section_filter = st.multiselect(
                        "Show sections",
                        sorted({row["field"].split(".", 1)[0] for row in changes}),
                        default=sorted({row["field"].split(".", 1)[0] for row in changes}),
                    )
                    visible = [
                        row
                        for row in changes
                        if row["status"] in status_filter
                        and row["field"].split(".", 1)[0] in section_filter
                    ]
                    st.dataframe(pd.DataFrame(visible), width="stretch", hide_index=True)
                    for file_format, rendered, mime in (
                        ("json", render_history_json(comparison), "application/json"),
                        ("csv", render_snapshot_comparison_csv(comparison), "text/csv"),
                        (
                            "md",
                            render_snapshot_comparison_markdown(comparison),
                            "text/markdown",
                        ),
                    ):
                        st.download_button(
                            f"Download {file_format.upper()} report",
                            rendered,
                            file_name=f"snapshot-comparison.{file_format}",
                            mime=mime,
                        )
                except (OSError, ValueError):
                    st.error("The selected reports could not be safely processed.")
                except Exception:
                    st.error("The selected reports are malformed or incompatible.")
    st.caption("Runs one allowlisted candidate on synthetic data with the chronological split.")
    st.warning(
        "All experiment data and metrics are synthetic. Runs do not validate real WiFi demand "
        "and never use official MinTIC records. Candidate artifacts are not persisted."
    )
    with st.form("ml_experiment_create"):
        task = st.selectbox("Task", ["classification", "regression"])
        candidates = (
            [
                "logistic_regression",
                "decision_tree",
                "random_forest",
                "knn",
                "naive_bayes",
            ]
            if task == "classification"
            else ["random_forest_regressor", "hist_gradient_boosting_regressor"]
        )
        candidate = st.selectbox("Model candidate", candidates)
        evaluation_split = st.selectbox("Evaluation partition", ["validation", "test"])
        hyperparameters_text = st.text_area(
            "Hyperparameters JSON",
            value="{}",
            help="Optional. The API validates candidate-specific parameter names and bounds.",
        )
        submitted = st.form_submit_button("Run synthetic experiment")
    if submitted:
        try:
            hyperparameters = json.loads(hyperparameters_text)
            if not isinstance(hyperparameters, dict):
                raise ValueError("Hyperparameters must be a JSON object.")
            result = main_api_request(
                "/ml-experiments",
                {
                    "task": task,
                    "model_candidate": candidate,
                    "evaluation_split": evaluation_split,
                    "hyperparameters": hyperparameters,
                },
                headers={"X-Idempotency-Key": uuid4().hex},
            )
            st.session_state["ml_experiment_selected_id"] = result["experiment_id"]
            if result["status"] == "FAILED":
                st.error(result.get("error", {}).get("message", "Experiment failed."))
            else:
                st.success(f"Experiment {result['experiment_id']} finished: {result['status']}.")
        except (json.JSONDecodeError, ValueError) as exc:
            st.error(str(exc))
        except ApiClientError as exc:
            st.error(str(exc))

    st.subheader("Recent ML experiments")
    try:
        page = main_api_request("/ml-experiments?limit=20&offset=0")
    except ApiClientError as exc:
        st.info(f"Experiment history is unavailable: {exc}")
        return
    records = page.get("items", [])
    if not records:
        st.info("No ML experiment runs have been recorded yet.")
        return
    summary = [
        {
            "experiment_id": row.get("experiment_id"),
            "created_at_utc": row.get("created_at_utc"),
            "status": row.get("status"),
            "task": row.get("configuration", {}).get("task"),
            "candidate": row.get("configuration", {}).get("model_candidate"),
            "evaluation_split": row.get("configuration", {}).get("evaluation_split"),
        }
        for row in records
    ]
    st.dataframe(pd.DataFrame(summary), use_container_width=True, hide_index=True)
    identifiers = [row["experiment_id"] for row in records]
    current = st.session_state.get("ml_experiment_selected_id")
    default_index = identifiers.index(current) if current in identifiers else 0
    selected_id = st.selectbox("Inspect experiment", identifiers, index=default_index)
    try:
        record = main_api_request(f"/ml-experiments/{selected_id}")
        st.json(record)
        report = main_api_request(f"/ml-experiments/{selected_id}/report")
        st.download_button(
            "Download reproducible JSON report",
            json.dumps(report, indent=2, ensure_ascii=False),
            file_name=f"ml-experiment-{selected_id}.json",
            mime="application/json",
        )
    except ApiClientError as exc:
        st.error(f"Experiment details are unavailable: {exc}")

    st.subheader("Compare saved ML experiments")
    st.caption(
        "Only compatible runs receive metric deltas. Classification and regression are "
        "compared separately; this view does not choose a universal best model."
    )
    selected_experiments = st.multiselect(
        "Select 2–10 experiments",
        options=identifiers,
        default=[],
        key="ml_experiment_comparison_selection",
    )
    if st.button(
        "Compare selected experiments",
        disabled=not 2 <= len(selected_experiments) <= 10,
    ):
        try:
            st.session_state[ML_EXPERIMENT_COMPARISON_STATE_KEY] = main_api_request(
                "/ml-experiments/compare",
                {"experiment_ids": selected_experiments},
            )
        except ApiClientError as exc:
            st.error(f"Experiment comparison failed: {exc}")
    comparison_report = st.session_state.get(ML_EXPERIMENT_COMPARISON_STATE_KEY)
    if isinstance(comparison_report, dict):
        st.metric("Comparison status", comparison_report.get("overall_status", "UNKNOWN"))
        comparison_rows = []
        for pair in comparison_report.get("comparisons", []):
            for metric in pair.get("metric_results", []):
                comparison_rows.append(
                    {
                        "Left experiment": pair.get("left_experiment_id"),
                        "Right experiment": pair.get("right_experiment_id"),
                        "Pair status": pair.get("status"),
                        "Metric": metric.get("metric"),
                        "Left value": metric.get("left_value"),
                        "Right value": metric.get("right_value"),
                        "Delta": metric.get("delta"),
                        "Assessment": metric.get("assessment"),
                    }
                )
        if comparison_rows:
            st.dataframe(pd.DataFrame(comparison_rows), use_container_width=True, hide_index=True)
        else:
            st.info("No compatible shared metrics were available for the selected runs.")
        st.json(comparison_report)
        st.download_button(
            "Download comparison JSON",
            json.dumps(comparison_report, indent=2, ensure_ascii=False),
            file_name="ml-experiment-comparison.json",
            mime="application/json",
        )

    st.subheader("Automated evaluation gates")
    st.caption(
        "Apply explicit metric thresholds to completed synthetic runs. Incompatible data or "
        "evaluation windows produce inconclusive results; gates never promote models."
    )
    task = st.selectbox("Gate task", ["classification", "regression"], key="ml_gate_task")
    gate_ids = [
        row["experiment_id"]
        for row in summary
        if row.get("task") == task and row.get("status") == "COMPLETED"
    ]
    gate_selection = st.multiselect(
        "Completed experiments for the gate",
        options=gate_ids,
        key="ml_gate_experiment_selection",
        help="Runs must have compatible datasets, runtime, task, and chronological windows.",
    )
    default_criteria = (
        '[{"metric":"f1","operator":"gte","threshold":0.7}]'
        if task == "classification"
        else '[{"metric":"mae","operator":"lte","threshold":10.0}]'
    )
    criteria_text = st.text_area(
        "Acceptance criteria JSON",
        value=default_criteria,
        key="ml_gate_criteria_json",
        help="Use gte for higher-is-better metrics and lte for MAE/RMSE.",
    )
    if st.button("Evaluate acceptance gates", disabled=not 2 <= len(gate_selection) <= 10):
        try:
            criteria = json.loads(criteria_text)
            if not isinstance(criteria, list):
                raise ValueError("Criteria must be a JSON list.")
            st.session_state["ml_experiment_gate_report"] = main_api_request(
                "/ml-experiments/gates",
                {"experiment_ids": gate_selection, "task": task, "criteria": criteria},
            )
        except (json.JSONDecodeError, ValueError) as exc:
            st.error(str(exc))
        except ApiClientError as exc:
            st.error(f"Evaluation gate request failed: {exc}")
    gate_report = st.session_state.get("ml_experiment_gate_report")
    if isinstance(gate_report, dict):
        gate_rows = [
            {
                "Experiment": result.get("experiment_id"),
                "Gate status": result.get("status"),
                "Explanation": result.get("explanation"),
                "Reasons": ", ".join(result.get("reasons", [])),
            }
            for result in gate_report.get("results", [])
        ]
        if gate_rows:
            st.dataframe(pd.DataFrame(gate_rows), width="stretch", hide_index=True)
        st.json(gate_report)
        st.download_button(
            "Download evaluation gate JSON",
            json.dumps(gate_report, indent=2, ensure_ascii=False),
            file_name="ml-experiment-evaluation-gates.json",
            mime="application/json",
        )

    st.subheader("Reusable evaluation policies")
    st.caption(
        "Browse immutable policy versions, create a new profile or append a version, and "
        "evaluate a completed synthetic experiment."
    )
    try:
        policy_page = main_api_request("/ml-experiments/policies?limit=100&offset=0")
    except ApiClientError as exc:
        st.info(f"Evaluation policies are unavailable: {exc}")
        return
    policies = policy_page.get("items", [])
    if policies:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Policy ID": item.get("policy_id"),
                        "Version": item.get("version"),
                        "Name": item.get("name"),
                        "Description": item.get("description"),
                        "Tags": ", ".join(item.get("tags", [])),
                    }
                    for item in policies
                ]
            ),
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No reusable evaluation policies have been created yet.")

    with st.form("ml_evaluation_policy_create"):
        policy_choices = ["Create a new policy"] + [
            f"{item['policy_id']} (latest v{item['version']})" for item in policies
        ]
        selected_policy_choice = st.selectbox("Policy to create or version", policy_choices)
        policy_id = (
            selected_policy_choice.split(" (latest v", maxsplit=1)[0]
            if selected_policy_choice != "Create a new policy"
            else None
        )
        policy_name = st.text_input("Policy name", max_chars=120)
        policy_description = st.text_input("Policy description", max_chars=500)
        policy_tags = st.text_input("Policy tags", help="Comma-separated, up to 10 tags.")
        classification_criteria_text = st.text_area(
            "Classification criteria JSON",
            value='[{"metric":"f1","operator":"gte","threshold":0.7}]',
        )
        regression_criteria_text = st.text_area(
            "Regression criteria JSON",
            value="[]",
        )
        create_policy = st.form_submit_button("Save policy version")
    if create_policy:
        try:
            classification_criteria = json.loads(classification_criteria_text)
            regression_criteria = json.loads(regression_criteria_text)
            if not isinstance(classification_criteria, list) or not isinstance(
                regression_criteria, list
            ):
                raise ValueError("Task criteria must each be JSON lists.")
            saved_policy = main_api_request(
                "/ml-experiments/policies",
                {
                    "policy_id": policy_id,
                    "name": policy_name,
                    "description": policy_description,
                    "tags": [tag.strip() for tag in policy_tags.split(",") if tag.strip()],
                    "classification_criteria": classification_criteria,
                    "regression_criteria": regression_criteria,
                },
            )
            st.session_state["ml_saved_evaluation_policy"] = saved_policy
        except (json.JSONDecodeError, ValueError) as exc:
            st.error(str(exc))
        except ApiClientError as exc:
            st.error(f"Policy creation failed: {exc}")
    saved_policy = st.session_state.get("ml_saved_evaluation_policy")
    if isinstance(saved_policy, dict):
        st.success(
            f"Saved {saved_policy.get('name')} version {saved_policy.get('version')} "
            f"({saved_policy.get('policy_id')})."
        )

    if policies:
        st.markdown("#### Evaluate with a saved policy")
        policy_lookup = {
            f"{item['name']} — v{item['version']} ({item['policy_id']})": item for item in policies
        }
        selected_policy_label = st.selectbox(
            "Saved policy version", list(policy_lookup), key="ml_policy_evaluation_choice"
        )
        selected_policy_profile = policy_lookup[selected_policy_label]
        try:
            version_page = main_api_request(
                f"/ml-experiments/policies/{selected_policy_profile['policy_id']}/versions"
                "?limit=100&offset=0"
            )
            policy_versions = version_page.get("items", [])
        except ApiClientError as exc:
            policy_versions = []
            st.info(f"Saved policy versions are unavailable: {exc}")
        version_lookup = {item["version"]: item for item in policy_versions}
        if version_lookup:
            selected_version = st.selectbox(
                "Policy version to apply",
                options=list(version_lookup),
                format_func=lambda value: f"v{value} — {version_lookup[value]['name']}",
                key="ml_policy_version_choice",
            )
        completed_experiments = [
            row["experiment_id"] for row in records if row.get("status") == "COMPLETED"
        ]
        if completed_experiments and version_lookup:
            selected_policy_experiment = st.selectbox(
                "Completed experiment",
                completed_experiments,
                key="ml_policy_experiment_choice",
            )
            if st.button("Evaluate experiment with policy"):
                selected_policy = version_lookup[selected_version]
                try:
                    st.session_state["ml_evaluation_policy_report"] = main_api_request(
                        f"/ml-experiments/policies/{selected_policy['policy_id']}/versions/"
                        f"{selected_policy['version']}/evaluate",
                        {"experiment_id": selected_policy_experiment},
                    )
                except ApiClientError as exc:
                    st.error(f"Policy evaluation failed: {exc}")
        else:
            st.info("A completed experiment is required to run a policy.")
    policy_report = st.session_state.get("ml_evaluation_policy_report")
    if isinstance(policy_report, dict):
        st.metric("Policy evaluation", policy_report.get("status", "INCONCLUSIVE"))
        st.json(policy_report)
        st.download_button(
            "Download policy evaluation JSON",
            json.dumps(policy_report, indent=2, ensure_ascii=False),
            file_name="ml-evaluation-policy-report.json",
            mime="application/json",
        )

    st.subheader("Evaluation policy run history")
    with st.form("ml_policy_run_history_filters"):
        filter_columns = st.columns(3)
        history_policy_id = filter_columns[0].text_input("Filter by policy ID")
        history_policy_version = filter_columns[1].text_input("Filter by policy version")
        history_experiment_id = filter_columns[2].text_input("Filter by experiment ID")
        status_options = ["Any status", "PASSED", "FAILED", "INCONCLUSIVE"]
        history_status = st.selectbox("Filter by evaluation status", status_options)
        date_columns = st.columns(2)
        history_from = date_columns[0].text_input(
            "Created from (UTC)", placeholder="2026-11-20T00:00:00Z"
        )
        history_to = date_columns[1].text_input(
            "Created through (UTC)", placeholder="2026-11-21T00:00:00Z"
        )
        history_offset = st.number_input(
            "History offset", min_value=0, max_value=100_000, value=0, step=20
        )
        load_history = st.form_submit_button("Load evaluation run history")
    if load_history:
        try:
            query = {"limit": 20, "offset": int(history_offset)}
            if history_policy_id.strip():
                query["policy_id"] = history_policy_id.strip()
            if history_policy_version.strip():
                version_number = int(history_policy_version)
                if version_number < 1:
                    raise ValueError("Policy version must be at least 1.")
                query["policy_version"] = version_number
            if history_experiment_id.strip():
                query["experiment_id"] = history_experiment_id.strip()
            if history_status != "Any status":
                query["status"] = history_status
            if history_from.strip():
                query["created_from_utc"] = history_from.strip()
            if history_to.strip():
                query["created_to_utc"] = history_to.strip()
            st.session_state["ml_policy_run_history_query"] = query
        except ValueError as exc:
            st.error(f"Invalid history filter: {exc}")
    history_query = st.session_state.get("ml_policy_run_history_query")
    if history_query:
        try:
            history_page = main_api_request(
                f"/ml-experiments/policy-runs?{urlencode(history_query)}"
            )
            history_items = history_page.get("items", [])
            st.caption(
                f"Showing {len(history_items)} of {history_page.get('total_count', 0)} matching runs."
            )
            if history_items:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Run ID": item.get("run_id"),
                                "Created at (UTC)": item.get("created_at_utc"),
                                "Experiment ID": item.get("experiment_id"),
                                "Policy ID": item.get("policy_id"),
                                "Policy version": item.get("policy_version"),
                                "Status": item.get("status"),
                            }
                            for item in history_items
                        ]
                    ),
                    width="stretch",
                    hide_index=True,
                )
                run_ids = [item["run_id"] for item in history_items]
                selected_run_id = st.selectbox(
                    "Inspect evaluation run", run_ids, key="ml_policy_run_detail_choice"
                )
                run_detail = main_api_request(f"/ml-experiments/policy-runs/{selected_run_id}")
                st.json(run_detail)
                run_report = main_api_request(
                    f"/ml-experiments/policy-runs/{selected_run_id}/report"
                )
                st.download_button(
                    "Download saved evaluation run JSON",
                    json.dumps(run_report, indent=2, ensure_ascii=False),
                    file_name=f"policy-evaluation-run-{selected_run_id}.json",
                    mime="application/json",
                )
                compared_run_ids = st.multiselect(
                    "Select two runs to compare",
                    options=run_ids,
                    max_selections=2,
                    key="ml_policy_run_comparison_selection",
                )
                if st.button("Compare evaluation runs", disabled=len(compared_run_ids) != 2):
                    try:
                        st.session_state["ml_policy_run_comparison_report"] = main_api_request(
                            "/ml-experiments/policy-runs/compare",
                            {
                                "left_run_id": compared_run_ids[0],
                                "right_run_id": compared_run_ids[1],
                            },
                        )
                    except ApiClientError as exc:
                        st.error(f"Evaluation run comparison failed: {exc}")
            else:
                st.info("No policy evaluation runs match the selected filters.")
        except ApiClientError as exc:
            st.error(f"Evaluation run history is unavailable: {exc}")
    run_comparison = st.session_state.get("ml_policy_run_comparison_report")
    if isinstance(run_comparison, dict):
        st.metric("Run comparison compatibility", run_comparison.get("status", "UNKNOWN"))
        st.json(run_comparison)
        st.download_button(
            "Download evaluation run comparison JSON",
            json.dumps(run_comparison, indent=2, ensure_ascii=False),
            file_name="policy-evaluation-run-comparison.json",
            mime="application/json",
        )

    st.subheader("Evaluation audit trail")
    st.caption(
        "Local SHA-256 digests detect inconsistencies in saved synthetic evaluation records. "
        "They do not prove authenticity or prevent privileged database rewrites."
    )
    with st.form("ml_policy_audit_history_filters"):
        audit_columns = st.columns(3)
        audit_policy_id = audit_columns[0].text_input("Audit filter: policy ID")
        audit_policy_version = audit_columns[1].text_input("Audit filter: policy version")
        audit_experiment_id = audit_columns[2].text_input("Audit filter: experiment ID")
        audit_outcome = st.selectbox(
            "Audit filter: outcome",
            ["Any outcome", "PASSED", "FAILED", "INCONCLUSIVE"],
        )
        audit_source = st.text_input("Audit filter: execution source")
        audit_dates = st.columns(2)
        audit_from = audit_dates[0].text_input(
            "Audit created from (UTC)", placeholder="2026-11-20T00:00:00Z"
        )
        audit_to = audit_dates[1].text_input(
            "Audit created through (UTC)", placeholder="2026-11-21T00:00:00Z"
        )
        audit_offset = st.number_input(
            "Audit history offset", min_value=0, max_value=100_000, value=0, step=20
        )
        load_audit = st.form_submit_button("Load evaluation audit history")
    if load_audit:
        try:
            audit_query = {"limit": 20, "offset": int(audit_offset)}
            for name, value in (
                ("policy_id", audit_policy_id),
                ("policy_version", audit_policy_version),
                ("experiment_id", audit_experiment_id),
                ("execution_source", audit_source),
                ("created_from_utc", audit_from),
                ("created_to_utc", audit_to),
            ):
                if value.strip():
                    audit_query[name] = int(value) if name == "policy_version" else value.strip()
            if audit_outcome != "Any outcome":
                audit_query["outcome"] = audit_outcome
            st.session_state["ml_policy_audit_history_query"] = audit_query
            st.session_state.pop("ml_policy_audit_exports", None)
        except ValueError as exc:
            st.error(f"Invalid audit history filter: {exc}")
    audit_query = st.session_state.get("ml_policy_audit_history_query", {"limit": 20, "offset": 0})
    try:
        audit_page = main_api_request(f"/ml-experiments/policy-audit?{urlencode(audit_query)}")
        audit_items = audit_page.get("items", [])
        st.caption(
            f"Showing {len(audit_items)} of {audit_page.get('total_count', 0)} audit events."
        )
        if audit_items:
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Audit ID": item.get("audit_id"),
                            "Run ID": item.get("run_id"),
                            "Timestamp (UTC)": item.get("timestamp_utc"),
                            "Execution source": item.get("execution_source"),
                            "Outcome": item.get("outcome"),
                            "Verification": item.get("verification", {}).get("status"),
                            "Digest": item.get("digest_sha256"),
                        }
                        for item in audit_items
                    ]
                ),
                width="stretch",
                hide_index=True,
            )
            audit_run_ids = [item["run_id"] for item in audit_items]
            selected_audit_run = st.selectbox(
                "Inspect audit event", audit_run_ids, key="ml_policy_audit_detail_choice"
            )
            selected_audit = next(
                item for item in audit_items if item["run_id"] == selected_audit_run
            )
            st.json(selected_audit)
        else:
            st.info("No audit events match the selected filters.")
        export_query = {
            key: value for key, value in audit_query.items() if key not in {"limit", "offset"}
        }
        export_suffix = f"?{urlencode(export_query)}" if export_query else ""
        st.caption("Exports include every record matching these filters, independent of this page.")
        if st.button("Prepare complete filtered audit exports"):
            try:
                json_export = main_api_download(
                    f"/ml-experiments/policy-audit/export.json{export_suffix}"
                )
                csv_export = main_api_download(
                    f"/ml-experiments/policy-audit/export.csv{export_suffix}"
                )
                json_manifest = create_policy_audit_manifest_from_bytes(json_export, "json")
                csv_manifest = create_policy_audit_manifest_from_bytes(csv_export, "csv")
                st.session_state["ml_policy_audit_exports"] = {
                    "json": json_export,
                    "csv": csv_export,
                    "json_manifest": json.dumps(
                        json_manifest, indent=2, ensure_ascii=False, allow_nan=False
                    ).encode("utf-8"),
                    "csv_manifest": json.dumps(
                        csv_manifest, indent=2, ensure_ascii=False, allow_nan=False
                    ).encode("utf-8"),
                }
            except (ApiClientError, ValueError) as exc:
                st.error(f"Audit export could not be prepared: {exc}")
        exports = st.session_state.get("ml_policy_audit_exports")
        if isinstance(exports, dict):
            download_columns = st.columns(2)
            download_columns[0].download_button(
                "Download complete audit JSON",
                data=exports["json"],
                file_name="policy-evaluation-audit.json",
                mime="application/json",
            )
            download_columns[0].download_button(
                "Download JSON export manifest",
                data=exports["json_manifest"],
                file_name="policy-evaluation-audit.json.manifest.json",
                mime="application/json",
            )
            download_columns[1].download_button(
                "Download complete audit CSV",
                data=exports["csv"],
                file_name="policy-evaluation-audit.csv",
                mime="text/csv",
            )
            download_columns[1].download_button(
                "Download CSV export manifest",
                data=exports["csv_manifest"],
                file_name="policy-evaluation-audit.csv.manifest.json",
                mime="application/json",
            )
    except ApiClientError as exc:
        st.info(f"Evaluation audit history is unavailable: {exc}")

    verify_run_id = st.text_input(
        "Verify audit by evaluation run ID",
        key="ml_policy_audit_verify_run_id",
        help="This also detects evaluation runs whose audit event is missing.",
    )
    if st.button("Verify audit record", disabled=not verify_run_id.strip()):
        try:
            st.session_state["ml_policy_audit_verification"] = main_api_request(
                f"/ml-experiments/policy-runs/{verify_run_id.strip()}/audit/verify"
            )
        except ApiClientError as exc:
            st.error(f"Audit verification failed: {exc}")
    audit_verification = st.session_state.get("ml_policy_audit_verification")
    if isinstance(audit_verification, dict):
        status = audit_verification.get("status", "UNVERIFIABLE")
        if status == "VERIFIED":
            st.success(f"Audit record status: {status}")
        elif status == "INVALID":
            st.error(f"Audit record status: {status}")
        else:
            st.warning(f"Audit record status: {status}")
        st.json(audit_verification)


def _render_architecture_diagnostics() -> None:
    """Show sanitized, read-only component diagnostics on the existing About page."""
    st.subheader("Architecture and system diagnostics")
    st.caption("Statuses appear only when a reliable check is available.")
    try:
        report = main_api_request("/architecture/diagnostics")
    except ApiClientError:
        st.info("System diagnostics are unavailable because the main API could not be checked.")
        return

    for component in report.get("components", []):
        label = f"{component.get('name', 'Component')}: {component.get('status', 'unknown')}"
        with st.expander(label):
            st.write(component.get("responsibility", ""))
            st.caption(component.get("message", "Status details are unavailable."))
            if component.get("check_status") == "unavailable":
                st.caption("Status check unavailable; this is not a verified component failure.")
            if component.get("stores"):
                for store_name, store in component["stores"].items():
                    st.write(
                        f"{store_name.replace('_', ' ').title()}: {store.get('status', 'unknown')}"
                    )
                    st.caption(store.get("message", "Status details are unavailable."))


def _render_operational_observability() -> None:
    """Present bounded service metrics without reading or persisting request data."""
    st.subheader("Operational summary")
    try:
        report = main_api_request("/observability/diagnostics")
    except ApiClientError:
        st.info(
            "Operational diagnostics are unavailable because the main API could not be checked."
        )
        return

    services = report.get("services", {})
    columns = st.columns(2)
    for column, service_id, label in zip(
        columns, ("main_api", "assistant_api"), ("Main API", "Assistant API")
    ):
        service = services.get(service_id, {})
        availability = service.get("availability", "unknown")
        readiness = service.get("readiness", "unknown")
        metrics = service.get("metrics") or {}
        with column:
            st.caption(f"{label}: {availability} · readiness: {readiness}")
            if availability == "available":
                st.metric("Requests since process start", metrics.get("requests_total", 0))
                st.caption(f"HTTP errors: {metrics.get('errors_total', 0)}")
            else:
                st.warning(service.get("message", "Service status could not be verified."))


def _render_model_artifact_inventory() -> None:
    """Show sanitized status and actionable reasons for persisted synthetic models."""
    st.subheader("ML artifact inventory")
    try:
        report = main_api_request("/model-artifacts/inventory")
    except ApiClientError:
        st.info(
            "Model artifact inventory is unavailable because the main API could not be checked."
        )
        return

    status = report.get("status", "INCOMPLETE")
    message = {
        "READY": "Model files and recorded compatibility checks are ready.",
        "MISSING": "A required model artifact is missing.",
        "INCOMPLETE": "Artifact metadata or evaluation evidence is incomplete or stale.",
        "RETRAINING_REQUIRED": "Recorded data or integrity fingerprints conflict; review the model lineage before use.",
    }.get(status, "Artifact status could not be verified.")
    if status == "READY":
        st.success(message)
    else:
        st.warning(f"{status}: {message}")
    if status != "READY" and report.get("next_action"):
        st.info(report["next_action"])
    st.caption("Read-only inventory · synthetic ML assets only · no automatic retraining.")

    for artifact in report.get("artifacts", []):
        name = artifact.get("artifact_name", artifact.get("role", "Model artifact"))
        artifact_status = artifact.get("status", "INCOMPLETE")
        with st.expander(f"{name} · {artifact_status}"):
            st.write(artifact.get("message", "Artifact details are unavailable."))
            if artifact.get("next_action"):
                st.caption(f"Next step: {artifact['next_action']}")
            metadata = artifact.get("training_metadata", {})
            if metadata:
                st.caption(
                    f"Model version: {metadata.get('project_version', 'Unknown')} · "
                    f"Estimator: {metadata.get('selected_model', 'Unknown')} · "
                    f"Dataset: {metadata.get('dataset_version', 'Unknown')}"
                )
                for field in ("train_period", "validation_period", "test_period"):
                    if metadata.get(field):
                        st.write(f"{field.replace('_', ' ').title()}: {metadata[field]}")
                for field in ("validation_metrics", "test_metrics"):
                    if metadata.get(field):
                        st.write(f"{field.replace('_', ' ').title()}: {metadata[field]}")
            fingerprints = artifact.get("fingerprints", {})
            digest = fingerprints.get("sha256")
            if digest:
                st.caption(f"Current SHA-256: {digest}")
            if fingerprints.get("metadata_match") is False:
                st.error("Current artifact bytes do not match their recorded metadata fingerprint.")

    evaluation = report.get("evaluation", {})
    if evaluation:
        st.caption(
            f"Evaluation metadata: {evaluation.get('status', 'INCOMPLETE')} · "
            f"{evaluation.get('message', 'Status unavailable.') }"
        )
        if evaluation.get("next_action"):
            st.caption(f"Evaluation next step: {evaluation['next_action']}")
    st.caption(report.get("disclaimer", "Model evaluation information is synthetic."))


def _render_model_run_comparison() -> None:
    """Show persisted candidate evaluation comparisons without fitting models."""
    st.subheader("Saved model run comparison")
    try:
        report = main_api_request("/model-runs/comparison")
    except ApiClientError:
        st.info(
            "Saved model comparisons are unavailable because the main API could not be checked."
        )
        return

    for task in report.get("tasks", []):
        role = task.get("role", "model")
        status = task.get("status", "PARTIAL")
        st.markdown(f"**{role.title()} · {status}**")
        if status == "UNAVAILABLE":
            st.info(task.get("message", "Saved comparison is unavailable."))
            continue
        if task.get("reasons"):
            for reason in task["reasons"]:
                st.caption(reason)
        rows = []
        for run in task.get("runs", []):
            row = {
                "Candidate": run.get("model"),
                "Selected": run.get("selected", False),
                "Model version": run.get("model_version") or "Unavailable",
                "Training time": run.get("training_timestamp") or "Unavailable",
                "Evaluation time": run.get("evaluation_timestamp") or "Not recorded",
                "Dataset fingerprint": run.get("dataset_fingerprint") or "Unavailable",
                "Artifact fingerprint": run.get("artifact_fingerprint") or "Not persisted",
            }
            metrics = run.get("metrics", {})
            deltas = run.get("metric_deltas_vs_selected") or {}
            for metric, value in metrics.items():
                row[metric] = value
                if metric in deltas and not run.get("selected"):
                    row[f"Δ {metric}"] = deltas[metric]
            rows.append(row)
        if rows:
            st.dataframe(
                pd.DataFrame(rows),
                hide_index=True,
                width="stretch",
                alt=f"Persisted {role} candidate evaluation metrics and differences from the selected model.",
            )
        windows = task.get("evaluation_windows")
        if windows:
            st.caption(f"Shared evaluation windows: {windows}")
    st.caption(
        "Synthetic evaluation only. Deltas compare candidates within the same task and saved split; "
        "only the selected candidate has a persisted artifact fingerprint."
    )


def _render_real_connectivity() -> None:
    """Render verified official snapshots separately from the synthetic product."""
    _section_header(
        "Official connectivity data",
        "REAL DATA · MinTIC reported fixed internet access records for Tunja municipality.",
    )
    st.warning(
        "These records describe reported subscriptions and speed bands. They do not measure "
        "network traffic, availability, congestion, or saturation. Geographic detail is municipal; "
        "no neighborhood estimates are created."
    )
    refresh_future = st.session_state.get(OFFICIAL_CONNECTIVITY_REFRESH_FUTURE_KEY)
    if st.button(
        "Refresh official MinTIC data",
        key="refresh_official_connectivity",
        disabled=refresh_future is not None,
    ):
        st.session_state[
            OFFICIAL_CONNECTIVITY_REFRESH_FUTURE_KEY
        ] = _official_connectivity_refresh_executor().submit(
            _refresh_official_connectivity_in_background
        )
    refresh_result = st.session_state.get(OFFICIAL_CONNECTIVITY_REFRESH_RESULT_KEY)
    if refresh_result:
        if refresh_result["status"] == "failed":
            st.warning("Refresh failed; showing the most recent valid local snapshot.")
        elif refresh_result["unchanged_source"]:
            st.success(
                "The official source has not changed; using the existing validated snapshot."
            )
        else:
            st.success("Official snapshot retrieved and validated.")
        st.session_state[OFFICIAL_CONNECTIVITY_REFRESH_RESULT_KEY] = None
    _render_official_connectivity_refresh_progress()
    _render_official_refresh_history()
    try:
        snapshot = load_snapshot(include_source_records=True)
    except Exception as exc:
        snapshot = None
        st.error(f"Local official-data cache could not be read ({type(exc).__name__}).")
    if not snapshot:
        st.info(
            "No valid official snapshot is stored locally yet. Use Refresh official MinTIC data "
            "when the source is reachable. The synthetic dashboard remains available separately."
        )
        st.markdown(
            "[Open the official MinTIC dataset](https://www.datos.gov.co/Ciencia-Tecnolog-a-e-Innovaci-n/Accesos-Fijos-a-Internet-por-Proveedor-Departament/hwrp-3su3)"
        )
        return
    batch = snapshot.get("batch") or {}
    export_bundle = build_export_bundle(snapshot)
    analysis = export_bundle["analysis"]
    if snapshot.get("stale", False):
        st.warning(
            "This cached snapshot is at least 30 days old; it is not live data. Refresh to check for source updates."
        )
    if snapshot.get("refresh_error"):
        st.warning("The latest refresh failed; the most recent valid snapshot is shown.")
    st.caption(
        f"Reporting periods: {', '.join(export_bundle['coverage']['reporting_periods']) or 'unavailable'} · "
        f"Retrieved: {batch.get('retrieved_at_utc') or 'unavailable'} · "
        f"Source updated: {batch.get('source_updated_at_utc') or 'not supplied'} · "
        f"SHA-256: {batch.get('content_sha256') or 'unavailable'}"
    )
    retrieved_date = str(batch.get("retrieved_at_utc") or "undated")[:10]
    with st.expander("Export official connectivity data"):
        st.caption(
            f"{export_bundle['snapshot_status'].replace('_', ' ').title()} · "
            f"{export_bundle['record_count']:,} records in the local snapshot · "
            f"{len(export_bundle['coverage']['reporting_periods'])} reporting periods. "
            "Exports are official real-data records and analysis; they are separate from synthetic model data."
        )
        csv_column, json_column = st.columns(2)
        csv_column.download_button(
            "Download validated records (CSV)",
            data=build_connectivity_csv(snapshot),
            file_name=f"mintic-tunja-connectivity-{retrieved_date}.csv",
            mime="text/csv",
            key="download_official_connectivity_csv",
        )
        json_column.download_button(
            "Download analysis and provenance (JSON)",
            data=build_connectivity_json(snapshot),
            file_name=f"mintic-tunja-connectivity-{retrieved_date}.json",
            mime="application/json",
            key="download_official_connectivity_json",
        )
        st.caption(
            "CSV includes a metadata row, each original source record as JSON, and separate processed fields. "
            "JSON separates raw records, normalized records, and aggregate analysis. Source bandwidth values "
            "are kept in Mbps; municipality codes and quarter labels are normalized."
        )
    _render_official_data_quality(snapshot)
    _render_tunja_period_comparison(snapshot.get("records") or [])
    _render_provider_concentration(snapshot)
    if export_bundle["record_count"] == 0:
        st.info(
            "The local snapshot contains no validated records. The downloads include source metadata and empty analysis."
        )
        return
    if analysis["analysis_status"] != "available":
        st.info(
            "Aggregate analysis is unavailable because this local snapshot has incomplete normalized fields. "
            "The export preserves available source records and provenance for inspection."
        )
        return
    st.metric(
        f"Reported accesses · {analysis['latest_reporting_period'] or 'no period'}",
        f"{analysis['latest_period_reported_access_total']:,}",
    )
    st.caption(
        "Municipality of Tunja · DIVIPOLA 15001 · grouped source rows: "
        f"{analysis['observation_count']:,}"
    )
    left, right = st.columns(2)
    if analysis["latest_period_provider_accesses"]:
        left.plotly_chart(
            px.bar(
                pd.DataFrame(analysis["latest_period_provider_accesses"]),
                x="name",
                y="reported_accesses",
                title=f"Reported accesses by provider · {analysis['latest_reporting_period']}",
            ),
            width="stretch",
            alt="Reported fixed-access counts by provider for the latest municipality reporting quarter.",
        )
    if analysis["latest_period_technology_accesses"]:
        right.plotly_chart(
            px.bar(
                pd.DataFrame(analysis["latest_period_technology_accesses"]),
                x="name",
                y="reported_accesses",
                title=f"Reported accesses by technology · {analysis['latest_reporting_period']}",
            ),
            width="stretch",
            alt="Reported fixed-access counts by technology for the latest municipality reporting quarter.",
        )
    period = pd.DataFrame(analysis["quarterly_accesses"])
    if not period.empty:
        st.plotly_chart(
            px.line(
                period,
                x="period",
                y="reported_accesses",
                markers=True,
                title="Reported accesses by quarter",
            ),
            width="stretch",
            alt="MinTIC reported fixed-access totals across quarterly periods for Tunja municipality.",
        )
    with st.expander("Bandwidth bands (reported source values)"):
        left, right = st.columns(2)
        left.dataframe(
            pd.DataFrame(analysis["latest_period_downstream_values"]),
            hide_index=True,
            width="stretch",
            alt="Reported downstream speed values and access counts for the latest quarter.",
        )
        right.dataframe(
            pd.DataFrame(analysis["latest_period_upstream_values"]),
            hide_index=True,
            width="stretch",
            alt="Reported upstream speed values and access counts for the latest quarter.",
        )
    st.markdown(
        "Source: [MinTIC / Datos Abiertos](https://www.datos.gov.co/Ciencia-Tecnolog-a-e-Innovaci-n/Accesos-Fijos-a-Internet-por-Proveedor-Departament/hwrp-3su3) · "
        "Dataset `hwrp-3su3`. Municipal quarterly records. Access and rate-band distributions are not evidence of congestion or service saturation."
    )
    with st.expander("Aggregation details"):
        st.caption(
            "Sum across repeated quarterly rows (not unique subscribers): "
            f"{analysis['sum_of_reported_access_counts_across_quarterly_rows']:,}. "
            "The provider and technology charts use the latest reporting quarter."
        )
        st.caption("Rejected source row counts by reason:")
        st.json(json.loads(batch["error_summary"]))


def main() -> None:
    st.set_page_config(page_title=PROJECT_NAME, page_icon="📶", layout="wide")
    pages = [
        st.Page(
            lambda: _render_page("Overview", "Overview"),
            title="Overview",
            icon="🏠",
            url_path="overview",
            default=True,
        ),
        st.Page(
            lambda: _render_page("Scenario Prediction", "Scenario"),
            title="Live Scenario",
            icon="📍",
            url_path="scenario",
        ),
        st.Page(
            lambda: _render_page("Demand Explorer", "Demand"),
            title="Demand Explorer",
            icon="📊",
            url_path="demand",
        ),
        st.Page(
            lambda: _render_page("Geospatial Intelligence", "Geography"),
            title="Geospatial Intelligence",
            icon="🗺️",
            url_path="geography",
        ),
        st.Page(
            lambda: _render_page("Scenario Workbench", "WhatIf"),
            title="Scenario Workbench",
            icon="🧪",
            url_path="workbench",
        ),
        st.Page(
            lambda: _render_page("Network Analysis", "Network"),
            title="Network Analysis",
            icon="📡",
            url_path="network",
        ),
        st.Page(
            lambda: _render_page("Model Performance", "Performance"),
            title="Model Performance",
            icon="📈",
            url_path="performance",
        ),
        st.Page(
            lambda: _render_page("AI Assistant", "Assistant"),
            title="AI Assistant",
            icon="💬",
            url_path="assistant",
        ),
        st.Page(
            lambda: _render_page("Advanced Prediction", "Advanced"),
            title="Advanced Prediction",
            icon="🧰",
            url_path="advanced",
        ),
        st.Page(lambda: _render_page("About", "About"), title="About", icon="ℹ️", url_path="about"),
        st.Page(
            lambda: _render_page("Experiment History", "Experiments"),
            title="Experiment History",
            icon="🧪",
            url_path="experiments",
        ),
        st.Page(
            lambda: _render_page("Experiment Orchestration", "MLExperiments"),
            title="Experiment Orchestration",
            icon="🧬",
            url_path="ml-experiments",
        ),
        st.Page(
            lambda: _render_page("Real Connectivity Intelligence", "RealConnectivity"),
            title="Real Connectivity Intelligence",
            icon="🌐",
            url_path="real-connectivity",
        ),
    ]
    DASHBOARD_PAGE_OBJECTS.clear()
    DASHBOARD_PAGE_OBJECTS.update({page.title: page for page in pages})
    navigation = st.navigation(pages, position="sidebar")
    st.sidebar.caption(f"v{PROJECT_VERSION} · synthetic models + optional official data")
    try:
        navigation.run()
    except DatasetNotFoundError as exc:
        st.error(str(exc))


if __name__ == "__main__":
    main()
