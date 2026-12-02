# Evaluation audit evidence export

V8.7 adds read-only exports for the V8.6 local policy-evaluation audit trail. Exports reuse the same exact-match and inclusive UTC date filters as audit history, and include every matching row rather than the current dashboard page.

## API

- `GET /ml-experiments/policy-audit/export.json`
- `GET /ml-experiments/policy-audit/export.csv`
- `GET /ml-experiments/policy-audit/export.manifest.json?export_format=json|csv`

Both endpoints accept optional `policy_id`, `policy_version`, `experiment_id`, `outcome`, `execution_source`, `created_from_utc`, and `created_to_utc` filters. Date bounds must be ordered, UTC-aware ISO timestamps. Invalid ranges return HTTP 422. Results sort by timestamp descending and audit ID ascending for timestamp ties. JSON uses a stable record ordering; its generation timestamp naturally differs between export requests.

The JSON document includes `export_schema_version`, `generated_at_utc`, `applied_filters`, `record_count`, and `records`. Each record contains allowlisted audit/run/event identifiers, experiment and policy references when available, timestamp, execution source, outcome, local digest, verification status/reasons, and selected synthetic provenance fields. Unknown event properties are excluded. Missing/malformed event JSON is represented with available linked-run metadata and `UNVERIFIABLE` status rather than copied verbatim.

The CSV uses fixed columns. Its first data row has `row_type=metadata` and contains the export schema version, generation time, canonical filter JSON, and record count. Remaining rows have `row_type=audit_record`; an empty export still contains the header and metadata row.

The existing dashboard audit filters control both downloads. “Prepare complete filtered audit exports” requests the JSON and CSV files with filters only; the visible history `limit` and `offset` are deliberately omitted.

## Offline manifest and CLI verification (V8.8)

The dashboard prepares a separate manifest for each exact JSON/CSV response it downloads, then offers all four files: export JSON, JSON manifest, export CSV, and CSV manifest. The API manifest endpoint uses the same filters and returns a downloadable manifest for `export_format=json` or `export_format=csv`. When requesting an API export and manifest separately, use the same filters; if matching records change between requests, verification reports a mismatch. The dashboard-generated manifests are based directly on the downloaded bytes.

Example file pairs and commands:

```powershell
python scripts/verify_audit_export.py policy-evaluation-audit.json policy-evaluation-audit.json.manifest.json
python scripts/verify_audit_export.py policy-evaluation-audit.csv policy-evaluation-audit.csv.manifest.json
```

The verifier reads only local files and uses the standard library. Without `--save-history`, it does not start FastAPI/Streamlit, open SQLite, or access the network. It exits `0` for `VALID`, `1` for `INVALID`, and `2` for `UNSUPPORTED`; it prints the status and a concise reason. Malformed files/manifests, mismatched filters/counts, and record digest changes are invalid. Unknown manifest/export schema versions, format, or canonicalization versions are unsupported.

### Canonical records digest

JSON and CSV records are first parsed into the same privacy-allowlisted record objects. The ordered `records` array is serialized as UTF-8 with recursively sorted object keys, compact separators, unescaped Unicode, and non-finite numbers rejected. This is equivalent to `json.dumps(records, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")`. Array order is preserved. The manifest stores lowercase SHA-256 of those bytes and identifies this rule as `json-sort-keys-compact-utf8-v1`. CSV quoting, line endings, and JSON indentation do not affect the digest; changing a record or record order does.

The manifest includes `manifest_schema_version`, `export_format`, `canonicalization`, `generated_at_utc`, `record_count`, `applied_filters`, and `records_sha256`. Its timestamp is not included in the records digest. Verification also checks the manifest format, filter metadata, schema, and count against the export.

## Integrity and data boundaries

Exported digest strings preserve V8.6 verification semantics and values; exports do not regenerate, update, or repair stored events or digests. `VERIFIED`, `INVALID`, and `UNVERIFIABLE` remain distinct. A local digest supports consistency checks but is neither cryptographic authenticity nor tamper-proof storage; a privileged database operator could rewrite both an event and its digest.

The exporter emits an explicit field allowlist and does not serialize entire run reports or raw event dictionaries. It does not export chat messages, request bodies, credentials, personal data, or sensitive headers. The reports cover synthetic ML policy evaluations only; official MinTIC descriptive connectivity data is not included.

