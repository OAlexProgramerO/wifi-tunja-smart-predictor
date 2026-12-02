"""Opt-in local history for offline audit export verification results."""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import re
import sqlite3
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

HISTORY_SCHEMA_VERSION = 1
STORE_SCHEMA_VERSION = 2
SUMMARY_SNAPSHOT_SCHEMA_VERSION = "1.0"
INTEGRITY_REPORT_SCHEMA_VERSION = "1.0"
HISTORY_RECORD_FIELDS = {
    "verification_id",
    "timestamp_utc",
    "export_filename",
    "export_format",
    "manifest_schema_version",
    "record_count",
    "digest_sha256",
    "result",
}
_RESULTS = {"VALID", "INVALID", "UNSUPPORTED"}
_RESULT_ORDER = ("VALID", "INVALID", "UNSUPPORTED")
_FORMATS = {"json", "csv", "unsupported"}
_SNAPSHOT_SUMMARY_FIELDS = {
    "history_schema_version",
    "filters",
    "total_records",
    "result_counts",
    "format_counts",
    "missing_format_count",
    "date_range_utc",
}
SUMMARY_CSV_FIELDS = (
    "row_type",
    "history_schema_version",
    "filter_result",
    "filter_from_utc",
    "filter_to_utc",
    "total_records",
    "result",
    "result_count",
    "export_format",
    "format_count",
    "missing_format_count",
    "date_range_from_utc",
    "date_range_to_utc",
)
SNAPSHOT_DIAGNOSTICS_CSV_FIELDS = (
    "report_schema_version",
    "generated_at_utc",
    "section",
    "category",
    "count",
    "status",
    "detail",
)
SNAPSHOT_DIAGNOSTICS_REPORT_FIELDS = {
    "diagnostics_schema_version",
    "generated_at_utc",
    "catalog_status",
    "total_snapshot_count",
    "snapshot_schema_version_counts",
    "validation_status_counts",
    "valid_digest_count",
    "invalid_or_digest_mismatched_count",
    "unreadable_snapshot_count",
    "incomplete_snapshot_count",
    "unsupported_version_count",
    "creation_time_range_utc",
    "retention_preview",
    "findings",
}
_SCHEMA_VERSION_RE = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._-]{0,39}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_COLUMNS = (
    "verification_id",
    "timestamp_utc",
    "export_filename",
    "export_format",
    "manifest_schema_version",
    "record_count",
    "digest_sha256",
    "result",
)


class VerificationHistoryError(ValueError):
    """Raised when the local verification history cannot be read or updated safely."""


def _timestamp(value: str | None, field: str = "timestamp") -> str:
    raw = value or datetime.now(UTC).isoformat()
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise VerificationHistoryError(f"{field} must be an ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None:
        raise VerificationHistoryError(f"{field} must include a timezone.")
    return parsed.astimezone(UTC).isoformat()


def build_verification_history_record(
    export_path: str | Path,
    manifest_path: str | Path,
    result: dict[str, Any],
    *,
    timestamp_utc: str | None = None,
) -> dict[str, Any]:
    """Select essential metadata only; never copy records from either evidence file."""
    manifest: dict[str, Any] = {}
    try:
        candidate = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
        if isinstance(candidate, dict):
            manifest = candidate
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        pass

    export_file = Path(export_path)
    export_format = manifest.get("export_format")
    if export_format not in {"json", "csv"}:
        export_format = (
            export_file.suffix.lower().lstrip(".")
            if export_file.suffix.lower() in {".json", ".csv"}
            else "unsupported"
        )
    record_count = result.get("record_count", manifest.get("record_count"))
    if not isinstance(record_count, int) or isinstance(record_count, bool) or record_count < 0:
        record_count = None
    digest = manifest.get("records_sha256")
    if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
        digest = result.get("manifest_sha256") or result.get("computed_sha256")
    if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
        digest = None
    schema_version = manifest.get("manifest_schema_version")
    if not isinstance(schema_version, str) or not _SCHEMA_VERSION_RE.fullmatch(schema_version):
        schema_version = "unknown"

    record = {
        "verification_id": uuid.uuid4().hex,
        "timestamp_utc": _timestamp(timestamp_utc),
        "export_filename": export_file.name,
        "export_format": export_format,
        "manifest_schema_version": schema_version,
        "record_count": record_count,
        "digest_sha256": digest,
        "result": result.get("status"),
    }
    _validate_record(record)
    return record


def _validate_record(record: dict[str, Any]) -> None:
    if set(record) != HISTORY_RECORD_FIELDS:
        raise VerificationHistoryError("Verification history record fields are invalid.")
    if record["result"] not in _RESULTS:
        raise VerificationHistoryError(
            "Verification result must be VALID, INVALID, or UNSUPPORTED."
        )
    if not isinstance(record["verification_id"], str) or not record["verification_id"]:
        raise VerificationHistoryError("verification_id must be a non-empty string.")
    _timestamp(record["timestamp_utc"])
    for key in ("export_filename",):
        if (
            not isinstance(record[key], str)
            or not record[key]
            or Path(record[key]).name != record[key]
        ):
            raise VerificationHistoryError(f"{key} must contain only a filename.")
    for key in ("export_format", "manifest_schema_version", "digest_sha256"):
        if record[key] is not None and not isinstance(record[key], str):
            raise VerificationHistoryError(f"{key} must be text or null.")
    if record["export_format"] is not None and record["export_format"] not in _FORMATS:
        raise VerificationHistoryError("export_format is not supported for the history catalog.")
    schema_version = record["manifest_schema_version"]
    if schema_version is not None and not _SCHEMA_VERSION_RE.fullmatch(schema_version):
        raise VerificationHistoryError("manifest_schema_version is not a safe version label.")
    digest = record["digest_sha256"]
    if digest is not None and not _SHA256_RE.fullmatch(digest):
        raise VerificationHistoryError("digest_sha256 must be a lowercase SHA-256 value.")
    count = record["record_count"]
    if count is not None and (not isinstance(count, int) or isinstance(count, bool) or count < 0):
        raise VerificationHistoryError("record_count must be a non-negative integer or null.")


def _open_store(
    path: str | Path, *, create: bool, validate_snapshots: bool = True
) -> sqlite3.Connection:
    store = Path(path)
    if not create and not store.is_file():
        raise VerificationHistoryError(f"Verification history store does not exist: {store}")
    if create:
        store.parent.mkdir(parents=True, exist_ok=True)
    try:
        if create:
            connection = sqlite3.connect(str(store))
        else:
            connection = sqlite3.connect(f"{store.resolve().as_uri()}?mode=ro", uri=True)
        check = connection.execute("PRAGMA quick_check").fetchone()
        if not check or check[0] != "ok":
            raise VerificationHistoryError("Verification history database is corrupted.")
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        new_store = version == 0 and not tables and create
        if new_store:
            connection.execute("""CREATE TABLE verification_history (
                    verification_id TEXT PRIMARY KEY,
                    timestamp_utc TEXT NOT NULL,
                    export_filename TEXT NOT NULL,
                    export_format TEXT,
                    manifest_schema_version TEXT,
                    record_count INTEGER,
                    digest_sha256 TEXT,
                    result TEXT NOT NULL CHECK(result IN ('VALID', 'INVALID', 'UNSUPPORTED'))
                )""")
            connection.execute(
                "CREATE INDEX idx_verification_history_time ON verification_history(timestamp_utc, verification_id)"
            )
            tables = {"verification_history"}
            connection.execute(f"PRAGMA user_version = {HISTORY_SCHEMA_VERSION}")
            version = HISTORY_SCHEMA_VERSION
        if (
            version not in {HISTORY_SCHEMA_VERSION, STORE_SCHEMA_VERSION}
            or "verification_history" not in tables
        ):
            raise VerificationHistoryError(
                f"Unsupported or incomplete verification history store (schema {version})."
            )
        actual = tuple(
            row[1] for row in connection.execute("PRAGMA table_info(verification_history)")
        )
        if actual != _COLUMNS:
            raise VerificationHistoryError("Verification history table structure is unsupported.")
        if create and version == HISTORY_SCHEMA_VERSION:
            _create_snapshot_schema(connection)
            connection.execute(f"PRAGMA user_version = {STORE_SCHEMA_VERSION}")
            connection.commit()
        elif new_store:
            _create_snapshot_schema(connection)
            connection.execute(f"PRAGMA user_version = {STORE_SCHEMA_VERSION}")
            connection.commit()
        elif version == STORE_SCHEMA_VERSION and validate_snapshots:
            _validate_snapshot_schema(connection)
        return connection
    except VerificationHistoryError:
        if "connection" in locals():
            connection.close()
        raise
    except (sqlite3.DatabaseError, OSError) as exc:
        if "connection" in locals():
            connection.close()
        raise VerificationHistoryError(f"Cannot open verification history store: {exc}") from exc


def _create_snapshot_schema(connection: sqlite3.Connection) -> None:
    connection.execute("""CREATE TABLE IF NOT EXISTS verification_summary_snapshots (
        snapshot_id TEXT PRIMARY KEY,
        created_at_utc TEXT NOT NULL,
        schema_version TEXT NOT NULL,
        filters_json TEXT NOT NULL,
        summary_json TEXT NOT NULL,
        digest_sha256 TEXT NOT NULL
    )""")
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_summary_snapshots_time "
        "ON verification_summary_snapshots(created_at_utc, snapshot_id)"
    )
    connection.execute("""CREATE TRIGGER IF NOT EXISTS immutable_summary_snapshot_update
        BEFORE UPDATE ON verification_summary_snapshots
        BEGIN SELECT RAISE(ABORT, 'verification summary snapshots are immutable'); END""")
    connection.execute("""CREATE TRIGGER IF NOT EXISTS immutable_summary_snapshot_delete
        BEFORE DELETE ON verification_summary_snapshots
        BEGIN SELECT RAISE(ABORT, 'verification summary snapshots are immutable'); END""")


