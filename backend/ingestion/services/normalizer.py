import json
from django.utils import timezone
from ingestion.models import IngestionBatch, RawRecord, NormalizedRecord
from audit.models import AuditEvent
from . import sap_parser, utility_parser, travel_parser
from .anomaly_detector import detect


def _to_json_safe(d: dict) -> dict:
    """Convert numpy/pandas types to plain Python so JSONField accepts them."""
    return json.loads(json.dumps(d, default=str))

PARSER_MAP = {
    IngestionBatch.SOURCE_SAP: sap_parser,
    IngestionBatch.SOURCE_UTILITY: utility_parser,
    IngestionBatch.SOURCE_TRAVEL: travel_parser,
}

# Hardcoded DEFRA 2023 emission factors (kg CO2e per unit)
# In production these would live in a database table with versioning
EMISSION_FACTORS = {
    'diesel':              ('kg CO2e/L',  2.68520, 'DEFRA 2023'),
    'petrol':              ('kg CO2e/L',  2.31410, 'DEFRA 2023'),
    'natural_gas':         ('kg CO2e/kWh', 0.18290, 'DEFRA 2023'),
    'heating_oil':         ('kg CO2e/L',  2.51990, 'DEFRA 2023'),
    'grid_electricity':    ('kg CO2e/kWh', 0.23314, 'DEFRA 2023 UK avg'),
    'flight':              ('kg CO2e/km',  0.25500, 'DEFRA 2023 avg economy'),
    'hotel':               ('kg CO2e/room_night', 31.0, 'DEFRA 2023'),
    'car_rental':          ('kg CO2e/km',  0.17100, 'DEFRA 2023 avg car'),
    'taxi':                ('kg CO2e/km',  0.14900, 'DEFRA 2023'),
    'train':               ('kg CO2e/km',  0.03549, 'DEFRA 2023 UK rail'),
    'bus':                 ('kg CO2e/km',  0.10290, 'DEFRA 2023'),
    'personal_car':        ('kg CO2e/km',  0.17100, 'DEFRA 2023'),
}


def process_batch(batch: IngestionBatch, file_bytes: bytes):
    batch.status = IngestionBatch.STATUS_PROCESSING
    batch.save(update_fields=['status'])

    parser = PARSER_MAP.get(batch.source_type)
    if not parser:
        batch.status = IngestionBatch.STATUS_FAILED
        batch.notes = f'No parser for source type: {batch.source_type}'
        batch.save(update_fields=['status', 'notes'])
        return

    rows = parser.parse(file_bytes, batch.file_name)
    error_count = 0

    for row in rows:
        raw = RawRecord.objects.create(
            batch=batch,
            row_index=row.get('row_index', 0),
            raw_data=_to_json_safe(row['raw_data']),
            parse_error=row.get('parse_error', ''),
        )

        if row.get('parse_error'):
            error_count += 1
            continue

        ef_info = EMISSION_FACTORS.get(row['category'])
        ef_value = None
        ef_source = ''
        co2e = None
        if ef_info:
            _, ef_value, ef_source = ef_info
            from decimal import Decimal
            co2e = row['activity_value'] * Decimal(str(ef_value))

        record = NormalizedRecord.objects.create(
            raw_record=raw,
            organisation=batch.organisation,
            scope=row['scope'],
            category=row['category'],
            source_type=batch.source_type,
            activity_value=row['activity_value'],
            activity_unit=row['activity_unit'],
            activity_date=row['activity_date'],
            period_start=row.get('period_start'),
            period_end=row.get('period_end'),
            facility_code=row.get('facility_code', ''),
            emission_factor=ef_value,
            emission_factor_source=ef_source,
            co2e_kg=co2e,
            status=NormalizedRecord.STATUS_PENDING,
        )

        # Run anomaly detection
        anomaly, reason = detect(record)
        if anomaly:
            record.is_anomaly = True
            record.anomaly_reason = reason
            record.status = NormalizedRecord.STATUS_FLAGGED
            record.save(update_fields=['is_anomaly', 'anomaly_reason', 'status'])

        AuditEvent.objects.create(
            record=record,
            actor=batch.uploaded_by,
            action=AuditEvent.ACTION_INGESTED,
            note=f'Ingested from batch {batch.id}',
            snapshot={'category': record.category, 'activity_value': str(record.activity_value)},
        )

    batch.row_count = len(rows)
    batch.error_count = error_count
    batch.status = IngestionBatch.STATUS_DONE
    batch.completed_at = timezone.now()
    batch.save(update_fields=['row_count', 'error_count', 'status', 'completed_at'])