An offline `VALID` result checks only that the current export records match the adjacent manifest under the documented canonicalization. It is not a signature, proof of origin, or tamper-proof guarantee: someone able to replace both files can also replace the manifest digest.

## Local verification history (V8.9)

Saving is opt-in. Add `--save-history PATH.sqlite` to a verification to persist one local history row:

```powershell
python scripts/verify_audit_export.py policy-evaluation-audit.json policy-evaluation-audit.json.manifest.json --save-history verification-history.sqlite
python scripts/verify_audit_export.py history list --store verification-history.sqlite --result VALID --limit 25 --offset 0
python scripts/verify_audit_export.py history list --store verification-history.sqlite --from-utc 2026-11-01T00:00:00Z --to-utc 2026-11-30T23:59:59Z
python scripts/verify_audit_export.py history summary --store verification-history.sqlite --from-utc 2026-11-01T00:00:00Z --result VALID
python scripts/verify_audit_export.py history show VERIFICATION_ID --store verification-history.sqlite
```

`history summary` accepts `--result`, `--from-utc`, and `--to-utc`; it aggregates every matching row without pagination. Its deterministic JSON fields are `history_schema_version`, `filters`, `total_records`, `result_counts`, `format_counts`, `missing_format_count`, and `date_range_utc` (`null` when no rows match). Result counts always include all three statuses. Format counts omit unknown/null formats, which are reported separately. This summary is metadata only: counts do not measure model quality, WiFi performance, or service reliability. Summary/list/detail use SQLite read-only mode.

History JSON has a fixed schema, sorted object keys, and stable ordering by verification time descending then ID ascending; `limit`/`offset` provide stable pagination. Rows contain only the verification ID and time, export basename and format, manifest schema version, record count, digest, and result. Exported record contents are never copied into SQLite or history reports. The normal verification command remains stateless unless `--save-history` is supplied. History inspection errors return exit code `3`. Listing requires an existing store; a missing, corrupted, or unsupported SQLite store produces a clear error and is never silently recreated, reset, or migrated. History is local metadata and is not an additional audit-event system.

The export history relates to synthetic ML policy evaluation evidence only and does not include official MinTIC descriptive records.

## Summary CSV output (V8.11)

`history summary` continues to emit deterministic JSON to standard output by default. Select CSV explicitly, and optionally write either format to a UTF-8 file:

```powershell
python scripts/verify_audit_export.py history summary --store verification-history.sqlite
python scripts/verify_audit_export.py history summary --store verification-history.sqlite --format csv
python scripts/verify_audit_export.py history summary --store verification-history.sqlite --result INVALID --from-utc 2026-11-01T00:00:00Z --format csv --output verification-summary.csv
```

CSV uses UTF-8 without a byte-order mark, LF line endings, a fixed column order, and `\n` as the record terminator. It contains one `summary` row, three `result` rows in `VALID`, `INVALID`, `UNSUPPORTED` order, then one `format` row per available format in alphabetical order. Missing optional values are empty cells; numeric zero counts are written as `0`.

| Column | Meaning |
| --- | --- |
| `row_type` | `summary`, `result`, or `format` row kind |
| `history_schema_version` | Existing history schema, on the summary row |
| `filter_result`, `filter_from_utc`, `filter_to_utc` | Filters applied to the summary |
| `total_records` | Number of verification rows matching the filters |
| `result` | One status on each result row |
| `result_count` | Count for that status |
| `export_format` | One available export format on each format row |
| `format_count` | Count for that format |
| `missing_format_count` | Matching rows without format metadata |
| `date_range_from_utc`, `date_range_to_utc` | Earliest and latest matching verification timestamps; empty if none match |

The same summary service and filters supply JSON and CSV, so their totals and group counts agree. CSV contains aggregate verification metadata only; it never includes filenames, evidence records, or sensitive fields. These counts describe local verification outcomes only, not authenticity, model quality, WiFi performance, or operational reliability. An unsupported `--format` is rejected by the CLI; output-file failures return exit code `3`.

## Verification-history summary integrity check (V8.12)

Use `history check` to compare the existing summary service output with a fresh recomputation over the same matching metadata. It is read-only, runs offline, and accepts the same result/date filters:

```powershell
python scripts/verify_audit_export.py history check --store verification-history.sqlite
python scripts/verify_audit_export.py history check --store verification-history.sqlite --result VALID --from-utc 2026-11-01T00:00:00Z --to-utc 2026-11-30T23:59:59Z
```

