"""Metadata-only history for offline audit export checks."""

from __future__ import annotations

import csv
import io
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from wifi_tunja_smart_predictor.experiments.ml_policy_export import (
    build_policy_audit_export,
    render_policy_audit_csv,
)
from wifi_tunja_smart_predictor.experiments.ml_policy_export_history import (
    SUMMARY_CSV_FIELDS,
    VerificationHistoryError,
    build_verification_history_record,
    check_verification_history_integrity,
    compare_snapshot_diagnostics_reports,
    compare_verification_history_summary_snapshots,
    create_verification_history_summary_snapshot,
    diagnose_verification_history_summary_snapshots,
    inspect_verification_history,
    inspect_verification_history_summary_snapshot,
    list_verification_history,
    list_verification_history_summary_snapshots,
    render_history_csv,
    render_history_json,
    render_snapshot_comparison_csv,
    render_snapshot_comparison_markdown,
    render_snapshot_diagnostics_csv,
    save_verification_history,
    summarize_verification_history,
)
from wifi_tunja_smart_predictor.experiments.ml_policy_export_manifest import (
    create_policy_audit_manifest,
    verify_policy_audit_export_files,
)


def _write_pair(tmp_path: Path, export_format: str = "json"):
    exported = build_policy_audit_export(
        [
            {
                "audit_id": "audit-1",
                "run_id": "run-1",
                "timestamp_utc": "2026-11-24T10:00:00+00:00",
                "execution_source": "api",
                "outcome": "PASSED",
                "digest_sha256": "a" * 64,
                "event": {
                    "run_id": "run-1",
                    "experiment_id": "experiment-1",
                    "policy_id": "policy-1",
                    "policy_version": 1,
                    "provenance": {
                        "project_version": "0.8.19",
                        "task": "classification",
                        "dataset_kind": "synthetic",
                        "dataset_fingerprint_algorithm": "sha256",
                        "dataset_fingerprint": "b" * 64,
                        "evaluation_split": "validation",
                        "evaluation_window": {"start": "2026-01-01", "end": "2026-01-31"},
                    },
                },
                "verification": {"status": "VERIFIED", "reasons": []},
            }
        ],
        {},
        generated_at_utc="2026-11-24T10:00:00+00:00",
    )
    export_path = tmp_path / f"audit.{export_format}"
    if export_format == "json":
        export_path.write_text(json.dumps(exported), encoding="utf-8")
    else:
        export_path.write_text(render_policy_audit_csv(exported), encoding="utf-8")
    manifest = create_policy_audit_manifest(
        export_format, exported, generated_at_utc="2026-11-24T10:05:00+00:00"
    )
    manifest_path = tmp_path / f"audit.{export_format}.manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return export_path, manifest_path, manifest


def _record(tmp_path: Path, result: str, timestamp: str):
    export_path, manifest_path, manifest = _write_pair(tmp_path)
    if result == "INVALID":
        export_path.write_text(export_path.read_text(encoding="utf-8").replace("PASSED", "FAILED"))
    elif result == "UNSUPPORTED":
        manifest["manifest_schema_version"] = "future"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    outcome = verify_policy_audit_export_files(export_path, manifest_path)
    return build_verification_history_record(
        export_path,
        manifest_path,
        outcome,
        timestamp_utc=timestamp,
    )


@pytest.mark.parametrize("result", ["VALID", "INVALID", "UNSUPPORTED"])
def test_saving_verification_is_opt_in_and_metadata_only(tmp_path, result):
    record = _record(tmp_path, result, "2026-11-24T10:00:00+00:00")
    store = tmp_path / "history.sqlite"
    assert not store.exists()
    save_verification_history(store, record)
    report = list_verification_history(store)
    assert report["pagination"]["total"] == 1
    assert report["records"][0] == record
    serialized = render_history_json(report)
    assert result in serialized
    assert "audit-1" not in serialized
    assert "experiment-1" not in serialized
    assert "verification_reasons" not in serialized
    assert "request_body" not in serialized


def test_history_lists_filters_stably_and_supports_pagination(tmp_path):
    store = tmp_path / "history.sqlite"
    records = [
        _record(tmp_path, "VALID", "2026-11-24T10:00:00+00:00"),
        _record(tmp_path, "INVALID", "2026-11-24T11:00:00+00:00"),
        _record(tmp_path, "VALID", "2026-11-24T12:00:00+00:00"),
    ]
    for record in records:
        save_verification_history(store, record)
    first = list_verification_history(store, result="VALID", limit=1, offset=0)
    second = list_verification_history(store, result="VALID", limit=1, offset=1)
    assert first["pagination"]["total"] == 2
    assert first["records"][0]["timestamp_utc"] > second["records"][0]["timestamp_utc"]
    filtered = list_verification_history(
        store,
        from_utc="2026-11-24T10:30:00Z",
        to_utc="2026-11-24T11:30:00Z",
    )
    assert [row["result"] for row in filtered["records"]] == ["INVALID"]
    assert render_history_json(filtered) == render_history_json(filtered)
    detail = inspect_verification_history(store, records[0]["verification_id"])
    assert detail["record"] == records[0]


def test_summary_aggregates_result_format_missing_metadata_and_date_range(tmp_path):
    store = tmp_path / "history.sqlite"
    records = [
        _record(tmp_path, "VALID", "2026-11-24T10:00:00+00:00"),
        _record(tmp_path, "INVALID", "2026-11-24T11:00:00+00:00"),
        _record(tmp_path, "UNSUPPORTED", "2026-11-24T12:00:00+00:00"),
    ]
    records[1]["export_format"] = "csv"
    records[2]["export_format"] = None
    for record in records:
        save_verification_history(store, record)
    stored_bytes = store.read_bytes()
    report = summarize_verification_history(store)
    assert store.read_bytes() == stored_bytes
    assert report["total_records"] == 3
    assert report["result_counts"] == {"INVALID": 1, "UNSUPPORTED": 1, "VALID": 1}
    assert report["format_counts"] == {"csv": 1, "json": 1}
    assert report["missing_format_count"] == 1
    assert report["date_range_utc"] == {
        "from": "2026-11-24T10:00:00+00:00",
        "to": "2026-11-24T12:00:00+00:00",
    }
    valid_only = summarize_verification_history(store, result="VALID")
    assert valid_only["total_records"] == 1
    assert valid_only["result_counts"] == {"INVALID": 0, "UNSUPPORTED": 0, "VALID": 1}
    date_only = summarize_verification_history(
        store,
        from_utc="2026-11-24T10:30:00Z",
        to_utc="2026-11-24T11:30:00Z",
    )
    assert date_only["result_counts"]["INVALID"] == 1
    serialized = render_history_json(report)
    assert serialized == render_history_json(report)
    assert "audit-1" not in serialized
    assert "experiment-1" not in serialized
    assert "verification_reasons" not in serialized


