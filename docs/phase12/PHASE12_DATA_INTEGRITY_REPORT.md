# PhytoQ Phase 12 — SQLite & Data-Integrity Audit Report

**Target:** `FieldDataStore` ([store.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/storage/store.py)) & `config/phase11/field_data_schema.json`

## 1. Verified Integrity Controls
- **21-Entity Relational Schema:** Verified `21` entities in `field_data_schema.json` (`schema_version = "1.0.0"`), all created with `PRAGMA foreign_keys = ON` and `PRAGMA journal_mode = WAL`.
- **Idempotency:**
  - `register_entity(..., ignore_dup=True)` uses `INSERT OR IGNORE` and returns `False` on duplicate PK.
  - RGB adapter deduplicates on raw file `sha256` and leaves original image bytes untouched.
  - IoT, Weather, and Biology adapters enforce `UNIQUE` composite keys across `(sensor_id, deployment_id, timestamp_utc, variable_name)`, `(station_id, timestamp_utc, variable_name)`, and `(sample_id, assay_id, technical_replicate_id)`.
- **Concurrent Writes:** Multi-threaded IoT ingestion (`6–8` concurrent `FieldDataStore` instances) completed with `0` SQLite lock errors.
- **Interrupted Recovery:** `recover_interrupted_ingestions()` transitions stale `IN_PROGRESS` batches to `INTERRUPTED` without deleting or duplicating already-committed rows.

## 2. Defects & Risks Identified
1. **P12-D1 (HIGH — Transaction/Connection Lock in `weather.py`):** `ingest_weather_csv` holds a single `with store.connect() as conn:` write transaction while calling `store.log_qc_event(...)` (which opens a second connection) whenever a bad timestamp or unit mismatch occurs after a valid row. This raises `sqlite3.OperationalError: database is locked`, rolls back the valid rows, and leaves the batch `IN_PROGRESS`.
2. **P12-D7 (MEDIUM — Connection Handle Closure & Identifier Allowlist):**
   - `FieldDataStore.connect()` uses SQLite's context manager (`with conn:`), which commits/rolls back transactions but does **not** close the OS file handle on Windows (`WinError 32` observed during `TemporaryDirectory` cleanup).
   - `register_entity(table, record)` interpolates `table` and column names into SQL without validating against `self.schema["entities"]`.
