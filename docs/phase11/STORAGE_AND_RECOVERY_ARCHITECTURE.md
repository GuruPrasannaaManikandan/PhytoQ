# PhytoQ Phase 11 — Storage & Recovery Architecture

**Storage Engine:** [store.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/storage/store.py)

## 1. Offline-First Persistence
- **Relational Store:** Local SQLite database (`phytoq_field.sqlite`) initialized with `PRAGMA foreign_keys = ON` and `PRAGMA journal_mode = WAL` for crash safety and concurrent read support without requiring external cloud servers or optional binary wheels (`pyarrow`).
- **Append-Only Audit Log:** `ingestion_audit.jsonl` records `start_ingestion`, `complete_ingestion`, and `recover_interrupted_ingestions` events as newline-delimited JSON.

## 2. Crash & Interrupted-Batch Recovery
- Every ingestion batch starts by inserting a `data_ingestion_event` row with `status='IN_PROGRESS'`.
- On normal completion, `complete_ingestion` updates `status='COMPLETED'` along with `records_inserted`, `records_skipped_dup`, and `records_rejected`.
- If a process crashes mid-batch, `store.recover_interrupted_ingestions()` (also exposed via `cli.py validate`) transitions stale `IN_PROGRESS` batches to `INTERRUPTED_RECOVERED` and logs an audit entry so operators can safely re-run idempotent ingestion.

## 3. Reproducibility Manifest
- `store.export_manifest(out_path)` computes the live SHA-256 checksum of `phytoq_field.sqlite` and row counts across all 21 schema tables.