def test_summary_of_empty_history_and_no_matching_rows(tmp_path):
    store = tmp_path / "history.sqlite"
    save_verification_history(store, _record(tmp_path, "VALID", "2026-11-24T10:00:00+00:00"))
    with sqlite3.connect(store) as connection:
        connection.execute("DELETE FROM verification_history")
    empty = summarize_verification_history(store)
    assert empty["total_records"] == 0
    assert empty["result_counts"] == {"INVALID": 0, "UNSUPPORTED": 0, "VALID": 0}
    assert empty["format_counts"] == {}
    assert empty["missing_format_count"] == 0
    assert empty["date_range_utc"] is None
    csv_rows = list(csv.DictReader(io.StringIO(render_history_csv(empty), newline="")))
    assert [row["row_type"] for row in csv_rows] == ["summary", "result", "result", "result"]
    assert csv_rows[0]["date_range_from_utc"] == ""
    assert csv_rows[0]["missing_format_count"] == "0"


def test_integrity_check_is_consistent_read_only_filtered_and_deterministic(tmp_path):
    store = tmp_path / "history.sqlite"
    records = [
        _record(tmp_path, "VALID", "2026-11-24T10:00:00+00:00"),
        _record(tmp_path, "INVALID", "2026-11-24T11:00:00+00:00"),
    ]
    for record in records:
        save_verification_history(store, record)
    before = store.read_bytes()
    filters = {
        "result": "VALID",
        "from_utc": "2026-11-24T09:00:00Z",
        "to_utc": "2026-11-24T10:30:00Z",
    }
    report = check_verification_history_integrity(store, **filters)
    assert report["status"] == "CONSISTENT"
    assert report["records_checked"] == 1
    assert report["summary"]["result_counts"]["VALID"] == 1
    assert report["recomputed_summary"] == report["summary"]
    assert report["filters"]["result"] == "VALID"
    assert render_history_json(report) == render_history_json(
        check_verification_history_integrity(store, **filters)
    )
    assert store.read_bytes() == before
    encoded = render_history_json(report)
    assert "audit-1" not in encoded
    assert "experiment-1" not in encoded
    assert "verification_reasons" not in encoded


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("total_records", 99),
        ("result_counts", {"VALID": 0, "INVALID": 1, "UNSUPPORTED": 0}),
        ("format_counts", {"csv": 99}),
        (
            "date_range_utc",
            {"from": "2000-01-01T00:00:00+00:00", "to": "2000-01-01T00:00:00+00:00"},
        ),
    ],
)
def test_integrity_check_detects_mismatched_aggregates_and_boundaries(
    tmp_path, monkeypatch, field, replacement
):
    import wifi_tunja_smart_predictor.experiments.ml_policy_export_history as history

    store = tmp_path / "history.sqlite"
    save_verification_history(store, _record(tmp_path, "VALID", "2026-11-24T10:00:00+00:00"))
    original = history.summarize_verification_history

    def corrupted_summary(*args, **kwargs):
        summary = original(*args, **kwargs)
        summary[field] = replacement
        return summary

    monkeypatch.setattr(history, "summarize_verification_history", corrupted_summary)
    report = history.check_verification_history_integrity(store)
    assert report["status"] == "INCONSISTENT"
    assert any(finding["field"] == field for finding in report["findings"])


def test_integrity_check_is_indeterminate_for_unavailable_or_incomplete_evidence(tmp_path):
    missing = check_verification_history_integrity(tmp_path / "missing.sqlite")
    assert missing["status"] == "INDETERMINATE"
    assert missing["findings"][0]["code"] == "HISTORY_UNAVAILABLE"
    corrupted_store = tmp_path / "corrupted.sqlite"
    corrupted_store.write_bytes(b"not a sqlite database")
    corrupted = check_verification_history_integrity(corrupted_store)
    assert corrupted["status"] == "INDETERMINATE"
    assert corrupted["findings"][0]["code"] == "HISTORY_UNAVAILABLE"

    store = tmp_path / "incomplete.sqlite"
    save_verification_history(store, _record(tmp_path, "VALID", "2026-11-24T10:00:00+00:00"))
    with sqlite3.connect(store) as connection:
        connection.execute("UPDATE verification_history SET timestamp_utc = 'not-a-timestamp'")
    report = check_verification_history_integrity(store)
    assert report["status"] == "INDETERMINATE"
    assert report["findings"][0]["code"] == "INSUFFICIENT_METADATA"
    assert "timestamp_utc" in report["findings"][0]["fields"]


def test_empty_history_integrity_is_consistent(tmp_path):
    store = tmp_path / "history.sqlite"
    save_verification_history(store, _record(tmp_path, "VALID", "2026-11-24T10:00:00+00:00"))
    with sqlite3.connect(store) as connection:
        connection.execute("DELETE FROM verification_history")
    report = check_verification_history_integrity(store)
    assert report["status"] == "CONSISTENT"
    assert report["records_checked"] == 0
    assert report["summary"]["date_range_utc"] is None


def test_csv_summary_has_stable_columns_rows_and_no_evidence_contents(tmp_path):
    store = tmp_path / "history.sqlite"
    records = [
        _record(tmp_path, "VALID", "2026-11-24T10:00:00+00:00"),
        _record(tmp_path, "INVALID", "2026-11-24T11:00:00+00:00"),
        _record(tmp_path, "UNSUPPORTED", "2026-11-24T12:00:00+00:00"),
    ]
    records[1]["export_format"] = "csv"
    records[2]["export_format"] = None
    for record in records:
        save_verification_history(store, record)
    report = summarize_verification_history(store)
    first = render_history_csv(report)
    assert first == render_history_csv(report)
    assert "\r" not in first
    assert "audit-1" not in first
    assert "experiment-1" not in first
    assert "verification_reasons" not in first
    assert "audit_id" not in first
    assert "request_body" not in first
    reader = csv.DictReader(io.StringIO(first, newline=""))
    assert tuple(reader.fieldnames or ()) == SUMMARY_CSV_FIELDS
    rows = list(reader)
    assert [row["row_type"] for row in rows] == [
        "summary",
        "result",
        "result",
        "result",
        "format",
        "format",
    ]
    assert [row["result"] for row in rows[1:4]] == ["VALID", "INVALID", "UNSUPPORTED"]
    assert [row["export_format"] for row in rows[4:]] == ["csv", "json"]
    assert rows[0]["total_records"] == str(report["total_records"])
    assert rows[0]["date_range_from_utc"] == report["date_range_utc"]["from"]


