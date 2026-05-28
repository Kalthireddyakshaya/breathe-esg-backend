# Sources

For each source: what I researched, what I learned, what the sample data looks like and why, and what would break in a real deployment.

---

## 1. SAP — Fuel and Procurement

### What I researched

SAP Materials Management (MM) exposes procurement data through several mechanisms:
- **ME2M** (Purchase Orders by Material): lists all POs for a given material, with plant, quantity, unit, price, vendor, posting date
- **MB51** (Material Document List): goods movements — receipts, issues, transfers
- **ME2N** (Purchase Orders by PO Number): alternative view

I looked at SAP transaction documentation, SAP Community Network posts from sustainability consultants, and real export samples shared in ESG data forums. Key findings:

1. **Delimiter:** EU-configured SAP uses semicolons and comma-as-decimal-separator (1.234,56). US/UK configs use tabs and period-as-decimal. Both exist in the wild.
2. **Column headers:** German in EU systems (`Werks`, `Buchungsdatum`, `Menge`, `Mengeneinheit`), English in others. Same client can have both if they have subsidiaries in different regions.
3. **Units:** SAP uses its own UoM codes: `KG`, `TO` (tonne), `L`, `LTR`, `M3`, `KWH`, `MWH`, `ST` (Stück = piece). These are not SI symbols.
4. **Plant codes:** 4-digit numeric codes (1000, 2000, 3000) that map to physical locations. Without a plant master lookup table, they're opaque.
5. **Material codes:** Internal codes (MAT-10045) with a short text description. The description is the only human-readable classification signal.
6. **Dates:** DD.MM.YYYY in EU configs, YYYY-MM-DD in some others.

### Sample data design

My sample data (`sap_export_jan_feb_2024.csv`) includes:
- German column headers (realistic for an EU client)
- Semicolon delimiter with comma-decimal
- Mix of fuel materials (Dieselkraftstoff, Benzin, Erdgas, Heizoel) and a non-fuel item (Bueroartikel = office supplies)
- One deliberately anomalous row: 980,000 L of diesel in a single record (triggers anomaly detection)
- Plant codes 1000, 2000, 3000 (opaque without lookup)
- Two months of data (Jan–Feb 2024)

The office supplies row (Bueroartikel) is intentional — real SAP exports contain all procurement, not just energy. The parser classifies it as `unclassified_procurement` / Scope 3 and flags it for review.

### What would break in a real deployment

1. **Plant code lookup:** We store the plant code as a string. Without a plant master table mapping codes to locations and countries, we can't apply location-based electricity factors or report by geography.
2. **Material master:** Our classification relies on the material short text containing recognizable keywords. A client whose material descriptions are in a third language, or who uses codes without descriptions, would produce all `unclassified_procurement` rows.
3. **Multi-company-code consolidation:** Large enterprises have multiple SAP company codes. A consolidated export mixes them; we'd need a company code → organisation mapping.
4. **Quantity sign:** MB51 goods issues have negative quantities. We don't handle negative values — they'd fail the anomaly check.

---

## 2. Utility — Electricity

### What I researched

I looked at:
- **Green Button** (ESPI standard): US/Canada standard for utility data portability. Defines both an XML format and a CSV export. Supported by PG&E, ConEd, National Grid US, and ~200 others.
- **UK utility portal exports:** EDF, British Gas, Octopus Energy, and SSE all offer CSV downloads from their business portals. Column names vary but the structure is consistent: account/meter, period, consumption, unit.
- **Half-hourly (HH) vs non-half-hourly (NHH):** UK large commercial meters are HH-metered (48 readings/day). Portals aggregate these to billing periods for the standard export. NHH meters (smaller sites) are billed on estimated reads.

Key findings:
1. **Billing periods are not calendar months.** A meter read on Dec 18 produces a billing period of Dec 18 – Jan 17. This is universal.
2. **Units vary:** Most exports are kWh. Some include MWh for large sites. Some UK exports include kVArh (reactive energy) — irrelevant for carbon.
3. **Meter ID is the stable identifier.** Account numbers change when a site changes supplier. Meter IDs (MPAN in UK, ESID in Ireland) are permanent.
4. **Missing reads:** Estimated reads are common. The portal marks them; our sample includes one row with blank consumption to test error handling.
5. **Tariff codes:** HH-HALF-HOURLY, NHH-STANDARD, etc. Not used for carbon calculation but useful for cost allocation.