The command always emits deterministic JSON. `CONSISTENT` (exit `0`) means total, result/format counts, missing-format count, date range, schema and filters agree between the summary service and the recomputed view. `INCONSISTENT` (exit `1`) includes findings such as a count or date-boundary mismatch. `INDETERMINATE` (exit `2`) means storage is unavailable or matching rows contain insufficient/unsupported metadata. Invalid filters and CLI usage errors return nonzero CLI errors; history storage is not repaired or changed.

Example `CONSISTENT` report (other fields are abbreviated here):

```json
{
  "integrity_report_schema_version": "1.0",
  "status": "CONSISTENT",
  "filters": {"result": null, "from_utc": null, "to_utc": null},
  "records_checked": 2,
  "findings": [],
  "summary": {"total_records": 2, "result_counts": {"VALID": 2}},
  "recomputed_summary": {"total_records": 2, "result_counts": {"VALID": 2}}
}
```

The findings array contains machine-readable `code` values, affected fields, and observed/recomputed values when available. The check only detects disagreement between local stored metadata and derived aggregates. It does not verify source exports, digests, authenticity, non-repudiation, or tamper-proof storage; a privileged operator can change the local database. These local verification counts are not synthetic ML metrics, official MinTIC statistics, model quality, WiFi performance, or operational reliability.

## Persisted summary snapshots (V8.13)

Snapshots save an immutable, aggregate-only point-in-time summary in the same local SQLite store. They contain a random ID, normalized UTC creation time, schema version, normalized filters, aggregate summary, and SHA-256 digest over canonical JSON (`UTF-8`, sorted keys, compact separators, no ASCII escaping). No verification rows, export names, evidence contents, or storage paths are copied. Saving against a V8.12 store performs an additive schema migration; read-only commands continue to read V8.12 stores without migration.

```powershell
python scripts/verify_audit_export.py history snapshot --store history.sqlite --result VALID
python scripts/verify_audit_export.py history snapshots list --store history.sqlite --limit 20
python scripts/verify_audit_export.py history snapshots show SNAPSHOT_ID --store history.sqlite
python scripts/verify_audit_export.py history snapshots compare OLDER_ID NEWER_ID --store history.sqlite
```

Every read validates the schema, aggregate consistency, and digest. Missing IDs, malformed data, unsupported schemas, and digest mismatches return a CLI history error; snapshots are never repaired. Comparison is permitted only for matching snapshot schema and identical normalized result/date filters. `INCOMPATIBLE` explains scope mismatches; `COMPARED` reports aggregate deltas only. A snapshot digest detects local inconsistency but does not prove authenticity or prevent a privileged database operator from rewriting both payload and digest. Snapshots remain local verification metadata, separate from synthetic ML results and official MinTIC descriptive data.

## Snapshot storage diagnostics (V8.14)

Run a read-only diagnostic report with an optional retention preview:

```powershell
python scripts/verify_audit_export.py history snapshots diagnostics --store history.sqlite
python scripts/verify_audit_export.py history snapshots diagnostics --store history.sqlite --older-than-days 90
```

The deterministic JSON report includes a UTC generation time, catalog availability, total count, counts by snapshot schema and validation state, digest validation count, available creation-time range, and privacy-safe aggregate findings. Validation states are `VALID`, `INVALID`, `UNREADABLE`, `UNSUPPORTED_VERSION`, and `INCOMPLETE`. The optional age preview reports its UTC cutoff, older-record counts by state, and missing/invalid timestamps; it never deletes or changes records. Diagnostics use read-only SQLite access and the same snapshot validator/digest implementation used by listing and detail reads. Missing stores/catalogs are reported as `catalog_status: UNAVAILABLE` (exit `2`); completed diagnostics return `0`, even when they find invalid or unsupported records. Invalid age arguments return a CLI error. A `VALID` local digest indicates consistency under the documented canonical serialization, not authenticity, non-repudiation, or tamper-proof storage. The report does not measure model quality or WiFi demand/performance.

Report fields include `diagnostics_schema_version`, `generated_at_utc`, `catalog_status`, `total_snapshot_count`, `snapshot_schema_version_counts`, `validation_status_counts`, `valid_digest_count`, `invalid_or_digest_mismatched_count`, `unreadable_snapshot_count`, `incomplete_snapshot_count`, `unsupported_version_count`, `creation_time_range_utc`, `retention_preview`, and `findings`. The retention object contains `status`, `older_than_days`, `cutoff_utc`, `older_snapshot_count`, `older_validation_status_counts`, `timestamp_missing_count`, and `timestamp_invalid_count`. Schema values that cannot safely be represented are grouped under `unrecognized`; findings contain aggregate codes/counts and static explanations only, never snapshot IDs, JSON payloads, filenames, or digests.

