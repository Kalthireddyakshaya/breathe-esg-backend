from .models import AuditEvent
from ingestion.serializers import NormalizedRecordSerializer


def log_event(record, actor, action, note=''):
    snapshot = NormalizedRecordSerializer(record).data
    AuditEvent.objects.create(
        record=record,
        actor=actor,
        action=action,
        note=note,
        snapshot=dict(snapshot),
    )