def test_history_reports_missing_corrupted_and_unsupported_stores(tmp_path):
    missing = tmp_path / "missing.sqlite"
    with pytest.raises(VerificationHistoryError, match="does not exist"):
        list_verification_history(missing)
    corrupted = tmp_path / "corrupted.sqlite"
    corrupted.write_bytes(b"not a database")
    with pytest.raises(VerificationHistoryError, match="Cannot open|corrupted"):
        list_verification_history(corrupted)
    with pytest.raises(VerificationHistoryError, match="Cannot open|corrupted"):
        summarize_verification_history(corrupted)
    unsupported = tmp_path / "unsupported.sqlite"
    with sqlite3.connect(unsupported) as connection:
        connection.execute("PRAGMA user_version = 99")
        connection.execute("CREATE TABLE retained(value TEXT)")
    with pytest.raises(VerificationHistoryError, match="Unsupported"):
        save_verification_history(
            unsupported,
            _record(tmp_path, "VALID", "2026-11-24T10:00:00+00:00"),
        )
    with sqlite3.connect(unsupported) as connection:
        assert connection.execute("SELECT count(*) FROM retained").fetchone()[0] == 0


def test_history_rejects_bad_filters_and_missing_inspection_ids(tmp_path):
    store = tmp_path / "history.sqlite"
    save_verification_history(store, _record(tmp_path, "VALID", "2026-11-24T10:00:00+00:00"))
    with pytest.raises(VerificationHistoryError, match="result filter"):
        list_verification_history(store, result="UNKNOWN")
    with pytest.raises(VerificationHistoryError, match="from_utc"):
        list_verification_history(
            store,
            from_utc="2026-11-25T00:00:00Z",
            to_utc="2026-11-24T00:00:00Z",
        )
    with pytest.raises(VerificationHistoryError, match="not found"):
        inspect_verification_history(store, "absent")


