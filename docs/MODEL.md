# Data Model

## Core Design Principles

The model is built around three invariants:
1. **Raw data is never mutated.** `RawRecord` stores the verbatim source row as JSON. If we misparse something, we can reprocess without re-requesting data from the client.
2. **Every state change is logged.** `AuditEvent` is append-only. Approved records going to auditors have a complete chain of custody.
3. **Normalization is explicit, not implicit.** Units are always converted to canonical values (kg, L, kWh, km) at ingestion time, and the original unit is preserved in `raw_data`.

---

## Entity Relationships

```
Organisation
  └── User (many)
  └── IngestionBatch (many)
        └── RawRecord (many, one per source row)
              └── NormalizedRecord (one, if parseable)
                    └── AuditEvent (many, append-only)
```

---

## Multi-Tenancy

All data-bearing models (`IngestionBatch`, `NormalizedRecord`) carry a foreign key to `Organisation`. Every API view filters by `request.user.organisation` before returning data. There is no cross-tenant data leakage by construction — a query that forgets the org filter returns nothing for a user without an org, not another tenant's data.

**What I didn't build:** row-level database isolation (separate schemas per tenant). That's the right call for a prototype; the FK filter is sufficient and avoids the operational complexity of schema-per-tenant at this stage.

---

## Scope 1 / 2 / 3 Categorization

Scope is an integer field (1, 2, 3) on `NormalizedRecord`, set by the parser based on material/expense classification:

| Source | Category | Scope | Rationale |
|--------|----------|-------|-----------|
| SAP | diesel, petrol, heating oil, natural gas | 1 | Direct combustion, GHG Protocol Scope 1 |
| SAP | grid electricity | 2 | Purchased energy, GHG Protocol Scope 2 |
| SAP | unclassified procurement | 3 | Default: supply chain, Category 1 |
| Utility | grid_electricity | 2 | Always Scope 2 |
| Travel | all categories | 3 | Business travel, GHG Protocol Category 6 |

Scope is set at parse time and stored on the record. It is not recomputed. If a material is misclassified, an analyst edits the record and the audit trail captures the change.

---

## Source-of-Truth Tracking

`RawRecord.raw_data` (JSONField) stores the verbatim key-value pairs from the source file, including original column names (German headers, SAP codes, etc.). This is the source of truth.

`NormalizedRecord` is derived from `RawRecord`. The `raw_record` OneToOneField makes the lineage explicit — you can always trace a normalized value back to the exact source row.

`IngestionBatch` records which file, which user, and when. `batch.file` stores the original upload.

If a `NormalizedRecord` is manually edited:
- `is_edited = True`
- `edited_by`, `edited_at`, `edit_note` are set
- An `AuditEvent` with `action='edited'` and a snapshot of the record state is written

---

## Unit Normalization

All activity values are stored in canonical units:

| Dimension | Canonical Unit | Conversions handled |
|-----------|---------------|---------------------|
| Mass | kg | g, tonne (TO/T), lb |
| Volume | L | m³, gallon |
| Energy | kWh | MWh, GJ, therm, MMBtu |
| Distance | km | miles |
| Count | room_night | — (hotels) |

The original unit is preserved in `RawRecord.raw_data`. The canonical unit is stored in `NormalizedRecord.activity_unit`.

---

## Audit Trail

`AuditEvent` is append-only. Fields:
- `record`: FK to `NormalizedRecord`
- `actor`: FK to `User` (nullable — system actions have no actor)
- `action`: one of `ingested`, `approved`, `rejected`, `flagged`, `edited`
- `snapshot`: JSONField — full serialized state of the record at the time of the action
- `timestamp`: auto-set, never updated

The snapshot means auditors can reconstruct the exact state of a record at any point in time without relying on the current record state.

**What I didn't build:** a separate `AuditEvent` for batch-level events (file upload, processing start/end). The batch model has `created_at` and `completed_at` which covers the basic case.

---

## Emission Factor Application

Emission factors are hardcoded in `ingestion/services/normalizer.py` as a dict keyed by category, sourced from DEFRA 2023. This is a deliberate prototype shortcut — see TRADEOFFS.md.

`co2e_kg` is computed at ingestion time: `activity_value × emission_factor`. Both the factor value and its source string (`emission_factor_source`) are stored on the record so auditors know exactly what was applied.

---

## Key Design Decisions

**Why JSONField for raw_data?** SAP exports have ~40 columns; utility exports have ~15; travel exports vary by platform. A fixed schema for raw data would require a migration every time we onboard a new client variant. JSON is the right call here — the raw data is for traceability, not querying.

**Why OneToOne between RawRecord and NormalizedRecord?** One source row produces at most one normalized record. If parsing fails, there's a `RawRecord` with `parse_error` set and no `NormalizedRecord`. This makes failed rows visible without a separate error table.

**Why store co2e_kg on NormalizedRecord rather than computing on read?** Emission factors change over time. Storing the computed value with the factor and source means a record approved in 2024 with DEFRA 2023 factors stays correct even after we update to DEFRA 2024. Recomputation is a deliberate action, not automatic.
