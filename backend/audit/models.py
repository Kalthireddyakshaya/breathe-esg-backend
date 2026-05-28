from django.db import models
from django.conf import settings


class AuditEvent(models.Model):
    """
    Immutable log. Every status change, approval, rejection, or edit on a
    NormalizedRecord writes one row here. Never updated, never deleted.
    """
    ACTION_APPROVED = 'approved'
    ACTION_REJECTED = 'rejected'
    ACTION_FLAGGED = 'flagged'
    ACTION_EDITED = 'edited'
    ACTION_INGESTED = 'ingested'
    ACTIONS = [
        (ACTION_APPROVED, 'Approved'),
        (ACTION_REJECTED, 'Rejected'),
        (ACTION_FLAGGED, 'Flagged'),
        (ACTION_EDITED, 'Edited'),
        (ACTION_INGESTED, 'Ingested'),
    ]

    record = models.ForeignKey(
        'ingestion.NormalizedRecord', on_delete=models.CASCADE, related_name='audit_events'
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    action = models.CharField(max_length=20, choices=ACTIONS)
    note = models.TextField(blank=True)
    snapshot = models.JSONField()   # full record state at time of action
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.action} on record {self.record_id} at {self.timestamp}"
