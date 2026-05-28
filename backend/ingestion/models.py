from django.db import models
from django.conf import settings


class IngestionBatch(models.Model):
    """One upload/pull session. Groups raw records from a single source event."""
    SOURCE_SAP = 'sap'
    SOURCE_UTILITY = 'utility'
    SOURCE_TRAVEL = 'travel'
    SOURCES = [(SOURCE_SAP, 'SAP'), (SOURCE_UTILITY, 'Utility'), (SOURCE_TRAVEL, 'Travel')]

    STATUS_PENDING = 'pending'
    STATUS_PROCESSING = 'processing'
    STATUS_DONE = 'done'
    STATUS_FAILED = 'failed'
    STATUSES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_DONE, 'Done'),
        (STATUS_FAILED, 'Failed'),
    ]

    organisation = models.ForeignKey(
        'users.Organisation', on_delete=models.CASCADE, related_name='batches'
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='batches'
    )
    source_type = models.CharField(max_length=20, choices=SOURCES)
    status = models.CharField(max_length=20, choices=STATUSES, default=STATUS_PENDING)
    file_name = models.CharField(max_length=255, blank=True)
    file = models.FileField(upload_to='uploads/', null=True, blank=True)
    row_count = models.IntegerField(default=0)
    error_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.source_type} batch {self.id} ({self.organisation})"


class RawRecord(models.Model):
    """Verbatim row from source. Never mutated after creation — source of truth."""
    batch = models.ForeignKey(IngestionBatch, on_delete=models.CASCADE, related_name='raw_records')
    row_index = models.IntegerField()          # position in source file
    raw_data = models.JSONField()              # original key/value pairs, untouched
    parse_error = models.TextField(blank=True) # non-empty means this row failed parsing
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('batch', 'row_index')

    def __str__(self):
        return f"Raw {self.batch.source_type} row {self.row_index}"


class NormalizedRecord(models.Model):
    """
    Canonical emission-ready row. One NormalizedRecord per parseable RawRecord.
    Units are always normalized to: energy=kWh, mass=kg, distance=km, volume=L.
    CO2e stored in kg CO2e.
    """
    SCOPE_1 = 1  # direct combustion (fuel)
    SCOPE_2 = 2  # purchased electricity
    SCOPE_3 = 3  # travel, supply chain
    SCOPES = [(SCOPE_1, 'Scope 1'), (SCOPE_2, 'Scope 2'), (SCOPE_3, 'Scope 3')]

    STATUS_PENDING = 'pending'
    STATUS_FLAGGED = 'flagged'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUSES = [
        (STATUS_PENDING, 'Pending Review'),
        (STATUS_FLAGGED, 'Flagged'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    # Provenance
    raw_record = models.OneToOneField(
        RawRecord, on_delete=models.CASCADE, related_name='normalized'
    )
    organisation = models.ForeignKey(
        'users.Organisation', on_delete=models.CASCADE, related_name='records'
    )

    # Classification
    scope = models.IntegerField(choices=SCOPES)
    category = models.CharField(max_length=100)   # e.g. "diesel", "grid_electricity", "flight"
    source_type = models.CharField(max_length=20)  # sap / utility / travel

    # Activity data (normalized units)
    activity_value = models.DecimalField(max_digits=18, decimal_places=4)
    activity_unit = models.CharField(max_length=20)  # kWh, kg, km, L
    activity_date = models.DateField()
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)

    # Location / facility
    facility_code = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=2, blank=True)  # ISO 3166-1 alpha-2

    # Emission factor applied
    emission_factor = models.DecimalField(max_digits=12, decimal_places=6, null=True, blank=True)
    emission_factor_source = models.CharField(max_length=100, blank=True)  # e.g. "DEFRA 2023"
    co2e_kg = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)

    # Review workflow
    status = models.CharField(max_length=20, choices=STATUSES, default=STATUS_PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='reviewed_records'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True)

    # Anomaly detection
    is_anomaly = models.BooleanField(default=False)
    anomaly_reason = models.TextField(blank=True)

    # Edit tracking — was this record manually corrected after normalization?
    is_edited = models.BooleanField(default=False)
    edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='edited_records'
    )
    edited_at = models.DateTimeField(null=True, blank=True)
    edit_note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['organisation', 'status']),
            models.Index(fields=['organisation', 'scope']),
            models.Index(fields=['activity_date']),
        ]

    def __str__(self):
        return f"{self.category} {self.activity_value}{self.activity_unit} ({self.activity_date})"