Diagnostics can be saved as JSON or normalized CSV. JSON is also the default stdout format; CSV can be printed with `--format csv`. Files are created exclusively: an existing file is never overwritten, and the parent directory must already exist. Output write failures return CLI error `3`.

```powershell
python scripts/verify_audit_export.py history snapshots diagnostics --store history.sqlite --format json --output snapshot-diagnostics.json
python scripts/verify_audit_export.py history snapshots diagnostics --store history.sqlite --format csv --output snapshot-diagnostics.csv --older-than-days 90
python scripts/verify_audit_export.py history snapshots diagnostics --store history.sqlite --format csv
```

CSV uses UTF-8 without a BOM, LF line endings, standard CSV quoting, and these columns in order: `report_schema_version`, `generated_at_utc`, `section`, `category`, `count`, `status`, `detail`. Rows appear in stable order: catalog totals, sorted validation states, sorted schema versions, named validation totals, creation range, retention values/states, then findings in report order. Each cell is scalar; nested objects are expanded into separate rows. Optional values are empty cells. CSV and JSON export only the already-computed diagnostics report and never change SQLite.

## Offline comparison of diagnostics reports (V8.16)

Compare two previously exported V8.14+ diagnostics reports without opening the history database or accessing the network:

```powershell
python scripts/verify_audit_export.py history snapshots compare-reports before.json after.json
python scripts/verify_audit_export.py history snapshots compare-reports before.json after.csv --output comparison.json
```

JSON and CSV reports are normalized to the same allowlisted scalar fields before comparison. The deterministic JSON result includes each source filename (basename only), format, report schema version, a UTC comparison time, compatibility/result status, and sorted lists of `added`, `removed`, `changed`, `unchanged`, and `unavailable` values. Category keys are compared as paths; categories present in only one report are reported as added/removed. Null or absent values are never changed to zero: missing required fields, malformed structure, or unsupported schemas make the comparison `INCOMPATIBLE`; unavailable values are listed with a reason and produce `PARTIAL` results. The comparison timestamp is the only intentionally time-varying field; callers of the Python service can supply it for reproducible reports. The CLI writes JSON to stdout by default or creates a new output file without overwriting an existing one. Exit codes are `0` for compatible comparisons, `1` for incompatible evidence, and `3` for input/output errors (argument syntax errors are handled by argparse).

This comparison reports differences and local consistency checks only. It does not prove report authenticity, tamper-proof storage, model quality, WiFi performance, or real-world network conditions. The comparison runs offline and read-only and does not access SQLite, change input reports, or include report messages, snapshot contents, database paths, or digests in the result.

### Compatibility findings (V8.17)

Incompatible reports return sorted objects with `report` (`report_a` or `report_b`), a stable `code`, and a sanitized `field` when the reason identifies one. Codes distinguish missing/invalid fields, malformed mappings or CSV structure, unsupported schema versions, duplicate/unknown categories, and inconsistent totals. They are diagnostic reason codes, not raw parser or filesystem messages. Read failures return a generic message; JSON errors may include line and column only. CSV must be UTF-8 (a BOM is accepted). Unknown required structures are rejected as incompatible rather than interpreted as zero.

### Comparison output formats (V8.18)

JSON remains the default and canonical structured report. Use `--format csv` or `--format markdown` for alternate output; both contain the same source metadata, comparison time, compatibility/result status, and findings. CSV has fixed columns (`comparison_schema_version`, `generated_at_utc`, source filename/format/schema columns, statuses, `section`, `field`, `change_type`, `before`, `after`, `value`, `reason`, and compatibility finding columns) with UTF-8, LF endings, and stable field/category ordering. Markdown provides a readable status summary and findings table. `--output FILE` creates a new file exclusively and refuses existing paths, including either source file. Output is offline and does not persist data.

### Dashboard comparison (V8.19)

The ML experiments section accepts two JSON/CSV diagnostics files up to 2 MiB each, compares them locally, supports filtering by change state and top-level section, and offers JSON, CSV, and Markdown downloads. Temporary files are removed when comparison completes. Malformed files are shown with a generic message. Uploaded report content is not persisted or sent to an external service.