def _validate_snapshot_schema(connection: sqlite3.Connection) -> None:
    expected = (
        "snapshot_id",
        "created_at_utc",
        "schema_version",
        "filters_json",
        "summary_json",
        "digest_sha256",
    )
    actual = tuple(
        row[1] for row in connection.execute("PRAGMA table_info(verification_summary_snapshots)")
    )
    if actual != expected:
        raise VerificationHistoryError(
            "Verification summary snapshot table structure is unsupported."
        )


def save_verification_history(path: str | Path, record: dict[str, Any]) -> None:
    """Persist only the validated metadata allowlist in a local SQLite database."""
    _validate_record(record)
    connection = _open_store(path, create=True)
    try:
        connection.execute(
            "INSERT INTO verification_history VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            tuple(record[field] for field in _COLUMNS),
        )
        connection.commit()
    except sqlite3.DatabaseError as exc:
        connection.rollback()
        raise VerificationHistoryError(f"Cannot save verification history: {exc}") from exc
    finally:
        connection.close()


def _date_filter(value: str | None, field: str) -> str | None:
    return _timestamp(value, field) if value is not None else None


def _history_filter_clause(
    *, result: str | None, from_utc: str | None, to_utc: str | None
) -> tuple[str, list[Any], str | None, str | None]:
    if result is not None and result not in _RESULTS:
        raise VerificationHistoryError("result filter must be VALID, INVALID, or UNSUPPORTED.")
    start = _date_filter(from_utc, "from_utc")
    end = _date_filter(to_utc, "to_utc")
    if start and end and start > end:
        raise VerificationHistoryError("from_utc must not be later than to_utc.")
    where: list[str] = []
    params: list[Any] = []
    if result:
        where.append("result = ?")
        params.append(result)
    if start:
        where.append("timestamp_utc >= ?")
        params.append(start)
    if end:
        where.append("timestamp_utc <= ?")
        params.append(end)
    return (f" WHERE {' AND '.join(where)}" if where else "", params, start, end)