### Sample data design

My sample (`utility_portal_q1_2024.csv`) includes:
- Three meters across three sites (London HQ, Manchester Office, Birmingham Plant)
- A data centre meter with MWh units (large consumption)
- A billing period that spans months (Dec 18 – Jan 17 for Birmingham)
- One row with blank consumption (tests parse error handling)
- UK-style tariff codes

The MWh row tests unit conversion. The blank consumption row tests that parse errors are captured in `RawRecord.parse_error` without crashing the batch.

### What would break in a real deployment

1. **Estimated vs actual reads:** We don't distinguish. A row marked "estimated" should be flagged for re-submission when the actual read arrives.
2. **Solar/export:** Sites with on-site generation have negative net consumption rows. We'd flag these as anomalies (zero/negative check) when they're actually valid.
3. **Multi-fuel:** Some utility portals export gas and electricity in the same file. We'd need to filter by fuel type and apply different emission factors.
4. **Green Button XML:** The XML format is more structured than CSV but requires an XML parser. We only handle CSV.

---

## 3. Travel — Flights, Hotels, Ground Transport

### What I researched

I looked at:
- **Concur Standard Accounting Extract (SAE):** The primary export format from SAP Concur. A flat CSV with one row per expense line item. Fields include expense type, transaction date, amount, currency, merchant, and for travel: origin/destination, class of service.
- **Navan (TripActions) CSV export:** Similar structure, different column names. Navan includes distance_km more consistently than Concur.
- **DEFRA travel emission factors:** DEFRA 2023 provides factors for flights (economy/business/first, short/long haul), hotels (per room-night), car rental, taxi, rail, bus.
- **GHG Protocol Scope 3 Category 6:** Business travel. Covers flights, hotels, rental cars, personal vehicle mileage.

Key findings:
1. **Flight distances are often missing.** Concur records the booking cost, not the distance. You get origin/destination IATA codes. Distance must be computed from a lookup table or great-circle formula.
2. **Class of service matters.** Business class has ~2.5× the emission factor of economy (DEFRA 2023: economy 0.255 kg CO2e/km, business 0.617 kg CO2e/km). Concur includes this field.
3. **Hotels are per room-night.** DEFRA provides a single average factor (31 kg CO2e/room-night). Location-specific factors exist but require a hotel database.
4. **Ground transport distance is rarely given.** Taxi/Uber records have a cost but no distance. We store the amount as a proxy and flag for review.
5. **Personal vehicle mileage** is often in miles (US) or km (UK). Concur's mileage expense type includes distance.

### Sample data design

My sample (`concur_export_q1_2024.csv`) includes:
- Flights with and without distance (LHR→JFK has no distance; LHR→SIN has 10,841 km — the actual great-circle distance)
- Business class flight (LHR→SIN) to test class-of-service handling
- Hotels with nights specified
- A taxi with distance
- A train (Eurostar LHR→PAR, 495 km — realistic)
- A car rental with distance but no origin/destination
- Mix of GBP, USD, EUR currencies

The LHR→JFK flight with no distance is intentional — it triggers the anomaly flag and demonstrates the "distance unknown" handling. The LHR→SIN business class flight tests that we store the class in raw_data even though we don't yet apply class-specific factors (that's a v2 feature).

### What would break in a real deployment

1. **Flight distance lookup:** We store IATA codes but don't compute distance. An analyst has to manually resolve these or we need an airport coordinates database.
2. **Class-specific emission factors:** We apply a single average flight factor. Business class should use ~2.5× the economy factor. The class is in raw_data but not used in the calculation.
3. **Currency conversion:** Amounts are in original currency. For cost reporting this matters; for carbon it doesn't (we use distance/nights, not cost). But if distance is missing and we fall back to amount, currency inconsistency makes the proxy meaningless.
4. **Connecting flights:** A LHR→JFK booking via DUB appears as one expense row but is two flight segments. The distance would be wrong if we only computed LHR→JFK.
