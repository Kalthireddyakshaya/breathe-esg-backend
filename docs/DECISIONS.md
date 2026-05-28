# Decisions

Every ambiguity I resolved, what I chose, and why.

---

## SAP: Which export format?

**Options considered:** IDoc (EDI), OData service (SAP Gateway), BAPI RFC call, flat-file transaction export (ME2M/MB51).

**Chose:** Flat-file CSV from ME2M (Purchase Orders by Material) and MB51 (Material Document List).

**Why:** IDoc requires an EDI middleware layer and is used for system-to-system integration, not ad-hoc data extraction. OData/BAPI require live SAP connectivity and credentials — not realistic for a first onboarding where the client's IT team sends you a file. In practice, sustainability teams get a CSV export from their SAP admin. ME2M covers procurement (Scope 3 supply chain) and fuel purchases (Scope 1). MB51 covers goods movements. The flat-file is what actually lands in your inbox.

**What I'd ask the PM:** Does the client have a dedicated SAP admin who can schedule automated exports, or are we relying on a sustainability lead to pull these manually? That changes whether we build a file upload or an SFTP pull.

**What I ignored:** IDoc parsing, OData pagination, BAPI authentication, multi-company-code consolidation, SAP plant hierarchy (we treat plant code as a flat string, not a hierarchy).

---

## SAP: German vs English headers

**Chose:** Handle both via a column alias map.

**Why:** SAP systems in EU are often configured with German UI language. The same transaction in a UK subsidiary outputs English headers. A client with both will send you both. The alias map costs 20 lines and handles the real-world case.

---

## Utility: Which ingestion mode?

**Options considered:** PDF bill parsing, utility API (Green Button Connect), portal CSV export.

**Chose:** Portal CSV export (Green Button CSV format / generic billing CSV).

**Why:** PDF parsing is fragile — every utility has a different bill layout, and pdfplumber requires per-utility templates. Green Button Connect (OAuth API) is only available from ~60% of US utilities and requires per-utility OAuth registration. The CSV export is universally available from every utility portal I checked (National Grid, EDF, British Gas, PG&E, ConEd) and is what facilities teams actually use. It's the lowest-friction option that covers the most clients.

**What I'd ask the PM:** Are any of the client's utilities on Green Button Connect? If yes, we could automate the pull instead of waiting for a manual export.

**What I ignored:** PDF bill parsing, interval data (15-min/hourly reads — we expect billing-period aggregates), reactive power / demand charges (not relevant for carbon), multi-fuel utility bills (gas mixed with electricity in same export — we filter to electricity rows only).

---

## Utility: Billing periods don't align with calendar months

**Chose:** Store `period_start` and `period_end` as separate date fields. Use `period_end` as `activity_date`.

**Why:** A billing period of Dec 18 – Jan 17 spans two calendar months. If you store only a month, you lose the actual consumption window. Storing both dates lets downstream reporting prorate across months if needed. Using `period_end` as the canonical date is consistent with how accountants treat accruals.

---

## Travel: Which platform?

**Options considered:** Concur SAE (Standard Accounting Extract), Navan CSV, Egencia export, manual spreadsheet.

**Chose:** Concur SAE format, with column aliases for Navan.

**Why:** Concur has ~70% market share in enterprise travel management. The SAE is a well-documented flat-file format. Navan (formerly TripActions) is the main challenger and uses a similar CSV structure with different column names — handled by the alias map. Both expose expense type, date, amount, origin/destination for flights.

**What I'd ask the PM:** Is the client on Concur or Navan? Do they have the travel data API enabled, or do they export manually? Concur has a REST API but it requires OAuth and per-company setup.

---

## Travel: Missing flight distances

**Chose:** Store origin/destination IATA codes in `raw_data`, set `activity_value = 0`, flag as anomaly requiring resolution.

**Why:** Concur doesn't always include distance. Silently applying haversine great-circle distance would be wrong — it ignores routing, detours, and the fact that actual flight paths are longer than straight lines. DEFRA recommends using actual distance where available. The right answer is to flag these for analyst review, not to silently compute a number that looks precise but isn't.

**What I didn't build:** An IATA airport code → coordinates lookup table and great-circle distance calculator. That's the right v2 feature.

---

## Emission factors: Hardcoded vs database

**Chose:** Hardcoded dict in `normalizer.py`, sourced from DEFRA 2023.

**Why:** For a 4-day prototype, a database table for emission factors adds a migration, an admin UI, and versioning logic. The hardcoded dict is explicit, auditable (it's in source control), and sufficient for the prototype. The factor source string is stored on every record so auditors know what was applied.

**What I'd ask the PM:** Which emission factor database does the client use? DEFRA, EPA, GHG Protocol, or a custom set? This determines whether we need a factor management UI.

---

## Review workflow: Approved records are locked

**Chose:** Once a record is `approved` or `rejected`, the review action buttons disappear and no further edits are allowed via the UI.

**Why:** Audit integrity. A record that's been signed off and sent to auditors cannot be silently changed. If a correction is needed post-approval, the right process is to reject and re-ingest, creating a new record with a full audit trail.

---

## Authentication: JWT

**Chose:** JWT with 8-hour access tokens and 1-day refresh tokens.

**Why:** Stateless, works well with a React SPA, no session store needed. 8 hours covers a full working day without re-login. The refresh token handles overnight sessions.

---

## Multi-tenancy: FK filter vs schema-per-tenant

**Chose:** FK filter (`organisation` FK on every data model, filtered in every view).

**Why:** Schema-per-tenant is the right long-term answer for strict isolation, but it requires dynamic database routing, per-tenant migrations, and connection pooling complexity. For a prototype with one demo tenant, FK filtering is correct and safe. The architecture doesn't prevent migrating to schema-per-tenant later.