def test_cli_saves_lists_inspects_and_reports_history_errors(tmp_path):
    script = Path(__file__).resolve().parents[1] / "scripts" / "verify_audit_export.py"
    export, manifest, _ = _write_pair(tmp_path, "json")
    store = tmp_path / "verification-history.sqlite"
    saved = subprocess.run(
        [sys.executable, str(script), str(export), str(manifest), "--save-history", str(store)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert saved.returncode == 0
    assert "VALID:" in saved.stdout
    verification_id = saved.stdout.split("Saved verification ID: ", 1)[1].strip()
    export.write_text(export.read_text(encoding="utf-8").replace("PASSED", "FAILED"))
    invalid_saved = subprocess.run(
        [sys.executable, str(script), str(export), str(manifest), "--save-history", str(store)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert invalid_saved.returncode == 1
    assert "Saved verification ID:" in invalid_saved.stdout
    listed = subprocess.run(
        [sys.executable, str(script), "history", "list", "--store", str(store)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert listed.returncode == 0
    listed_records = json.loads(listed.stdout)["records"]
    assert any(row["verification_id"] == verification_id for row in listed_records)
    assert any(row["result"] == "INVALID" for row in listed_records)
    summary = subprocess.run(
        [sys.executable, str(script), "history", "summary", "--store", str(store)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert summary.returncode == 0
    assert json.loads(summary.stdout)["total_records"] == 2
    checked = subprocess.run(
        [sys.executable, str(script), "history", "check", "--store", str(store)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert checked.returncode == 0
    assert json.loads(checked.stdout)["status"] == "CONSISTENT"
    csv_output = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "summary",
            "--store",
            str(store),
            "--result",
            "VALID",
            "--from-utc",
            "2000-01-01T00:00:00Z",
            "--to-utc",
            "2099-12-31T23:59:59Z",
            "--format",
            "csv",
        ],
        capture_output=True,
        text=False,
        check=False,
    )
    assert csv_output.returncode == 0
    assert b"\r" not in csv_output.stdout
    csv_text = csv_output.stdout.decode("utf-8")
    parsed_csv = list(csv.DictReader(io.StringIO(csv_text, newline="")))
    assert parsed_csv[0]["total_records"] == "1"
    assert parsed_csv[0]["filter_result"] == "VALID"
    assert [row["result_count"] for row in parsed_csv[1:4]] == ["1", "0", "0"]
    filtered_json = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "summary",
            "--store",
            str(store),
            "--result",
            "VALID",
            "--from-utc",
            "2000-01-01T00:00:00Z",
            "--to-utc",
            "2099-12-31T23:59:59Z",
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    filtered_json_report = json.loads(filtered_json.stdout)
    assert parsed_csv[0]["total_records"] == str(filtered_json_report["total_records"])
    assert {
        row["result"]: int(row["result_count"]) for row in parsed_csv[1:4]
    } == filtered_json_report["result_counts"]
    repeated_csv = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "summary",
            "--store",
            str(store),
            "--result",
            "VALID",
            "--from-utc",
            "2000-01-01T00:00:00Z",
            "--to-utc",
            "2099-12-31T23:59:59Z",
            "--format",
            "csv",
        ],
        capture_output=True,
        text=False,
        check=False,
    )
    assert repeated_csv.stdout == csv_output.stdout
    output_path = tmp_path / "summary.csv"
    file_output = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "summary",
            "--store",
            str(store),
            "--format",
            "csv",
            "--output",
            str(output_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert file_output.returncode == 0
    assert "Summary written to:" in file_output.stdout
    assert output_path.read_bytes() == render_history_csv(
        summarize_verification_history(store)
    ).encode("utf-8")
    invalid_format = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "summary",
            "--store",
            str(store),
            "--format",
            "xml",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert invalid_format.returncode == 2
    output_error = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "summary",
            "--store",
            str(store),
            "--output",
            str(tmp_path / "absent" / "summary.csv"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert output_error.returncode == 3
    assert "History output error:" in output_error.stderr
    shown = subprocess.run(
        [sys.executable, str(script), "history", "show", verification_id, "--store", str(store)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert shown.returncode == 0
    assert json.loads(shown.stdout)["record"]["result"] == "VALID"
    failed = subprocess.run(
        [sys.executable, str(script), "history", "list", "--store", str(tmp_path / "missing")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert failed.returncode == 3
    assert "History error:" in failed.stderr
    unavailable = subprocess.run(
        [sys.executable, str(script), "history", "check", "--store", str(tmp_path / "missing")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert unavailable.returncode == 2
    assert json.loads(unavailable.stdout)["status"] == "INDETERMINATE"


def test_integrity_cli_returns_nonzero_for_inconsistent_results(monkeypatch, capsys, tmp_path):
    import wifi_tunja_smart_predictor.experiments.ml_policy_export_history as history

    monkeypatch.setattr(
        history,
        "check_verification_history_integrity",
        lambda *_args, **_kwargs: {
            "integrity_report_schema_version": "1.0",
            "status": "INCONSISTENT",
            "findings": [{"code": "TOTAL_RECORDS_MISMATCH"}],
        },
    )
    result = history.history_cli_main(["check", "--store", str(tmp_path / "history.sqlite")])
    assert result == 1
    assert json.loads(capsys.readouterr().out)["status"] == "INCONSISTENT"


def test_summary_snapshot_lifecycle_and_compatible_comparison(tmp_path):
    import wifi_tunja_smart_predictor.experiments.ml_policy_export_history as history

    store = tmp_path / "history.sqlite"
    for result, hour in (("VALID", "10"), ("INVALID", "11")):
        save_verification_history(
            store,
            {
                "verification_id": f"id-{hour}",
                "timestamp_utc": f"2026-11-24T{hour}:00:00+00:00",
                "export_filename": "safe.json",
                "export_format": "json",
                "manifest_schema_version": "1.0",
                "record_count": 2,
                "digest_sha256": "a" * 64,
                "result": result,
            },
        )
    before_bytes = store.read_bytes()
    first = create_verification_history_summary_snapshot(
        store,
        from_utc="2026-01-01T00:00:00Z",
        to_utc="2026-12-31T23:59:59Z",
        created_at_utc="2026-11-25T00:00:00-05:00",
    )
    assert first["created_at_utc"] == "2026-11-25T05:00:00+00:00"
    assert len(first["digest_sha256"]) == 64
    assert "safe.json" not in json.dumps(first)
    assert (
        history._snapshot_digest(
            {
                key: first[key]
                for key in ("snapshot_id", "created_at_utc", "schema_version", "filters", "summary")
            }
        )
        == first["digest_sha256"]
    )

    second = create_verification_history_summary_snapshot(
        store,
        from_utc="2026-01-01T00:00:00Z",
        to_utc="2026-12-31T23:59:59Z",
        created_at_utc="2026-11-26T00:00:00Z",
    )
    listing = list_verification_history_summary_snapshots(store, limit=1)
    assert listing["pagination"]["total"] == 2
    assert listing["snapshots"][0]["snapshot_id"] == second["snapshot_id"]
    detail = inspect_verification_history_summary_snapshot(store, first["snapshot_id"])
    assert detail["snapshot"]["digest_sha256"] == first["digest_sha256"]
    compared = compare_verification_history_summary_snapshots(
        store, first["snapshot_id"], second["snapshot_id"]
    )
    assert compared["status"] == "COMPARED"
    assert compared["differences"]["total_records"]["delta"] == 0
    assert (
        store.read_bytes() != before_bytes
    )  # Only the new snapshot table and snapshots were added.


def test_summary_snapshot_incompatibility_empty_scope_and_legacy_read(tmp_path):
    store = tmp_path / "history.sqlite"
    save_verification_history(
        store,
        {
            "verification_id": "id-1",
            "timestamp_utc": "2026-11-24T10:00:00+00:00",
            "export_filename": "safe.json",
            "export_format": "json",
            "manifest_schema_version": "1.0",
            "record_count": 0,
            "digest_sha256": "b" * 64,
            "result": "VALID",
        },
    )
    first = create_verification_history_summary_snapshot(store, result="VALID")
    empty = create_verification_history_summary_snapshot(store, result="INVALID")
    assert empty["summary"]["total_records"] == 0
    assert empty["summary"]["date_range_utc"] is None
    compared = compare_verification_history_summary_snapshots(
        store, first["snapshot_id"], empty["snapshot_id"]
    )
    assert compared["status"] == "INCOMPATIBLE"
    assert "filter scopes differ" in compared["reasons"][0]

    legacy = tmp_path / "legacy.sqlite"
    connection = sqlite3.connect(legacy)
    connection.execute(
        "CREATE TABLE verification_history (verification_id TEXT PRIMARY KEY, timestamp_utc TEXT NOT NULL, export_filename TEXT NOT NULL, export_format TEXT, manifest_schema_version TEXT, record_count INTEGER, digest_sha256 TEXT, result TEXT NOT NULL CHECK(result IN ('VALID', 'INVALID', 'UNSUPPORTED')))"
    )
    connection.execute("PRAGMA user_version = 1")
    connection.commit()
    connection.close()
    assert list_verification_history_summary_snapshots(legacy)["snapshots"] == []
    assert sqlite3.connect(legacy).execute("PRAGMA user_version").fetchone()[0] == 1


def test_summary_snapshot_detects_malformed_digest_and_is_immutable(tmp_path):
    store = tmp_path / "history.sqlite"
    save_verification_history(
        store,
        {
            "verification_id": "id-1",
            "timestamp_utc": "2026-11-24T10:00:00+00:00",
            "export_filename": "safe.json",
            "export_format": "json",
            "manifest_schema_version": "1.0",
            "record_count": 0,
            "digest_sha256": "b" * 64,
            "result": "VALID",
        },
    )
    snapshot = create_verification_history_summary_snapshot(store)
    connection = sqlite3.connect(store)
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        connection.execute(
            "UPDATE verification_summary_snapshots SET digest_sha256 = ?", ("0" * 64,)
        )
    connection.rollback()
    connection.execute("DROP TRIGGER immutable_summary_snapshot_update")
    connection.execute("UPDATE verification_summary_snapshots SET digest_sha256 = ?", ("0" * 64,))
    connection.commit()
    connection.close()
    with pytest.raises(VerificationHistoryError, match="digest mismatch"):
        inspect_verification_history_summary_snapshot(store, snapshot["snapshot_id"])

    with pytest.raises(VerificationHistoryError, match="not found"):
        inspect_verification_history_summary_snapshot(store, "missing-snapshot")


def test_summary_snapshot_rejects_malformed_and_unsupported_metadata(tmp_path):
    store = tmp_path / "history.sqlite"
    save_verification_history(
        store,
        {
            "verification_id": "id-1",
            "timestamp_utc": "2026-11-24T10:00:00+00:00",
            "export_filename": "safe.json",
            "export_format": "json",
            "manifest_schema_version": "1.0",
            "record_count": 0,
            "digest_sha256": "b" * 64,
            "result": "VALID",
        },
    )
    snapshot = create_verification_history_summary_snapshot(store)
    connection = sqlite3.connect(store)
    connection.execute("DROP TRIGGER immutable_summary_snapshot_update")
    connection.execute(
        "UPDATE verification_summary_snapshots SET schema_version = '99.0' WHERE snapshot_id = ?",
        (snapshot["snapshot_id"],),
    )
    connection.commit()
    connection.close()
    with pytest.raises(VerificationHistoryError, match="Unsupported snapshot schema"):
        inspect_verification_history_summary_snapshot(store, snapshot["snapshot_id"])

    connection = sqlite3.connect(store)
    connection.execute(
        "UPDATE verification_summary_snapshots SET schema_version = '1.0', summary_json = '{' WHERE snapshot_id = ?",
        (snapshot["snapshot_id"],),
    )
    connection.commit()
    connection.close()
    with pytest.raises(VerificationHistoryError, match="malformed JSON"):
        inspect_verification_history_summary_snapshot(store, snapshot["snapshot_id"])


def test_summary_snapshot_cli_create_list_show_and_compare(tmp_path):
    script = Path(__file__).parents[1] / "scripts" / "verify_audit_export.py"
    store = tmp_path / "history.sqlite"
    record = {
        "verification_id": "cli-id",
        "timestamp_utc": "2026-11-24T10:00:00+00:00",
        "export_filename": "private.json",
        "export_format": "json",
        "manifest_schema_version": "1.0",
        "record_count": 1,
        "digest_sha256": "c" * 64,
        "result": "VALID",
    }
    save_verification_history(store, record)
    create_args = [sys.executable, str(script), "history", "snapshot", "--store", str(store)]
    first = subprocess.run(create_args, capture_output=True, text=True, check=False)
    second = subprocess.run(create_args, capture_output=True, text=True, check=False)
    assert first.returncode == second.returncode == 0
    first_id = json.loads(first.stdout)["snapshot_id"]
    second_id = json.loads(second.stdout)["snapshot_id"]
    listed = subprocess.run(
        [sys.executable, str(script), "history", "snapshots", "list", "--store", str(store)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert listed.returncode == 0
    assert json.loads(listed.stdout)["pagination"]["total"] == 2
    shown = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "show",
            first_id,
            "--store",
            str(store),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert shown.returncode == 0
    assert "private.json" not in shown.stdout
    compared = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "compare",
            first_id,
            second_id,
            "--store",
            str(store),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert compared.returncode == 0
    assert json.loads(compared.stdout)["status"] == "COMPARED"


def _diagnostic_snapshot(store: Path, timestamp: str):
    save_verification_history(
        store,
        {
            "verification_id": f"verification-{timestamp}",
            "timestamp_utc": timestamp,
            "export_filename": "private-source.json",
            "export_format": "json",
            "manifest_schema_version": "1.0",
            "record_count": 1,
            "digest_sha256": "d" * 64,
            "result": "VALID",
        },
    )
    return create_verification_history_summary_snapshot(store, created_at_utc=timestamp)[
        "snapshot_id"
    ]


def test_snapshot_diagnostics_empty_catalog_is_deterministic_and_read_only(tmp_path):
    store = tmp_path / "history.sqlite"
    _diagnostic_snapshot(store, "2026-11-28T12:00:00+00:00")
    connection = sqlite3.connect(store)
    connection.execute("DROP TRIGGER immutable_summary_snapshot_delete")
    connection.execute("DELETE FROM verification_summary_snapshots")
    connection.commit()
    connection.close()
    before = store.read_bytes()
    report = diagnose_verification_history_summary_snapshots(
        store, generated_at_utc="2026-11-29T00:00:00Z", older_than_days=90
    )
    repeated = diagnose_verification_history_summary_snapshots(
        store, generated_at_utc="2026-11-29T00:00:00Z", older_than_days=90
    )
    assert report == repeated
    assert report["catalog_status"] == "AVAILABLE"
    assert report["total_snapshot_count"] == 0
    assert report["valid_digest_count"] == 0
    assert report["retention_preview"]["cutoff_utc"] == "2026-08-31T00:00:00+00:00"
    assert report["findings"] == []
    assert store.read_bytes() == before


def test_snapshot_diagnostics_classifies_all_statuses_and_mixed_versions(tmp_path):
    store = tmp_path / "history.sqlite"
    ids = [_diagnostic_snapshot(store, f"2026-11-2{day}T12:00:00+00:00") for day in range(4, 9)]
    connection = sqlite3.connect(store)
    connection.execute("DROP TRIGGER immutable_summary_snapshot_update")
    connection.execute("DROP TRIGGER immutable_summary_snapshot_delete")
    connection.execute(
        "UPDATE verification_summary_snapshots SET digest_sha256 = ? WHERE snapshot_id = ?",
        ("0" * 64, ids[1]),
    )
    connection.execute(
        "UPDATE verification_summary_snapshots SET schema_version = '99.0' WHERE snapshot_id = ?",
        (ids[2],),
    )
    connection.execute(
        "UPDATE verification_summary_snapshots SET filters_json = '{\"result\": null}' WHERE snapshot_id = ?",
        (ids[3],),
    )
    connection.execute(
        "UPDATE verification_summary_snapshots SET filters_json = CAST(x'ff' AS TEXT) WHERE snapshot_id = ?",
        (ids[4],),
    )
    connection.commit()
    connection.close()
    before = store.read_bytes()

    report = diagnose_verification_history_summary_snapshots(
        store, generated_at_utc="2026-11-29T00:00:00Z"
    )
    assert report["total_snapshot_count"] == 5
    assert report["validation_status_counts"] == {
        "VALID": 1,
        "INVALID": 1,
        "UNREADABLE": 1,
        "UNSUPPORTED_VERSION": 1,
        "INCOMPLETE": 1,
    }
    assert report["snapshot_schema_version_counts"] == {"1.0": 4, "99.0": 1}
    assert report["valid_digest_count"] == 1
    assert report["invalid_or_digest_mismatched_count"] == 1
    assert report["unreadable_snapshot_count"] == 1
    assert report["incomplete_snapshot_count"] == 1
    assert report["unsupported_version_count"] == 1
    assert store.read_bytes() == before
    serialized = render_history_json(report)
    assert "verification-" not in serialized
    assert "private-source" not in serialized
    assert "digest_sha256" not in serialized


def test_snapshot_diagnostics_retention_uses_utc_and_never_deletes(tmp_path):
    store = tmp_path / "history.sqlite"
    old_id = _diagnostic_snapshot(store, "2026-01-01T00:00:00+00:00")
    _diagnostic_snapshot(store, "2026-11-27T00:00:00+00:00")
    missing_time_id = _diagnostic_snapshot(store, "2026-11-26T00:00:00+00:00")
    invalid_time_id = _diagnostic_snapshot(store, "2026-11-25T00:00:00+00:00")
    connection = sqlite3.connect(store)
    connection.execute("DROP TRIGGER immutable_summary_snapshot_update")
    connection.execute(
        "UPDATE verification_summary_snapshots SET created_at_utc = '' WHERE snapshot_id = ?",
        (missing_time_id,),
    )
    connection.execute(
        "UPDATE verification_summary_snapshots SET created_at_utc = 'not-a-time' WHERE snapshot_id = ?",
        (invalid_time_id,),
    )
    connection.commit()
    connection.close()
    before = store.read_bytes()

    report = diagnose_verification_history_summary_snapshots(
        store,
        generated_at_utc="2026-11-29T00:00:00-05:00",
        older_than_days=90,
    )
    preview = report["retention_preview"]
    assert report["generated_at_utc"] == "2026-11-29T05:00:00+00:00"
    assert preview["cutoff_utc"] == "2026-08-31T05:00:00+00:00"
    assert preview["older_snapshot_count"] == 1
    assert preview["older_validation_status_counts"]["VALID"] == 1
    assert preview["timestamp_missing_count"] == 1
    assert preview["timestamp_invalid_count"] == 1
    assert preview["status"] == "AVAILABLE"
    assert report["creation_time_range_utc"] == {
        "earliest": "2026-01-01T00:00:00+00:00",
        "latest": "2026-11-27T00:00:00+00:00",
    }
    assert report["total_snapshot_count"] == 4
    assert store.read_bytes() == before
    assert old_id


def test_snapshot_diagnostics_reports_unavailable_store_and_cli_exit_codes(tmp_path):
    report = diagnose_verification_history_summary_snapshots(
        tmp_path / "missing.sqlite", generated_at_utc="2026-11-29T00:00:00Z"
    )
    assert report["catalog_status"] == "UNAVAILABLE"
    assert report["findings"][0]["code"] == "SNAPSHOT_STORE_UNAVAILABLE"

    legacy = tmp_path / "legacy.sqlite"
    connection = sqlite3.connect(legacy)
    connection.execute(
        "CREATE TABLE verification_history (verification_id TEXT PRIMARY KEY, timestamp_utc TEXT NOT NULL, "
        "export_filename TEXT NOT NULL, export_format TEXT, manifest_schema_version TEXT, record_count INTEGER, "
        "digest_sha256 TEXT, result TEXT NOT NULL CHECK(result IN ('VALID', 'INVALID', 'UNSUPPORTED')))"
    )
    connection.execute("PRAGMA user_version = 1")
    connection.commit()
    connection.close()
    legacy_bytes = legacy.read_bytes()
    legacy_report = diagnose_verification_history_summary_snapshots(
        legacy, generated_at_utc="2026-11-29T00:00:00Z", older_than_days=30
    )
    assert legacy_report["catalog_status"] == "UNAVAILABLE"
    assert legacy_report["findings"][0]["code"] == "SNAPSHOT_CATALOG_NOT_PRESENT"
    assert legacy_report["retention_preview"]["status"] == "UNAVAILABLE"
    assert legacy.read_bytes() == legacy_bytes

    script = Path(__file__).parents[1] / "scripts" / "verify_audit_export.py"
    store = tmp_path / "history.sqlite"
    _diagnostic_snapshot(store, "2026-11-28T12:00:00+00:00")
    success = subprocess.run(
        [sys.executable, str(script), "history", "snapshots", "diagnostics", "--store", str(store)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert success.returncode == 0
    assert json.loads(success.stdout)["catalog_status"] == "AVAILABLE"
    unavailable = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "diagnostics",
            "--store",
            str(tmp_path / "missing.sqlite"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert unavailable.returncode == 2
    invalid_age = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "diagnostics",
            "--store",
            str(store),
            "--older-than-days",
            "-1",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert invalid_age.returncode == 3
    assert "older_than_days" in invalid_age.stderr


def test_snapshot_diagnostics_csv_is_normalized_deterministic_and_private(tmp_path):
    store = tmp_path / "history.sqlite"
    _diagnostic_snapshot(store, "2026-11-28T12:00:00+00:00")
    before = store.read_bytes()
    report = diagnose_verification_history_summary_snapshots(
        store, generated_at_utc="2026-11-29T00:00:00Z", older_than_days=90
    )
    csv_text = render_snapshot_diagnostics_csv(report)
    assert csv_text.splitlines()[0] == (
        "report_schema_version,generated_at_utc,section,category,count,status,detail"
    )
    assert "\r" not in csv_text
    assert render_snapshot_diagnostics_csv(report) == csv_text
    rows = list(csv.DictReader(io.StringIO(csv_text, newline="")))
    assert rows[0]["section"] == "catalog"
    assert rows[0]["count"] == "1"
    assert [row["category"] for row in rows if row["section"] == "validation_status"] == [
        "INCOMPLETE",
        "INVALID",
        "UNREADABLE",
        "UNSUPPORTED_VERSION",
        "VALID",
    ]
    assert "private-source" not in csv_text
    assert "verification-" not in csv_text
    assert store.read_bytes() == before


def test_snapshot_diagnostics_cli_exports_json_csv_and_refuses_overwrite(tmp_path):
    script = Path(__file__).parents[1] / "scripts" / "verify_audit_export.py"
    store = tmp_path / "history.sqlite"
    _diagnostic_snapshot(store, "2026-11-28T12:00:00+00:00")
    before = store.read_bytes()

    json_stdout = subprocess.run(
        [sys.executable, str(script), "history", "snapshots", "diagnostics", "--store", str(store)],
        capture_output=True,
        text=True,
        check=False,
    )
    json_explicit = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "diagnostics",
            "--store",
            str(store),
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert json_stdout.returncode == json_explicit.returncode == 0
    stdout_report = json.loads(json_stdout.stdout)
    explicit_report = json.loads(json_explicit.stdout)
    assert (
        stdout_report["diagnostics_schema_version"] == explicit_report["diagnostics_schema_version"]
    )
    assert stdout_report["catalog_status"] == explicit_report["catalog_status"]
    assert stdout_report["validation_status_counts"] == explicit_report["validation_status_counts"]

    csv_stdout = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "diagnostics",
            "--store",
            str(store),
            "--format",
            "csv",
        ],
        capture_output=True,
        check=False,
    )
    assert csv_stdout.returncode == 0
    assert csv_stdout.stdout.decode("utf-8").startswith(
        "report_schema_version,generated_at_utc,section,category,count,status,detail\n"
    )

    output_file = tmp_path / "diagnostics.json"
    saved = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "diagnostics",
            "--store",
            str(store),
            "--format",
            "json",
            "--output",
            str(output_file),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert saved.returncode == 0
    assert json.loads(output_file.read_text(encoding="utf-8"))["catalog_status"] == "AVAILABLE"
    refused = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "diagnostics",
            "--store",
            str(store),
            "--output",
            str(output_file),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert refused.returncode == 3
    assert "already exists" in refused.stderr

    csv_file = tmp_path / "diagnostics.csv"
    saved_csv = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "diagnostics",
            "--store",
            str(store),
            "--format",
            "csv",
            "--output",
            str(csv_file),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert saved_csv.returncode == 0
    assert csv_file.read_bytes().startswith(b"report_schema_version,generated_at_utc,section")
    assert store.read_bytes() == before


def test_snapshot_diagnostics_cli_rejects_invalid_format_and_output_parent(tmp_path):
    script = Path(__file__).parents[1] / "scripts" / "verify_audit_export.py"
    store = tmp_path / "history.sqlite"
    _diagnostic_snapshot(store, "2026-11-28T12:00:00+00:00")
    invalid_format = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "diagnostics",
            "--store",
            str(store),
            "--format",
            "xml",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert invalid_format.returncode == 2
    write_error = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "diagnostics",
            "--store",
            str(store),
            "--output",
            str(tmp_path / "missing-parent" / "report.json"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert write_error.returncode == 3
    assert "History output error" in write_error.stderr


def _exportable_diagnostics_report(tmp_path: Path):
    store = tmp_path / "diagnostics-source.sqlite"
    _diagnostic_snapshot(store, "2026-11-28T12:00:00+00:00")
    return diagnose_verification_history_summary_snapshots(
        store, generated_at_utc="2026-11-29T00:00:00Z", older_than_days=90
    )


def test_snapshot_diagnostics_report_comparison_supports_json_csv_and_mixed_formats(tmp_path):
    report = _exportable_diagnostics_report(tmp_path)
    report_a = tmp_path / "first.json"
    report_b = tmp_path / "second.json"
    report_csv = tmp_path / "third.csv"
    report_a.write_text(render_history_json(report), encoding="utf-8")
    report_b.write_text(render_history_json(report), encoding="utf-8")
    report_csv.write_text(render_snapshot_diagnostics_csv(report), encoding="utf-8")
    originals = {path: path.read_bytes() for path in (report_a, report_b, report_csv)}

    json_result = compare_snapshot_diagnostics_reports(
        report_a, report_b, generated_at_utc="2026-11-30T01:00:00-05:00"
    )
    csv_result = compare_snapshot_diagnostics_reports(
        report_csv, report_csv, generated_at_utc="2026-11-30T06:00:00Z"
    )
    mixed_result = compare_snapshot_diagnostics_reports(
        report_a, report_csv, generated_at_utc="2026-11-30T06:00:00Z"
    )
    assert json_result["compatibility_status"] == "COMPATIBLE"
    assert json_result["result_status"] == "IDENTICAL"
    assert json_result["generated_at_utc"] == "2026-11-30T06:00:00+00:00"
    assert json_result["counts"]["unavailable"] == 0
    assert json_result["counts"]["unchanged"] == csv_result["counts"]["unchanged"]
    assert mixed_result["result_status"] == "IDENTICAL"
    assert mixed_result["changed"] == []
    assert mixed_result["sources"]["report_a"]["format"] == "json"
    assert mixed_result["sources"]["report_b"]["format"] == "csv"
    assert all(path.read_bytes() == content for path, content in originals.items())
    serialized = render_history_json(mixed_result)
    assert str(tmp_path) not in serialized
    assert "private-source" not in serialized
    assert "digest_sha256" not in serialized


def test_snapshot_diagnostics_report_comparison_finds_added_removed_and_changed_values(tmp_path):
    before = _exportable_diagnostics_report(tmp_path)
    before["findings"] = [{"code": "OLD_DIAGNOSTIC", "count": 1, "message": "private ignored"}]
    after = json.loads(json.dumps(before))
    after["snapshot_schema_version_counts"]["2.0"] = 1
    after["validation_status_counts"]["VALID"] += 1
    after["total_snapshot_count"] += 1
    after["findings"] = [{"code": "NEW_DIAGNOSTIC", "count": 2, "message": "private ignored"}]
    first, second = tmp_path / "before.json", tmp_path / "after.json"
    first.write_text(render_history_json(before), encoding="utf-8")
    second.write_text(render_history_json(after), encoding="utf-8")

    compared = compare_snapshot_diagnostics_reports(
        first, second, generated_at_utc="2026-11-30T00:00:00Z"
    )
    assert compared["result_status"] == "DIFFERENT"
    assert any(item["field"] == "snapshot_schema_version_counts.2.0" for item in compared["added"])
    assert any(item["field"] == "findings.NEW_DIAGNOSTIC.present" for item in compared["added"])
    assert any(item["field"] == "findings.OLD_DIAGNOSTIC.present" for item in compared["removed"])
    assert any(item["field"] == "total_snapshot_count" for item in compared["changed"])
    assert any(item["field"] == "validation_status_counts.VALID" for item in compared["changed"])
    assert "private ignored" not in render_history_json(compared)


def test_snapshot_diagnostics_report_comparison_reports_unavailable_and_incompatible_evidence(
    tmp_path,
):
    report = _exportable_diagnostics_report(tmp_path)
    report["creation_time_range_utc"] = None
    unknown = json.loads(json.dumps(report))
    unknown["diagnostics_schema_version"] = "9.0"
    missing = json.loads(json.dumps(report))
    del missing["catalog_status"]
    source_a, source_b, source_missing = (
        tmp_path / "available.json",
        tmp_path / "unknown.json",
        tmp_path / "missing.json",
    )
    source_a.write_text(render_history_json(report), encoding="utf-8")
    source_b.write_text(render_history_json(unknown), encoding="utf-8")
    source_missing.write_text(render_history_json(missing), encoding="utf-8")
    partial = compare_snapshot_diagnostics_reports(
        source_a, source_a, generated_at_utc="2026-11-30T00:00:00Z"
    )
    assert partial["result_status"] == "PARTIAL"
    assert any(
        "creation_time_range_utc.earliest" == item["field"] for item in partial["unavailable"]
    )
    incompatible = compare_snapshot_diagnostics_reports(source_a, source_b)
    assert incompatible["compatibility_status"] == "INCOMPATIBLE"
    assert incompatible["compatibility_findings"][0]["code"] == "UNSUPPORTED_SCHEMA_VERSION"
    incomplete = compare_snapshot_diagnostics_reports(source_a, source_missing)
    assert incomplete["compatibility_status"] == "INCOMPATIBLE"
    assert any(
        item["code"] == "MISSING_FIELD" and item["report"] == "report_b"
        for item in incomplete["compatibility_findings"]
    )
    assert any(
        item.get("field") == "catalog_status" and item["report"] == "report_b"
        for item in incomplete["compatibility_findings"]
    )


def test_snapshot_diagnostics_report_comparison_cli_output_and_errors(tmp_path):
    script = Path(__file__).parents[1] / "scripts" / "verify_audit_export.py"
    report = _exportable_diagnostics_report(tmp_path)
    first, second = tmp_path / "one.json", tmp_path / "two.csv"
    first.write_text(render_history_json(report), encoding="utf-8")
    second.write_text(render_snapshot_diagnostics_csv(report), encoding="utf-8")
    source_bytes = (first.read_bytes(), second.read_bytes())
    success = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "compare-reports",
            str(first),
            str(second),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert success.returncode == 0
    assert json.loads(success.stdout)["result_status"] == "IDENTICAL"

    output_path = tmp_path / "comparison.json"
    saved = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "compare-reports",
            str(first),
            str(second),
            "--output",
            str(output_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert saved.returncode == 0
    assert (
        json.loads(output_path.read_text(encoding="utf-8"))["compatibility_status"] == "COMPATIBLE"
    )
    refused = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "compare-reports",
            str(first),
            str(second),
            "--output",
            str(output_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert refused.returncode == 3
    assert "already exists" in refused.stderr

    malformed = tmp_path / "malformed.json"
    malformed.write_text('{"broken":', encoding="utf-8")
    failed = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "compare-reports",
            str(malformed),
            str(second),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert failed.returncode == 3
    missing_input = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "compare-reports",
            str(tmp_path / "absent.json"),
            str(second),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert missing_input.returncode == 3
    assert str(tmp_path) not in missing_input.stderr

    no_parent = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "compare-reports",
            str(first),
            str(second),
            "--output",
            str(tmp_path / "absent-parent" / "out.json"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert no_parent.returncode == 3
    assert (first.read_bytes(), second.read_bytes()) == source_bytes

    incompatible = json.loads(render_history_json(report))
    incompatible["diagnostics_schema_version"] = "9.0"
    incompatible_path = tmp_path / "incompatible.json"
    incompatible_path.write_text(render_history_json(incompatible), encoding="utf-8")
    mismatch = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "compare-reports",
            str(first),
            str(incompatible_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert mismatch.returncode == 1
    assert json.loads(mismatch.stdout)["result_status"] == "INCOMPATIBLE"


def test_snapshot_diagnostics_report_comparison_accepts_utf8_bom_csv(tmp_path):
    report = _exportable_diagnostics_report(tmp_path)
    csv_report = tmp_path / "bom-report.csv"
    csv_report.write_text(render_snapshot_diagnostics_csv(report), encoding="utf-8-sig", newline="")
    json_report = tmp_path / "report.json"
    json_report.write_text(render_history_json(report), encoding="utf-8")

    result = compare_snapshot_diagnostics_reports(
        csv_report, json_report, generated_at_utc="2026-11-30T06:00:00Z"
    )

    assert result["compatibility_status"] == "COMPATIBLE"
    assert result["result_status"] == "IDENTICAL"


def test_snapshot_comparison_json_csv_and_markdown_share_metadata_and_changes(tmp_path):
    report = _exportable_diagnostics_report(tmp_path)
    before, after = tmp_path / "before.json", tmp_path / "after.json"
    before.write_text(render_history_json(report), encoding="utf-8")
    changed = json.loads(render_history_json(report))
    changed["catalog_status"] = "UNAVAILABLE"
    after.write_text(render_history_json(changed), encoding="utf-8")
    comparison = compare_snapshot_diagnostics_reports(
        before, after, generated_at_utc="2026-11-30T00:00:00Z"
    )
    csv_text = render_snapshot_comparison_csv(comparison)
    markdown = render_snapshot_comparison_markdown(comparison)
    rows = list(csv.DictReader(io.StringIO(csv_text)))

    assert tuple(rows[0]) == (
        "comparison_schema_version",
        "generated_at_utc",
        "report_a_filename",
        "report_a_format",
        "report_a_schema_version",
        "report_b_filename",
        "report_b_format",
        "report_b_schema_version",
        "compatibility_status",
        "result_status",
        "section",
        "field",
        "change_type",
        "before",
        "after",
        "value",
        "reason",
        "finding_code",
        "finding_report",
    )
    assert {row["field"] for row in rows} == {
        item["field"] for item in comparison["changed"] + comparison["unchanged"]
    }
    assert all(row["generated_at_utc"] == comparison["generated_at_utc"] for row in rows)
    assert "DIFFERENT" in markdown
    assert "catalog_status" in markdown


def test_snapshot_comparison_cli_renders_all_formats_and_rejects_overwrite(tmp_path):
    script = Path(__file__).parents[1] / "scripts" / "verify_audit_export.py"
    report = _exportable_diagnostics_report(tmp_path)
    first, second = tmp_path / "before.json", tmp_path / "after.csv"
    first.write_text(render_history_json(report), encoding="utf-8")
    second.write_text(render_snapshot_diagnostics_csv(report), encoding="utf-8")
    for output_format, expected in (
        ("json", "compatibility_status"),
        ("csv", "change_type"),
        ("markdown", "# Snapshot"),
    ):
        result = subprocess.run(
            [
                sys.executable,
                str(script),
                "history",
                "snapshots",
                "compare-reports",
                str(first),
                str(second),
                "--format",
                output_format,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0
        assert expected in result.stdout
    refused = subprocess.run(
        [
            sys.executable,
            str(script),
            "history",
            "snapshots",
            "compare-reports",
            str(first),
            str(second),
            "--output",
            str(first),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert refused.returncode == 3
