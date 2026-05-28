# Tradeoffs

Three things I deliberately did not build, and why.

---

## 1. Async ingestion (Celery / background tasks)

**What it would do:** File uploads would return immediately with a batch ID. Processing would happen in a background worker. The UI would poll or use WebSockets for status updates.

**Why I didn't build it:** For the prototype, synchronous processing is simpler to deploy (no Redis, no worker process, no task queue) and easier to debug. The sample files are small enough that synchronous processing completes in under a second. The batch status field (`pending → processing → done`) is already designed to support async — adding Celery later is a configuration change, not a model change.

**What breaks without it:** Large SAP exports (50,000+ rows) will time out on the HTTP request. A real deployment needs async processing before going to production.

---

## 2. Emission factor versioning and recomputation

**What it would do:** Emission factors would live in a database table with `valid_from` / `valid_to` dates and a source reference. When DEFRA releases updated factors, an admin uploads the new set. Analysts can trigger recomputation of approved records against the new factors, with the old and new values both preserved in the audit trail.

**Why I didn't build it:** This is a significant feature — it requires a factor management UI, a recomputation job, and careful audit trail design (you need to know which factor version produced which co2e_kg value). The hardcoded DEFRA 2023 dict is sufficient for the prototype and is explicit in source control. The `emission_factor_source` string on every record means auditors know exactly what was applied.

**What breaks without it:** When DEFRA 2024 factors are released, updating them requires a code change and re-deployment, not an admin action. All historical records keep their original factors (which is actually correct behavior — you don't retroactively change reported emissions).

---

## 3. Bulk approval and batch-level review actions

**What it would do:** An analyst could select multiple records and approve/reject/flag them in one action. A batch could be approved wholesale if it passes automated checks. This is the realistic workflow for a 10,000-row SAP export.

**Why I didn't build it:** The record-by-record review UI is sufficient to demonstrate the workflow and the audit trail. Bulk actions require careful UX (confirmation dialogs, partial failure handling) and API design (atomic vs. best-effort bulk updates). The data model supports it — bulk approval is just calling the same `PATCH /records/{id}/` logic in a loop, or a new `POST /records/bulk-review/` endpoint.

**What breaks without it:** An analyst reviewing a 500-row utility export one record at a time is not a viable workflow. This is the highest-priority missing feature for a real deployment.