def list_verification_history(
    path: str | Path,
    *,
    result: str | None = None,
    from_utc: str | None = None,
    to_utc: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """Return a stable page and deterministic JSON-ready report of saved metadata."""
    if not 1 <= limit <= 500 or offset < 0:
        raise VerificationHistoryError("limit must be 1..500 and offset must be non-negative.")
    clause, params, start, end = _history_filter_clause(
        result=result, from_utc=from_utc, to_utc=to_utc
    )
    connection = _open_store(path, create=False)
    try:
        total = connection.execute(
            f"SELECT COUNT(*) FROM verification_history{clause}", params
        ).fetchone()[0]
        rows = connection.execute(
            f"SELECT {', '.join(_COLUMNS)} FROM verification_history{clause} "
            "ORDER BY timestamp_utc DESC, verification_id ASC LIMIT ? OFFSET ?",
            [*params, limit, offset],
        ).fetchall()
    except sqlite3.DatabaseError as exc:
        raise VerificationHistoryError(f"Cannot list verification history: {exc}") from exc
    finally:
        connection.close()
    filters = {"result": result, "from_utc": start, "to_utc": end}
    return {
        "history_schema_version": HISTORY_SCHEMA_VERSION,
        "filters": filters,
        "pagination": {"limit": limit, "offset": offset, "total": total},
        "records": [dict(zip(_COLUMNS, row, strict=True)) for row in rows],
    }


def summarize_verification_history(
    path: str | Path,
    *,
    result: str | None = None,
    from_utc: str | None = None,
    to_utc: str | None = None,
) -> dict[str, Any]:
    """Aggregate metadata for all matching rows without returning individual records."""
    clause, params, start, end = _history_filter_clause(
        result=result, from_utc=from_utc, to_utc=to_utc
    )
    connection = _open_store(path, create=False)
    try:
        total, earliest, latest, missing_format = connection.execute(
            "SELECT COUNT(*), MIN(timestamp_utc), MAX(timestamp_utc), "
            f"SUM(CASE WHEN export_format IS NULL THEN 1 ELSE 0 END) FROM verification_history{clause}",
            params,
        ).fetchone()
        result_rows = connection.execute(
            f"SELECT result, COUNT(*) FROM verification_history{clause} GROUP BY result",
            params,
        ).fetchall()
        format_rows = connection.execute(
            (
                f"SELECT export_format, COUNT(*) FROM verification_history{clause} "
                "AND export_format IS NOT NULL GROUP BY export_format ORDER BY export_format"
                if clause
                else "SELECT export_format, COUNT(*) FROM verification_history "
                "WHERE export_format IS NOT NULL GROUP BY export_format ORDER BY export_format"
            ),
            params,
        ).fetchall()
    except sqlite3.DatabaseError as exc:
        raise VerificationHistoryError(f"Cannot summarize verification history: {exc}") from exc
    finally:
        connection.close()
    result_counts = {status: 0 for status in sorted(_RESULTS)}
    result_counts.update({status: count for status, count in result_rows})
    return {
        "history_schema_version": HISTORY_SCHEMA_VERSION,
        "filters": {"result": result, "from_utc": start, "to_utc": end},
        "total_records": total,
        "result_counts": result_counts,
        "format_counts": {export_format: count for export_format, count in format_rows},
        "missing_format_count": missing_format or 0,
        "date_range_utc": {"from": earliest, "to": latest} if total else None,
    }


def _canonical_snapshot_payload(payload: dict[str, Any]) -> str:
    """Return the documented canonical UTF-8 JSON representation for snapshot digests."""
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def _snapshot_digest(payload: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_snapshot_payload(payload).encode("utf-8")).hexdigest()


def _validate_snapshot_summary(summary: Any, filters: Any) -> None:
    if not isinstance(summary, dict):
        raise VerificationHistoryError("Snapshot summary is malformed.")
    if _SNAPSHOT_SUMMARY_FIELDS - set(summary):
        raise VerificationHistoryError("Snapshot summary metadata is incomplete.")
    if set(summary) - _SNAPSHOT_SUMMARY_FIELDS:
        raise VerificationHistoryError("Snapshot summary contains unsupported fields.")
    if summary.get("history_schema_version") != HISTORY_SCHEMA_VERSION:
        raise VerificationHistoryError("Snapshot contains an unsupported history schema version.")
    if not isinstance(filters, dict):
        raise VerificationHistoryError("Snapshot filters are malformed.")
    expected_filter_fields = {"result", "from_utc", "to_utc"}
    if expected_filter_fields - set(filters):
        raise VerificationHistoryError("Snapshot filter metadata is incomplete.")
    if set(filters) - expected_filter_fields:
        raise VerificationHistoryError("Snapshot filters contain unsupported fields.")
    if summary.get("filters") != filters:
        raise VerificationHistoryError("Snapshot filters do not match the summary scope.")
    result = filters["result"]
    if result is not None and result not in _RESULTS:
        raise VerificationHistoryError("Snapshot result filter is unsupported.")
    for field in ("from_utc", "to_utc"):
        value = filters[field]
        if value is not None and _timestamp(value, field) != value:
            raise VerificationHistoryError("Snapshot filters are not normalized UTC values.")
    if filters["from_utc"] and filters["to_utc"] and filters["from_utc"] > filters["to_utc"]:
        raise VerificationHistoryError("Snapshot date filter range is invalid.")
    total = summary.get("total_records")
    missing = summary.get("missing_format_count")
    if not isinstance(total, int) or isinstance(total, bool) or total < 0:
        raise VerificationHistoryError("Snapshot total_records is invalid.")
    if not isinstance(missing, int) or isinstance(missing, bool) or missing < 0:
        raise VerificationHistoryError("Snapshot missing_format_count is invalid.")
    counts = summary.get("result_counts")
    if not isinstance(counts, dict) or set(counts) != set(_RESULT_ORDER):
        raise VerificationHistoryError("Snapshot result counts are malformed.")
    if any(
        not isinstance(value, int) or isinstance(value, bool) or value < 0
        for value in counts.values()
    ):
        raise VerificationHistoryError("Snapshot result counts are invalid.")
    if sum(counts.values()) != total:
        raise VerificationHistoryError("Snapshot result counts do not match total_records.")
    formats = summary.get("format_counts")
    if not isinstance(formats, dict) or any(key not in _FORMATS for key in formats):
        raise VerificationHistoryError("Snapshot format counts are malformed.")
    if any(
        not isinstance(value, int) or isinstance(value, bool) or value < 0
        for value in formats.values()
    ):
        raise VerificationHistoryError("Snapshot format counts are invalid.")
    if sum(formats.values()) + missing != total:
        raise VerificationHistoryError("Snapshot format counts do not match total_records.")
    date_range = summary.get("date_range_utc")
    if total == 0:
        if date_range is not None:
            raise VerificationHistoryError("Empty snapshot must have no date range.")
    elif not isinstance(date_range, dict) or set(date_range) != {"from", "to"}:
        raise VerificationHistoryError("Snapshot date range is malformed.")
    elif (
        _timestamp(date_range["from"]) != date_range["from"]
        or _timestamp(date_range["to"]) != date_range["to"]
        or date_range["from"] > date_range["to"]
    ):
        raise VerificationHistoryError("Snapshot date range is invalid.")


def _snapshot_from_row(row: tuple[Any, ...]) -> dict[str, Any]:
    snapshot_id, created_at, schema_version, filters_raw, summary_raw, digest = row
    if schema_version != SUMMARY_SNAPSHOT_SCHEMA_VERSION:
        raise VerificationHistoryError(f"Unsupported snapshot schema version: {schema_version}")
    try:
        filters = json.loads(filters_raw)
        summary = json.loads(summary_raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise VerificationHistoryError(f"Snapshot {snapshot_id} contains malformed JSON.") from exc
    try:
        if not isinstance(snapshot_id, str) or not snapshot_id:
            raise VerificationHistoryError("Snapshot ID is malformed.")
        if _timestamp(created_at) != created_at:
            raise VerificationHistoryError("Snapshot timestamp is not normalized UTC.")
        _validate_snapshot_summary(summary, filters)
        payload = {
            "snapshot_id": snapshot_id,
            "created_at_utc": created_at,
            "schema_version": schema_version,
            "filters": filters,
            "summary": summary,
        }
        if not isinstance(digest, str) or not hmac.compare_digest(
            _snapshot_digest(payload), digest
        ):
            raise VerificationHistoryError(f"Snapshot digest mismatch: {snapshot_id}")
    except VerificationHistoryError as exc:
        if str(exc).startswith("Snapshot "):
            raise
        raise VerificationHistoryError(f"Snapshot {snapshot_id} is malformed: {exc}") from exc
    return {**payload, "digest_sha256": digest}


def create_verification_history_summary_snapshot(
    path: str | Path,
    *,
    result: str | None = None,
    from_utc: str | None = None,
    to_utc: str | None = None,
    created_at_utc: str | None = None,
) -> dict[str, Any]:
    """Persist an immutable aggregate-only snapshot using the existing history store."""
    summary = summarize_verification_history(path, result=result, from_utc=from_utc, to_utc=to_utc)
    filters = summary["filters"]
    created_at = _timestamp(created_at_utc)
    payload = {
        "snapshot_id": uuid.uuid4().hex,
        "created_at_utc": created_at,
        "schema_version": SUMMARY_SNAPSHOT_SCHEMA_VERSION,
        "filters": filters,
        "summary": summary,
    }
    _validate_snapshot_summary(summary, filters)
    digest = _snapshot_digest(payload)
    connection = _open_store(path, create=True)
    try:
        connection.execute(
            "INSERT INTO verification_summary_snapshots VALUES (?, ?, ?, ?, ?, ?)",
            (
                payload["snapshot_id"],
                created_at,
                SUMMARY_SNAPSHOT_SCHEMA_VERSION,
                _canonical_snapshot_payload(filters),
                _canonical_snapshot_payload(summary),
                digest,
            ),
        )
        connection.commit()
    except sqlite3.DatabaseError as exc:
        connection.rollback()
        raise VerificationHistoryError(f"Cannot save verification summary snapshot: {exc}") from exc
    finally:
        connection.close()
    return {**payload, "digest_sha256": digest}


def list_verification_history_summary_snapshots(
    path: str | Path, *, limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    if not 1 <= limit <= 500 or offset < 0:
        raise VerificationHistoryError("limit must be 1..500 and offset must be non-negative.")
    connection = _open_store(path, create=False)
    try:
        tables = {
            row[0]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        if "verification_summary_snapshots" not in tables:
            return {
                "snapshot_schema_version": SUMMARY_SNAPSHOT_SCHEMA_VERSION,
                "pagination": {"limit": limit, "offset": offset, "total": 0},
                "snapshots": [],
            }
        total = connection.execute(
            "SELECT COUNT(*) FROM verification_summary_snapshots"
        ).fetchone()[0]
        rows = connection.execute(
            "SELECT snapshot_id, created_at_utc, schema_version, filters_json, summary_json, digest_sha256 "
            "FROM verification_summary_snapshots ORDER BY created_at_utc DESC, snapshot_id ASC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    except sqlite3.DatabaseError as exc:
        raise VerificationHistoryError(
            f"Cannot list verification summary snapshots: {exc}"
        ) from exc
    finally:
        connection.close()
    return {
        "snapshot_schema_version": SUMMARY_SNAPSHOT_SCHEMA_VERSION,
        "pagination": {"limit": limit, "offset": offset, "total": total},
        "snapshots": [_snapshot_from_row(row) for row in rows],
    }


def inspect_verification_history_summary_snapshot(
    path: str | Path, snapshot_id: str
) -> dict[str, Any]:
    connection = _open_store(path, create=False)
    try:
        row = connection.execute(
            "SELECT snapshot_id, created_at_utc, schema_version, filters_json, summary_json, digest_sha256 "
            "FROM verification_summary_snapshots WHERE snapshot_id = ?",
            (snapshot_id,),
        ).fetchone()
    except sqlite3.DatabaseError as exc:
        raise VerificationHistoryError(f"Cannot read verification summary snapshot: {exc}") from exc
    finally:
        connection.close()
    if row is None:
        raise VerificationHistoryError(f"Verification summary snapshot not found: {snapshot_id}")
    return {
        "snapshot_schema_version": SUMMARY_SNAPSHOT_SCHEMA_VERSION,
        "snapshot": _snapshot_from_row(row),
    }


def compare_verification_history_summary_snapshots(
    path: str | Path, first_id: str, second_id: str
) -> dict[str, Any]:
    first = inspect_verification_history_summary_snapshot(path, first_id)["snapshot"]
    second = inspect_verification_history_summary_snapshot(path, second_id)["snapshot"]
    compatible = (
        first["schema_version"] == second["schema_version"]
        and first["filters"] == second["filters"]
    )
    if not compatible:
        reasons = []
        if first["schema_version"] != second["schema_version"]:
            reasons.append("Snapshot schema versions differ.")
        if first["filters"] != second["filters"]:
            reasons.append("Normalized filter scopes differ.")
        return {
            "comparison_schema_version": "1.0",
            "status": "INCOMPATIBLE",
            "snapshot_ids": [first_id, second_id],
            "reasons": reasons,
        }
    a, b = first["summary"], second["summary"]

    def difference(left: Any, right: Any) -> dict[str, Any]:
        return {"first": left, "second": right, "delta": right - left}

    return {
        "comparison_schema_version": "1.0",
        "status": "COMPARED",
        "snapshot_ids": [first_id, second_id],
        "filters": first["filters"],
        "scope": "aggregate_verification_metadata_only",
        "differences": {
            "total_records": difference(a["total_records"], b["total_records"]),
            "result_counts": {
                key: difference(a["result_counts"][key], b["result_counts"][key])
                for key in _RESULT_ORDER
            },
            "format_counts": {
                key: difference(a["format_counts"].get(key, 0), b["format_counts"].get(key, 0))
                for key in sorted(set(a["format_counts"]) | set(b["format_counts"]))
            },
            "missing_format_count": difference(
                a["missing_format_count"], b["missing_format_count"]
            ),
            "date_range_utc": {
                "first": a["date_range_utc"],
                "second": b["date_range_utc"],
                "changed": a["date_range_utc"] != b["date_range_utc"],
            },
        },
    }


def diagnose_verification_history_summary_snapshots(
    path: str | Path,
    *,
    older_than_days: int | None = None,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Inspect snapshot storage read-only, validating every row with the canonical validator."""
    if older_than_days is not None and (
        not isinstance(older_than_days, int)
        or isinstance(older_than_days, bool)
        or older_than_days < 0
    ):
        raise VerificationHistoryError("older_than_days must be a non-negative integer.")

    generated_at = _timestamp(generated_at_utc)
    now = datetime.fromisoformat(generated_at)
    statuses = ("VALID", "INVALID", "UNREADABLE", "UNSUPPORTED_VERSION", "INCOMPLETE")
    validation_counts = dict.fromkeys(statuses, 0)
    schema_counts: dict[str, int] = {}
    timestamps: list[datetime] = []
    findings: list[dict[str, Any]] = []
    valid_digest_count = 0
    total = 0
    retention = None
    if older_than_days is not None:
        cutoff = _timestamp((now - timedelta(days=older_than_days)).isoformat())
        retention = {
            "status": "PENDING",
            "older_than_days": older_than_days,
            "cutoff_utc": cutoff,
            "older_snapshot_count": 0,
            "older_validation_status_counts": dict.fromkeys(statuses, 0),
            "timestamp_missing_count": 0,
            "timestamp_invalid_count": 0,
        }

    try:
        connection = _open_store(path, create=False, validate_snapshots=False)
    except VerificationHistoryError:
        if retention is not None:
            retention["status"] = "UNAVAILABLE"
        findings.append(
            {
                "code": "SNAPSHOT_STORE_UNAVAILABLE",
                "count": 1,
                "message": "The local verification history store is missing, unreadable, or unsupported.",
            }
        )
        return {
            "diagnostics_schema_version": "1.0",
            "generated_at_utc": generated_at,
            "catalog_status": "UNAVAILABLE",
            "total_snapshot_count": total,
            "snapshot_schema_version_counts": {},
            "validation_status_counts": validation_counts,
            "valid_digest_count": 0,
            "invalid_or_digest_mismatched_count": 0,
            "unreadable_snapshot_count": 0,
            "incomplete_snapshot_count": 0,
            "unsupported_version_count": 0,
            "creation_time_range_utc": None,
            "retention_preview": retention,
            "findings": findings,
        }

    try:
        tables = {
            row[0]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        if "verification_summary_snapshots" not in tables:
            if retention is not None:
                retention["status"] = "UNAVAILABLE"
            connection.close()
            findings.append(
                {
                    "code": "SNAPSHOT_CATALOG_NOT_PRESENT",
                    "count": 0,
                    "message": "This history store has no summary snapshot catalog.",
                }
            )
            return {
                "diagnostics_schema_version": "1.0",
                "generated_at_utc": generated_at,
                "catalog_status": "UNAVAILABLE",
                "total_snapshot_count": 0,
                "snapshot_schema_version_counts": {},
                "validation_status_counts": validation_counts,
                "valid_digest_count": 0,
                "invalid_or_digest_mismatched_count": 0,
                "unreadable_snapshot_count": 0,
                "incomplete_snapshot_count": 0,
                "unsupported_version_count": 0,
                "creation_time_range_utc": None,
                "retention_preview": retention,
                "findings": findings,
            }

        columns = tuple(
            row[1]
            for row in connection.execute("PRAGMA table_info(verification_summary_snapshots)")
        )
        expected = (
            "snapshot_id",
            "created_at_utc",
            "schema_version",
            "filters_json",
            "summary_json",
            "digest_sha256",
        )
        total = connection.execute(
            "SELECT COUNT(*) FROM verification_summary_snapshots"
        ).fetchone()[0]
        if columns != expected:
            if retention is not None:
                retention["status"] = "UNAVAILABLE"
                findings.append(
                    {
                        "code": "RETENTION_PREVIEW_UNAVAILABLE",
                        "count": 1,
                        "message": "Snapshot timestamps cannot be inspected because the catalog structure is unsupported.",
                    }
                )
            validation_counts["UNREADABLE"] = total
            findings.append(
                {
                    "code": "SNAPSHOT_STRUCTURE_UNREADABLE",
                    "count": total or 1,
                    "message": "The snapshot catalog structure cannot be interpreted by this application.",
                }
            )
            return _snapshot_diagnostics_report(
                generated_at,
                total,
                schema_counts,
                validation_counts,
                valid_digest_count,
                timestamps,
                retention,
                findings,
                catalog_status="AVAILABLE",
            )

        rows = connection.execute(
            "SELECT snapshot_id, created_at_utc, schema_version, "
            "CAST(filters_json AS BLOB), CAST(summary_json AS BLOB), digest_sha256 "
            "FROM verification_summary_snapshots ORDER BY created_at_utc ASC, snapshot_id ASC"
        ).fetchall()
        if retention is not None:
            retention["status"] = "AVAILABLE"
    except sqlite3.DatabaseError:
        if retention is not None:
            retention["status"] = "UNAVAILABLE"
            findings.append(
                {
                    "code": "RETENTION_PREVIEW_UNAVAILABLE",
                    "count": 1,
                    "message": "Snapshot timestamps could not be read for the age preview.",
                }
            )
        findings.append(
            {
                "code": "SNAPSHOT_CATALOG_UNREADABLE",
                "count": 1,
                "message": "Snapshot catalog rows could not be read.",
            }
        )
        return {
            "diagnostics_schema_version": "1.0",
            "generated_at_utc": generated_at,
            "catalog_status": "UNAVAILABLE",
            "total_snapshot_count": 0,
            "snapshot_schema_version_counts": {},
            "validation_status_counts": {
                **validation_counts,
                "UNREADABLE": max(total, 1),
            },
            "valid_digest_count": 0,
            "invalid_or_digest_mismatched_count": 0,
            "unreadable_snapshot_count": max(total, 1),
            "incomplete_snapshot_count": 0,
            "unsupported_version_count": 0,
            "creation_time_range_utc": None,
            "retention_preview": retention,
            "findings": findings,
        }
    finally:
        connection.close()

    cutoff_dt = datetime.fromisoformat(retention["cutoff_utc"]) if retention is not None else None
    for row in rows:
        snapshot_id, created_at, schema_version, filters_raw, summary_raw, digest = row
        version_key = (
            schema_version
            if isinstance(schema_version, str) and _SCHEMA_VERSION_RE.fullmatch(schema_version)
            else "unrecognized"
        )
        schema_counts[version_key] = schema_counts.get(version_key, 0) + 1

        timestamp_value: datetime | None = None
        timestamp_state = "valid"
        if created_at is None or created_at == "":
            timestamp_state = "missing"
        else:
            try:
                parsed = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
                if parsed.tzinfo is None:
                    raise ValueError
                timestamp_value = parsed.astimezone(UTC)
                timestamps.append(timestamp_value)
            except (TypeError, ValueError):
                timestamp_state = "invalid"

        if schema_version == SUMMARY_SNAPSHOT_SCHEMA_VERSION and all(
            value is not None and value != "" for value in row
        ):
            try:
                digest_payload = {
                    "snapshot_id": snapshot_id,
                    "created_at_utc": created_at,
                    "schema_version": schema_version,
                    "filters": json.loads(filters_raw),
                    "summary": json.loads(summary_raw),
                }
                if isinstance(digest, str) and hmac.compare_digest(
                    _snapshot_digest(digest_payload), digest
                ):
                    valid_digest_count += 1
            except (TypeError, ValueError, json.JSONDecodeError):
                pass

        if any(value is None or value == "" for value in row):
            status = "INCOMPLETE"
        else:
            try:
                _snapshot_from_row(row)
                status = "VALID"
            except VerificationHistoryError as exc:
                message = str(exc).lower()
                if (
                    "unsupported snapshot schema version" in message
                    or "unsupported history schema" in message
                ):
                    status = "UNSUPPORTED_VERSION"
                elif "metadata is incomplete" in message:
                    status = "INCOMPLETE"
                else:
                    status = "INVALID"
            except Exception:
                status = "UNREADABLE"
        validation_counts[status] += 1

        if retention is not None:
            if timestamp_state == "missing":
                retention["timestamp_missing_count"] += 1
            elif timestamp_state == "invalid":
                retention["timestamp_invalid_count"] += 1
            elif timestamp_value is not None and timestamp_value < cutoff_dt:
                retention["older_snapshot_count"] += 1
                retention["older_validation_status_counts"][status] += 1

    if validation_counts["INVALID"]:
        findings.append(
            {
                "code": "SNAPSHOT_VALIDATION_FAILED",
                "count": validation_counts["INVALID"],
                "message": "One or more snapshots failed structural or digest validation.",
            }
        )
    for status, code, message in (
        ("UNREADABLE", "SNAPSHOT_UNREADABLE", "One or more snapshots could not be read."),
        (
            "UNSUPPORTED_VERSION",
            "SNAPSHOT_VERSION_UNSUPPORTED",
            "One or more snapshots use an unsupported schema version.",
        ),
        (
            "INCOMPLETE",
            "SNAPSHOT_METADATA_INCOMPLETE",
            "One or more snapshots have incomplete metadata.",
        ),
    ):
        if validation_counts[status]:
            findings.append({"code": code, "count": validation_counts[status], "message": message})
    if retention is not None and (
        retention["timestamp_missing_count"] or retention["timestamp_invalid_count"]
    ):
        findings.append(
            {
                "code": "RETENTION_TIMESTAMP_UNAVAILABLE",
                "count": retention["timestamp_missing_count"]
                + retention["timestamp_invalid_count"],
                "message": "Some snapshot timestamps cannot be used for the age preview.",
            }
        )
    return _snapshot_diagnostics_report(
        generated_at,
        len(rows),
        schema_counts,
        validation_counts,
        valid_digest_count,
        timestamps,
        retention,
        findings,
        catalog_status="AVAILABLE",
    )


def _snapshot_diagnostics_report(
    generated_at: str,
    total: int,
    schema_counts: dict[str, int],
    validation_counts: dict[str, int],
    valid_digest_count: int,
    timestamps: list[datetime],
    retention: dict[str, Any] | None,
    findings: list[dict[str, Any]],
    *,
    catalog_status: str,
) -> dict[str, Any]:
    date_range = (
        {"earliest": min(timestamps).isoformat(), "latest": max(timestamps).isoformat()}
        if timestamps
        else None
    )
    return {
        "diagnostics_schema_version": "1.0",
        "generated_at_utc": generated_at,
        "catalog_status": catalog_status,
        "total_snapshot_count": total,
        "snapshot_schema_version_counts": dict(sorted(schema_counts.items())),
        "validation_status_counts": validation_counts,
        "valid_digest_count": valid_digest_count,
        "invalid_or_digest_mismatched_count": validation_counts["INVALID"],
        "unreadable_snapshot_count": validation_counts["UNREADABLE"],
        "incomplete_snapshot_count": validation_counts["INCOMPLETE"],
        "unsupported_version_count": validation_counts["UNSUPPORTED_VERSION"],
        "creation_time_range_utc": date_range,
        "retention_preview": retention,
        "findings": findings,
    }


def render_snapshot_diagnostics_csv(report: dict[str, Any]) -> str:
    """Render diagnostics as deterministic normalized rows with no nested values."""
    output = io.StringIO(newline="")
    writer = csv.DictWriter(
        output,
        fieldnames=SNAPSHOT_DIAGNOSTICS_CSV_FIELDS,
        lineterminator="\n",
        extrasaction="raise",
    )
    writer.writeheader()
    version = report["diagnostics_schema_version"]
    generated = report["generated_at_utc"]

    def row(
        section: str, category: str = "", count: int | str = "", status: str = "", detail: str = ""
    ) -> None:
        writer.writerow(
            {
                "report_schema_version": version,
                "generated_at_utc": generated,
                "section": section,
                "category": category,
                "count": count,
                "status": status,
                "detail": detail,
            }
        )

    row("catalog", "snapshots", report["total_snapshot_count"], report["catalog_status"])
    for status, count in sorted(report["validation_status_counts"].items()):
        row("validation_status", status, count)
    for schema, count in sorted(report["snapshot_schema_version_counts"].items()):
        row("snapshot_schema_version", schema, count)
    for category in (
        "valid_digest_count",
        "invalid_or_digest_mismatched_count",
        "unreadable_snapshot_count",
        "incomplete_snapshot_count",
        "unsupported_version_count",
    ):
        row("validation_total", category, report[category])
    date_range = report["creation_time_range_utc"] or {}
    row("creation_time_range", "earliest", detail=date_range.get("earliest", ""))
    row("creation_time_range", "latest", detail=date_range.get("latest", ""))
    retention = report["retention_preview"]
    if retention is not None:
        row("retention", "older_than_days", retention["older_than_days"], retention["status"])
        row("retention", "cutoff_utc", detail=retention["cutoff_utc"])
        row("retention", "older_snapshot_count", retention["older_snapshot_count"])
        row("retention", "timestamp_missing_count", retention["timestamp_missing_count"])
        row("retention", "timestamp_invalid_count", retention["timestamp_invalid_count"])
        for status, count in sorted(retention["older_validation_status_counts"].items()):
            row("retention_validation_status", status, count)
    for finding in report["findings"]:
        row(
            "finding",
            finding["code"],
            finding.get("count", ""),
            detail=finding["message"],
        )
    return output.getvalue()


def _comparison_count(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value >= 0:
        return value
    if isinstance(value, str) and value.isdecimal():
        return int(value)
    return None


def _comparison_timestamp(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        return _timestamp(value)
    except VerificationHistoryError:
        return None


def _comparison_schema_version(value: Any) -> str | None:
    if isinstance(value, str) and _SCHEMA_VERSION_RE.fullmatch(value):
        return value
    return None


def _comparison_category(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,64}", value) is not None


def _add_report_consistency_issues(values: dict[str, Any], issues: list[str]) -> None:
    total = values.get("total_snapshot_count")
    statuses = {
        status: values.get(f"validation_status_counts.{status}")
        for status in ("VALID", "INVALID", "UNREADABLE", "UNSUPPORTED_VERSION", "INCOMPLETE")
    }
    if isinstance(total, int) and all(isinstance(value, int) for value in statuses.values()):
        if sum(statuses.values()) != total:
            issues.append("INCONSISTENT_VALIDATION_TOTALS")
    for report_field, status in (
        ("invalid_or_digest_mismatched_count", "INVALID"),
        ("unreadable_snapshot_count", "UNREADABLE"),
        ("unsupported_version_count", "UNSUPPORTED_VERSION"),
        ("incomplete_snapshot_count", "INCOMPLETE"),
    ):
        count = values.get(report_field)
        status_count = statuses.get(status)
        if isinstance(count, int) and isinstance(status_count, int) and count != status_count:
            issues.append("INCONSISTENT_VALIDATION_TOTALS")
    valid_digests = values.get("valid_digest_count")
    if isinstance(total, int) and isinstance(valid_digests, int) and valid_digests > total:
        issues.append("INCONSISTENT_DIGEST_TOTAL")


def _put_comparison_count(
    values: dict[str, Any], issues: list[str], field: str, value: Any
) -> None:
    parsed = _comparison_count(value)
    if parsed is None:
        issues.append(f"INVALID_COUNT:{field}")
    else:
        values[field] = parsed


def _normalize_diagnostics_json(report: Any) -> dict[str, Any]:
    issues: list[str] = []
    values: dict[str, Any] = {}
    if not isinstance(report, dict):
        raise VerificationHistoryError("Diagnostics JSON report must contain an object.")
    missing = SNAPSHOT_DIAGNOSTICS_REPORT_FIELDS - set(report)
    if missing:
        issues.extend(f"MISSING_FIELD:{field}" for field in sorted(missing))
    if set(report) - SNAPSHOT_DIAGNOSTICS_REPORT_FIELDS:
        issues.append("UNSUPPORTED_REPORT_FIELDS")
    raw_schema = report.get("diagnostics_schema_version")
    schema = _comparison_schema_version(raw_schema)
    if schema is None:
        issues.append("MISSING_OR_INVALID:diagnostics_schema_version")
    generated_at = _comparison_timestamp(report.get("generated_at_utc"))
    if generated_at is None:
        issues.append("INVALID_GENERATED_AT_UTC")

    for key in ("catalog_status",):
        value = report.get(key)
        if value in {"AVAILABLE", "UNAVAILABLE"}:
            values[key] = value
        else:
            issues.append(f"MISSING_OR_INVALID:{key}")
    for key in (
        "total_snapshot_count",
        "valid_digest_count",
        "invalid_or_digest_mismatched_count",
        "unreadable_snapshot_count",
        "incomplete_snapshot_count",
        "unsupported_version_count",
    ):
        if key in report:
            _put_comparison_count(values, issues, key, report[key])
    for group in ("snapshot_schema_version_counts", "validation_status_counts"):
        mapping = report.get(group)
        if isinstance(mapping, dict):
            for category, count in sorted(mapping.items(), key=lambda item: str(item[0])):
                if not _comparison_category(category):
                    issues.append(f"INVALID_CATEGORY:{group}")
                    continue
                _put_comparison_count(values, issues, f"{group}.{category}", count)
        elif group in report:
            issues.append(f"INVALID_MAPPING:{group}")
    for status in ("VALID", "INVALID", "UNREADABLE", "UNSUPPORTED_VERSION", "INCOMPLETE"):
        if f"validation_status_counts.{status}" not in values:
            issues.append(f"MISSING_CATEGORY:validation_status_counts.{status}")
    date_range = report.get("creation_time_range_utc")
    if date_range is None:
        values["creation_time_range_utc.earliest"] = None
        values["creation_time_range_utc.latest"] = None
    elif isinstance(date_range, dict):
        if set(date_range) != {"earliest", "latest"}:
            issues.append("INVALID_MAPPING:creation_time_range_utc")
        for key in ("earliest", "latest"):
            value = date_range.get(key)
            normalized = _comparison_timestamp(value) if value is not None else None
            if value is not None and normalized is None:
                issues.append(f"INVALID_TIMESTAMP:creation_time_range_utc.{key}")
            values[f"creation_time_range_utc.{key}"] = normalized
    elif "creation_time_range_utc" in report:
        issues.append("INVALID_MAPPING:creation_time_range_utc")

    retention = report.get("retention_preview")
    if retention is None:
        values["retention_preview.available"] = False
    elif isinstance(retention, dict):
        values["retention_preview.available"] = True
        if retention.get("status") in {"AVAILABLE", "UNAVAILABLE", "PENDING"}:
            values["retention_preview.status"] = retention["status"]
        else:
            issues.append("MISSING_OR_INVALID:retention_preview.status")
        for key in (
            "older_than_days",
            "older_snapshot_count",
            "timestamp_missing_count",
            "timestamp_invalid_count",
        ):
            if key in retention:
                _put_comparison_count(values, issues, f"retention_preview.{key}", retention[key])
            else:
                issues.append(f"MISSING_FIELD:retention_preview.{key}")
        cutoff = _comparison_timestamp(retention.get("cutoff_utc"))
        if cutoff is None:
            issues.append("MISSING_OR_INVALID:retention_preview.cutoff_utc")
        else:
            values["retention_preview.cutoff_utc"] = cutoff
        old_statuses = retention.get("older_validation_status_counts")
        if isinstance(old_statuses, dict):
            for category, count in sorted(old_statuses.items(), key=lambda item: str(item[0])):
                if isinstance(category, str) and category:
                    _put_comparison_count(
                        values, issues, f"retention_preview.status_counts.{category}", count
                    )
                else:
                    issues.append("INVALID_CATEGORY:retention_preview.status_counts")
        else:
            issues.append("MISSING_OR_INVALID:retention_preview.older_validation_status_counts")
    elif "retention_preview" in report:
        issues.append("INVALID_MAPPING:retention_preview")

    findings = report.get("findings")
    if isinstance(findings, list):
        seen: set[str] = set()
        for finding in findings:
            if not isinstance(finding, dict) or not isinstance(finding.get("code"), str):
                issues.append("INVALID_FINDING")
                continue
            code = finding["code"]
            if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", code) or code in seen:
                issues.append("INVALID_FINDING_CATEGORY")
                continue
            seen.add(code)
            values[f"findings.{code}.present"] = True
            if "count" in finding:
                _put_comparison_count(values, issues, f"findings.{code}.count", finding["count"])
    elif "findings" in report:
        issues.append("INVALID_MAPPING:findings")

    _add_report_consistency_issues(values, issues)
    return {
        "schema_version": schema if isinstance(schema, str) else None,
        "generated_at_utc": generated_at,
        "values": values,
        "issues": sorted(set(issues)),
    }


def _normalize_diagnostics_csv(text: str) -> dict[str, Any]:
    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    if reader.fieldnames is None:
        return {
            "schema_version": None,
            "generated_at_utc": None,
            "values": {},
            "issues": ["MISSING_CSV_HEADER"],
        }
    issues: list[str] = []
    expected = set(SNAPSHOT_DIAGNOSTICS_CSV_FIELDS)
    if len(reader.fieldnames) != len(set(reader.fieldnames)):
        issues.append("DUPLICATE_CSV_COLUMNS")
    missing_columns = expected - set(reader.fieldnames)
    if missing_columns:
        issues.extend(f"MISSING_CSV_COLUMN:{column}" for column in sorted(missing_columns))
    if set(reader.fieldnames) - expected:
        issues.append("UNSUPPORTED_CSV_COLUMNS")
    rows = list(reader)
    if not rows:
        issues.append("MISSING_CSV_ROWS")
    versions = {
        row.get("report_schema_version") for row in rows if row.get("report_schema_version")
    }
    timestamps = {
        _comparison_timestamp(row.get("generated_at_utc"))
        for row in rows
        if row.get("generated_at_utc")
    }
    if len(versions) != 1:
        issues.append("INCONSISTENT_REPORT_SCHEMA_VERSION")
    if len(timestamps) != 1 or None in timestamps:
        issues.append("INCONSISTENT_OR_INVALID_GENERATED_AT_UTC")
    raw_schema = next(iter(versions)) if len(versions) == 1 else None
    schema = _comparison_schema_version(raw_schema)
    if raw_schema is not None and schema is None:
        issues.append("INVALID_REPORT_SCHEMA_VERSION")
    generated_at = (
        next(iter(timestamps)) if len(timestamps) == 1 and None not in timestamps else None
    )
    values: dict[str, Any] = {}
    seen: set[str] = set()

    def add_count(path: str, raw: str | None) -> None:
        if path in seen:
            issues.append(f"DUPLICATE_CSV_CATEGORY:{path}")
        seen.add(path)
        _put_comparison_count(values, issues, path, raw)

    for row in rows:
        if None in row:
            issues.append("MALFORMED_CSV_ROW")
            continue
        section = row.get("section")
        category = row.get("category") or ""
        count = row.get("count")
        status = row.get("status") or ""
        detail = row.get("detail") or ""
        if section == "catalog" and category == "snapshots":
            if status in {"AVAILABLE", "UNAVAILABLE"}:
                values["catalog_status"] = status
            else:
                issues.append("MISSING_OR_INVALID:catalog_status")
            add_count("total_snapshot_count", count)
        elif section == "validation_status":
            if category in {"VALID", "INVALID", "UNREADABLE", "UNSUPPORTED_VERSION", "INCOMPLETE"}:
                add_count(f"validation_status_counts.{category}", count)
            else:
                issues.append("INVALID_CATEGORY:validation_status")
        elif section == "snapshot_schema_version":
            if _comparison_category(category):
                add_count(f"snapshot_schema_version_counts.{category}", count)
            else:
                issues.append("INVALID_CATEGORY:snapshot_schema_version")
        elif section == "validation_total":
            if category in {
                "valid_digest_count",
                "invalid_or_digest_mismatched_count",
                "unreadable_snapshot_count",
                "incomplete_snapshot_count",
                "unsupported_version_count",
            }:
                add_count(category, count)
            else:
                issues.append("INVALID_CATEGORY:validation_total")
        elif section == "creation_time_range":
            path = f"creation_time_range_utc.{category}"
            if category not in {"earliest", "latest"}:
                issues.append("INVALID_CSV_CATEGORY:creation_time_range")
                continue
            if path in seen:
                issues.append(f"DUPLICATE_CSV_CATEGORY:{path}")
            seen.add(path)
            parsed = _comparison_timestamp(detail) if detail else None
            if detail and parsed is None:
                issues.append(f"INVALID_TIMESTAMP:{path}")
            values[path] = parsed
        elif section == "retention":
            values["retention_preview.available"] = True
            if category == "older_than_days":
                add_count("retention_preview.older_than_days", count)
                if status in {"AVAILABLE", "UNAVAILABLE", "PENDING"}:
                    values["retention_preview.status"] = status
                else:
                    issues.append("MISSING_OR_INVALID:retention_preview.status")
            elif category == "cutoff_utc":
                parsed = _comparison_timestamp(detail)
                if parsed is None:
                    issues.append("INVALID_TIMESTAMP:retention_preview.cutoff_utc")
                else:
                    values["retention_preview.cutoff_utc"] = parsed
            elif category in {
                "older_snapshot_count",
                "timestamp_missing_count",
                "timestamp_invalid_count",
            }:
                add_count(f"retention_preview.{category}", count)
            else:
                issues.append("INVALID_CSV_CATEGORY:retention")
        elif section == "retention_validation_status":
            add_count(f"retention_preview.status_counts.{category}", count)
        elif section == "finding":
            if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", category):
                issues.append("INVALID_FINDING_CATEGORY")
                continue
            path = f"findings.{category}.present"
            if path in seen:
                issues.append(f"DUPLICATE_CSV_CATEGORY:{path}")
            seen.add(path)
            values[path] = True
            if count:
                add_count(f"findings.{category}.count", count)
        else:
            issues.append("UNSUPPORTED_CSV_SECTION")

    if "retention_preview.available" not in values:
        values["retention_preview.available"] = False
    elif values["retention_preview.available"]:
        retention_required = {
            "retention_preview.status",
            "retention_preview.older_than_days",
            "retention_preview.cutoff_utc",
            "retention_preview.older_snapshot_count",
            "retention_preview.timestamp_missing_count",
            "retention_preview.timestamp_invalid_count",
        }
        for path in sorted(retention_required - set(values)):
            issues.append(f"MISSING_CSV_VALUE:{path}")
        for status in ("VALID", "INVALID", "UNREADABLE", "UNSUPPORTED_VERSION", "INCOMPLETE"):
            path = f"retention_preview.status_counts.{status}"
            if path not in values:
                issues.append(f"MISSING_CSV_VALUE:{path}")
    required_paths = {
        "catalog_status",
        "total_snapshot_count",
        "creation_time_range_utc.earliest",
        "creation_time_range_utc.latest",
    }
    required_paths.update(
        f"validation_status_counts.{status}"
        for status in ("VALID", "INVALID", "UNREADABLE", "UNSUPPORTED_VERSION", "INCOMPLETE")
    )
    required_paths.update(
        (
            "valid_digest_count",
            "invalid_or_digest_mismatched_count",
            "unreadable_snapshot_count",
            "incomplete_snapshot_count",
            "unsupported_version_count",
        )
    )
    for path in sorted(required_paths - set(values)):
        issues.append(f"MISSING_CSV_VALUE:{path}")
    _add_report_consistency_issues(values, issues)
    return {
        "schema_version": schema,
        "generated_at_utc": generated_at,
        "values": values,
        "issues": sorted(set(issues)),
    }


def _load_diagnostics_report(path: str | Path) -> dict[str, Any]:
    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8-sig")
    except OSError as exc:
        # Avoid echoing operating-system exceptions, which can contain full local paths.
        raise VerificationHistoryError("Cannot read diagnostics report.") from exc
    except UnicodeDecodeError as exc:
        raise VerificationHistoryError("Diagnostics report must use UTF-8 encoding.") from exc
    if source.suffix.lower() == ".json" or text.lstrip().startswith("{"):
        try:
            normalized = _normalize_diagnostics_json(json.loads(text))
        except json.JSONDecodeError as exc:
            raise VerificationHistoryError(
                f"Malformed diagnostics JSON report at line {exc.lineno}, column {exc.colno}."
            ) from exc
        report_format = "json"
    elif source.suffix.lower() == ".csv" or text.lstrip().startswith(
        ",".join(SNAPSHOT_DIAGNOSTICS_CSV_FIELDS)
    ):
        try:
            normalized = _normalize_diagnostics_csv(text)
        except csv.Error as exc:
            raise VerificationHistoryError("Malformed diagnostics CSV structure.") from exc
        report_format = "csv"
    else:
        raise VerificationHistoryError("Diagnostics report format must be JSON or CSV.")
    normalized["source"] = {
        "filename": source.name,
        "format": report_format,
        "report_schema_version": normalized["schema_version"],
    }
    return normalized


def compare_snapshot_diagnostics_reports(
    first_path: str | Path,
    second_path: str | Path,
    *,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Compare exported diagnostics offline, returning only allowlisted scalar values."""
    first = _load_diagnostics_report(first_path)
    second = _load_diagnostics_report(second_path)
    generated = _timestamp(generated_at_utc)
    compatibility_findings = []
    for label, report in (("report_a", first), ("report_b", second)):
        if report["schema_version"] != "1.0":
            compatibility_findings.append({"code": "UNSUPPORTED_SCHEMA_VERSION", "report": label})
        for issue in report["issues"]:
            code, separator, field = issue.partition(":")
            finding = {"code": code, "report": label}
            if separator and re.fullmatch(r"[A-Za-z0-9._-]{1,128}", field):
                finding["field"] = field
            compatibility_findings.append(finding)
    if compatibility_findings:
        return {
            "comparison_schema_version": "1.0",
            "generated_at_utc": generated,
            "compatibility_status": "INCOMPATIBLE",
            "result_status": "INCOMPATIBLE",
            "sources": {"report_a": first["source"], "report_b": second["source"]},
            "compatibility_findings": sorted(
                compatibility_findings,
                key=lambda finding: (finding["report"], finding["code"], finding.get("field", "")),
            ),
            "counts": {"added": 0, "removed": 0, "changed": 0, "unchanged": 0, "unavailable": 0},
            "added": [],
            "removed": [],
            "changed": [],
            "unchanged": [],
            "unavailable": [],
        }

    before, after = first["values"], second["values"]
    added: list[dict[str, Any]] = []
    removed: list[dict[str, Any]] = []
    changed: list[dict[str, Any]] = []
    unchanged: list[dict[str, Any]] = []
    unavailable: list[dict[str, Any]] = []
    for field in sorted(set(before) | set(after)):
        if field not in before:
            added.append({"field": field, "value": after[field]})
        elif field not in after:
            removed.append({"field": field, "value": before[field]})
        elif before[field] is None or after[field] is None:
            unavailable.append(
                {
                    "field": field,
                    "before": before[field],
                    "after": after[field],
                    "reason": "value_unavailable_in_one_or_both_reports",
                }
            )
        elif before[field] == after[field]:
            unchanged.append({"field": field, "value": before[field]})
        else:
            changed.append({"field": field, "before": before[field], "after": after[field]})
    counts = {
        "added": len(added),
        "removed": len(removed),
        "changed": len(changed),
        "unchanged": len(unchanged),
        "unavailable": len(unavailable),
    }
    if unavailable:
        result_status = "PARTIAL"
    elif added or removed or changed:
        result_status = "DIFFERENT"
    else:
        result_status = "IDENTICAL"
    return {
        "comparison_schema_version": "1.0",
        "generated_at_utc": generated,
        "compatibility_status": "COMPATIBLE",
        "result_status": result_status,
        "sources": {"report_a": first["source"], "report_b": second["source"]},
        "compatibility_findings": [],
        "counts": counts,
        "added": added,
        "removed": removed,
        "changed": changed,
        "unchanged": unchanged,
        "unavailable": unavailable,
    }


SNAPSHOT_COMPARISON_CSV_FIELDS = (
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


def _comparison_rows(report: dict[str, Any]) -> list[dict[str, Any]]:
    metadata = {
        "comparison_schema_version": report["comparison_schema_version"],
        "generated_at_utc": report["generated_at_utc"],
        "report_a_filename": report["sources"]["report_a"]["filename"],
        "report_a_format": report["sources"]["report_a"]["format"],
        "report_a_schema_version": report["sources"]["report_a"]["report_schema_version"],
        "report_b_filename": report["sources"]["report_b"]["filename"],
        "report_b_format": report["sources"]["report_b"]["format"],
        "report_b_schema_version": report["sources"]["report_b"]["report_schema_version"],
        "compatibility_status": report["compatibility_status"],
        "result_status": report["result_status"],
    }
    rows = []
    for change_type in ("added", "removed", "changed", "unchanged", "unavailable"):
        for item in report[change_type]:
            field = item["field"]
            rows.append(
                {
                    **metadata,
                    "section": field.split(".", 1)[0],
                    "field": field,
                    "change_type": change_type,
                    "before": item.get("before"),
                    "after": item.get("after"),
                    "value": item.get("value"),
                    "reason": item.get("reason", ""),
                    "finding_code": "",
                    "finding_report": "",
                }
            )
    for item in report["compatibility_findings"]:
        rows.append(
            {
                **metadata,
                "section": "compatibility",
                "field": item.get("field", ""),
                "change_type": "incompatible",
                "before": "",
                "after": "",
                "value": "",
                "reason": "",
                "finding_code": item["code"],
                "finding_report": item["report"],
            }
        )
    return rows


def render_snapshot_comparison_csv(report: dict[str, Any]) -> str:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=SNAPSHOT_COMPARISON_CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(_comparison_rows(report))
    return output.getvalue()


def render_snapshot_comparison_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Snapshot diagnostics comparison",
        "",
        f"- Generated (UTC): `{report['generated_at_utc']}`",
        f"- Compatibility: **{report['compatibility_status']}**",
        f"- Result: **{report['result_status']}**",
        "",
        "| Type | Field / reason | Before | After / value |",
        "| --- | --- | --- | --- |",
    ]
    for row in _comparison_rows(report):
        if row["finding_code"]:
            kind = "incompatible"
            field = f"{row['finding_code']} ({row['finding_report']}) {row['field']}"
        else:
            kind = row["change_type"]
            field = row["field"] + (f" — {row['reason']}" if row["reason"] else "")
        before = "" if row["before"] is None else str(row["before"])
        after = row["after"] if row["after"] is not None else row["value"]
        lines.append(
            "| "
            + " | ".join(
                str(value).replace("|", "\\|").replace("\n", " ")
                for value in (kind, field, before, "" if after is None else after)
            )
            + " |"
        )
    return "\n".join(lines) + "\n"


def check_verification_history_integrity(
    path: str | Path,
    *,
    result: str | None = None,
    from_utc: str | None = None,
    to_utc: str | None = None,
) -> dict[str, Any]:
    """Compare summary-service aggregates with a fresh read of matching metadata."""
    clause, params, start, end = _history_filter_clause(
        result=result, from_utc=from_utc, to_utc=to_utc
    )
    try:
        summary = summarize_verification_history(
            path, result=result, from_utc=from_utc, to_utc=to_utc
        )
        connection = _open_store(path, create=False)
        try:
            rows = connection.execute(
                "SELECT timestamp_utc, result, export_format FROM verification_history" + clause,
                params,
            ).fetchall()
        finally:
            connection.close()
    except (VerificationHistoryError, sqlite3.DatabaseError):
        return {
            "integrity_report_schema_version": INTEGRITY_REPORT_SCHEMA_VERSION,
            "status": "INDETERMINATE",
            "filters": {"result": result, "from_utc": start, "to_utc": end},
            "records_checked": None,
            "findings": [
                {
                    "code": "HISTORY_UNAVAILABLE",
                    "message": "History storage is missing, unreadable, corrupted, or unsupported.",
                }
            ],
            "summary": None,
            "recomputed_summary": None,
        }

    status_counts = {value: 0 for value in _RESULT_ORDER}
    format_counts: dict[str, int] = {}
    missing_format_count = 0
    timestamps: list[datetime] = []
    unavailable_fields: set[str] = set()
    for timestamp_value, result_value, format_value in rows:
        if result_value not in status_counts:
            unavailable_fields.add("result")
        else:
            status_counts[result_value] += 1
        try:
            parsed_timestamp = datetime.fromisoformat(str(timestamp_value).replace("Z", "+00:00"))
            if parsed_timestamp.tzinfo is None:
                raise ValueError
            timestamps.append(parsed_timestamp.astimezone(UTC))
        except (TypeError, ValueError):
            unavailable_fields.add("timestamp_utc")
        if format_value is None:
            missing_format_count += 1
        elif format_value in _FORMATS:
            format_counts[format_value] = format_counts.get(format_value, 0) + 1
        else:
            unavailable_fields.add("export_format")

    ordered_formats = dict(sorted(format_counts.items()))
    actual_range = (
        {"from": min(timestamps).isoformat(), "to": max(timestamps).isoformat()}
        if timestamps and "timestamp_utc" not in unavailable_fields
        else None
    )
    recomputed = {
        "history_schema_version": HISTORY_SCHEMA_VERSION,
        "filters": {"result": result, "from_utc": start, "to_utc": end},
        "total_records": len(rows),
        "result_counts": status_counts,
        "format_counts": ordered_formats,
        "missing_format_count": missing_format_count,
        "date_range_utc": actual_range,
    }
    findings: list[dict[str, Any]] = []
    if unavailable_fields:
        findings.append(
            {
                "code": "INSUFFICIENT_METADATA",
                "fields": sorted(unavailable_fields),
                "message": "Matching rows contain missing or unsupported integrity metadata.",
            }
        )
        status = "INDETERMINATE"
    else:
        if summary.get("history_schema_version") != HISTORY_SCHEMA_VERSION:
            findings.append(
                {
                    "code": "HISTORY_SCHEMA_VERSION_MISMATCH",
                    "field": "history_schema_version",
                    "summary_value": summary.get("history_schema_version"),
                    "recomputed_value": HISTORY_SCHEMA_VERSION,
                }
            )
        expected_filters = {"result": result, "from_utc": start, "to_utc": end}
        if summary.get("filters") != expected_filters:
            findings.append(
                {
                    "code": "FILTERS_MISMATCH",
                    "field": "filters",
                    "summary_value": summary.get("filters"),
                    "recomputed_value": expected_filters,
                }
            )
        compared_fields = (
            "total_records",
            "result_counts",
            "format_counts",
            "missing_format_count",
            "date_range_utc",
        )
        for field in compared_fields:
            if summary.get(field) != recomputed[field]:
                findings.append(
                    {
                        "code": f"{field.upper()}_MISMATCH",
                        "field": field,
                        "summary_value": summary.get(field),
                        "recomputed_value": recomputed[field],
                    }
                )
        status = "INCONSISTENT" if findings else "CONSISTENT"

    return {
        "integrity_report_schema_version": INTEGRITY_REPORT_SCHEMA_VERSION,
        "status": status,
        "filters": {"result": result, "from_utc": start, "to_utc": end},
        "records_checked": len(rows),
        "findings": findings,
        "summary": summary,
        "recomputed_summary": recomputed,
    }


def inspect_verification_history(path: str | Path, verification_id: str) -> dict[str, Any]:
    """Retrieve one metadata-only verification result by ID."""
    connection = _open_store(path, create=False)
    try:
        row = connection.execute(
            f"SELECT {', '.join(_COLUMNS)} FROM verification_history WHERE verification_id = ?",
            (verification_id,),
        ).fetchone()
    except sqlite3.DatabaseError as exc:
        raise VerificationHistoryError(f"Cannot read verification history: {exc}") from exc
    finally:
        connection.close()
    if row is None:
        raise VerificationHistoryError(f"Verification record not found: {verification_id}")
    return {
        "history_schema_version": HISTORY_SCHEMA_VERSION,
        "record": dict(zip(_COLUMNS, row, strict=True)),
    }


def render_history_json(report: dict[str, Any]) -> str:
    """Serialize a report deterministically, independent of dictionary insertion order."""
    return json.dumps(report, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def render_history_csv(report: dict[str, Any]) -> str:
    """Render deterministic metadata-only summary rows using stable columns and LF endings."""
    output = io.StringIO(newline="")
    writer = csv.DictWriter(
        output, fieldnames=SUMMARY_CSV_FIELDS, lineterminator="\n", extrasaction="raise"
    )
    writer.writeheader()
    filters = report["filters"]
    date_range = report["date_range_utc"] or {}
    shared = {
        "history_schema_version": report["history_schema_version"],
        "filter_result": filters["result"] or "",
        "filter_from_utc": filters["from_utc"] or "",
        "filter_to_utc": filters["to_utc"] or "",
        "total_records": report["total_records"],
        "missing_format_count": report["missing_format_count"],
        "date_range_from_utc": date_range.get("from") or "",
        "date_range_to_utc": date_range.get("to") or "",
    }
    writer.writerow({**shared, "row_type": "summary"})
    for status in _RESULT_ORDER:
        writer.writerow(
            {
                "row_type": "result",
                "result": status,
                "result_count": report["result_counts"][status],
            }
        )
    for export_format, count in sorted(report["format_counts"].items()):
        writer.writerow(
            {"row_type": "format", "export_format": export_format, "format_count": count}
        )
    return output.getvalue()


def history_cli_main(argv: list[str]) -> int:
    """CLI for listing and inspecting local verification history."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(prog="verify_audit_export.py history")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="List saved verification results")
    listing.add_argument("--store", required=True, type=Path)
    listing.add_argument("--result", choices=sorted(_RESULTS))
    listing.add_argument("--from-utc")
    listing.add_argument("--to-utc")
    listing.add_argument("--limit", type=int, default=50)
    listing.add_argument("--offset", type=int, default=0)
    summary = commands.add_parser("summary", help="Summarize matching verification results")
    summary.add_argument("--store", required=True, type=Path)
    summary.add_argument("--result", choices=sorted(_RESULTS))
    summary.add_argument("--from-utc")
    summary.add_argument("--to-utc")
    summary.add_argument("--format", choices=("json", "csv"), default="json")
    summary.add_argument("--output", type=Path, help="Write the summary to a UTF-8 file")
    integrity = commands.add_parser(
        "check", help="Check summary consistency against stored metadata"
    )
    integrity.add_argument("--store", required=True, type=Path)
    integrity.add_argument("--result", choices=sorted(_RESULTS))
    integrity.add_argument("--from-utc")
    integrity.add_argument("--to-utc")
    detail = commands.add_parser("show", help="Inspect one saved verification result")
    detail.add_argument("verification_id")
    detail.add_argument("--store", required=True, type=Path)
    snapshot = commands.add_parser("snapshot", help="Create and save a summary snapshot")
    snapshot.add_argument("--store", required=True, type=Path)
    snapshot.add_argument("--result", choices=sorted(_RESULTS))
    snapshot.add_argument("--from-utc")
    snapshot.add_argument("--to-utc")
    snapshots = commands.add_parser("snapshots", help="List, inspect, or compare saved snapshots")
    snapshot_commands = snapshots.add_subparsers(dest="snapshot_command", required=True)
    snapshot_list = snapshot_commands.add_parser("list", help="List saved summary snapshots")
    snapshot_list.add_argument("--store", required=True, type=Path)
    snapshot_list.add_argument("--limit", type=int, default=50)
    snapshot_list.add_argument("--offset", type=int, default=0)
    snapshot_show = snapshot_commands.add_parser("show", help="Inspect and verify one snapshot")
    snapshot_show.add_argument("snapshot_id")
    snapshot_show.add_argument("--store", required=True, type=Path)
    snapshot_compare = snapshot_commands.add_parser("compare", help="Compare compatible snapshots")
    snapshot_compare.add_argument("first_id")
    snapshot_compare.add_argument("second_id")
    snapshot_compare.add_argument("--store", required=True, type=Path)
    snapshot_diagnostics = snapshot_commands.add_parser(
        "diagnostics", help="Diagnose snapshot storage without changing it"
    )
    snapshot_diagnostics.add_argument("--store", required=True, type=Path)
    snapshot_diagnostics.add_argument("--older-than-days", type=int)
    snapshot_diagnostics.add_argument("--format", choices=("json", "csv"), default="json")
    snapshot_diagnostics.add_argument("--output", type=Path)
    snapshot_report_compare = snapshot_commands.add_parser(
        "compare-reports", help="Compare two exported diagnostics reports offline"
    )
    snapshot_report_compare.add_argument("report_a", type=Path)
    snapshot_report_compare.add_argument("report_b", type=Path)
    snapshot_report_compare.add_argument(
        "--format", choices=("json", "csv", "markdown"), default="json"
    )
    snapshot_report_compare.add_argument("--output", type=Path)
    try:
        args = parser.parse_args(argv)
        if args.command == "snapshots" and args.snapshot_command == "compare-reports":
            report = compare_snapshot_diagnostics_reports(args.report_a, args.report_b)
            if args.format == "csv":
                output = render_snapshot_comparison_csv(report)
            elif args.format == "markdown":
                output = render_snapshot_comparison_markdown(report)
            else:
                output = render_history_json(report)
            if args.output is not None:
                if args.output.exists():
                    raise OSError(f"Output file already exists: {args.output}")
                with args.output.open("x", encoding="utf-8", newline="") as output_file:
                    output_file.write(output)
            elif args.format == "csv":
                sys.stdout.buffer.write(output.encode("utf-8"))
            else:
                print(output, end="")
            return 1 if report["compatibility_status"] == "INCOMPATIBLE" else 0
        if args.command == "list":
            report = list_verification_history(
                args.store,
                result=args.result,
                from_utc=args.from_utc,
                to_utc=args.to_utc,
                limit=args.limit,
                offset=args.offset,
            )
        elif args.command == "summary":
            report = summarize_verification_history(
                args.store,
                result=args.result,
                from_utc=args.from_utc,
                to_utc=args.to_utc,
            )
        elif args.command == "check":
            report = check_verification_history_integrity(
                args.store,
                result=args.result,
                from_utc=args.from_utc,
                to_utc=args.to_utc,
            )
        elif args.command == "show":
            report = inspect_verification_history(args.store, args.verification_id)
        elif args.command == "snapshot":
            report = create_verification_history_summary_snapshot(
                args.store, result=args.result, from_utc=args.from_utc, to_utc=args.to_utc
            )
        elif args.command == "snapshots":
            if args.snapshot_command == "list":
                report = list_verification_history_summary_snapshots(
                    args.store, limit=args.limit, offset=args.offset
                )
            elif args.snapshot_command == "show":
                report = inspect_verification_history_summary_snapshot(args.store, args.snapshot_id)
            elif args.snapshot_command == "compare":
                report = compare_verification_history_summary_snapshots(
                    args.store, args.first_id, args.second_id
                )
            else:
                report = diagnose_verification_history_summary_snapshots(
                    args.store, older_than_days=args.older_than_days
                )
        else:
            raise VerificationHistoryError("Unknown history command.")
        if args.command == "check":
            print(render_history_json(report), end="")
            return {"CONSISTENT": 0, "INCONSISTENT": 1, "INDETERMINATE": 2}[report["status"]]
        if args.command == "snapshots" and args.snapshot_command == "compare":
            print(render_history_json(report), end="")
            return 0 if report["status"] == "COMPARED" else 1
        if args.command == "snapshots" and args.snapshot_command == "diagnostics":
            output = (
                render_snapshot_diagnostics_csv(report)
                if args.format == "csv"
                else render_history_json(report)
            )
            if args.output is not None:
                if args.output.exists():
                    raise OSError(f"Output file already exists: {args.output}")
                with args.output.open("x", encoding="utf-8", newline="") as output_file:
                    output_file.write(output)
            elif args.format == "csv":
                sys.stdout.buffer.write(output.encode("utf-8"))
            else:
                print(output, end="")
            return 0 if report["catalog_status"] == "AVAILABLE" else 2
        output = (
            render_history_csv(report)
            if args.command == "summary" and args.format == "csv"
            else render_history_json(report)
        )
        if args.command == "summary" and args.output is not None:
            args.output.write_text(output, encoding="utf-8", newline="")
            print(f"Summary written to: {args.output}")
        elif args.command == "summary" and args.format == "csv":
            sys.stdout.buffer.write(output.encode("utf-8"))
        else:
            print(output, end="")
        return 0
    except VerificationHistoryError as exc:
        print(f"History error: {exc}", file=sys.stderr)
        return 3
    except OSError as exc:
        print(f"History output error: {exc}", file=sys.stderr)
        return 3
