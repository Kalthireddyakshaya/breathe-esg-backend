from rest_framework import serializers
from .models import IngestionBatch, RawRecord, NormalizedRecord


class IngestionBatchSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source='uploaded_by.username', read_only=True)

    class Meta:
        model = IngestionBatch
        fields = [
            'id', 'source_type', 'status', 'file_name',
            'row_count', 'error_count', 'created_at', 'completed_at',
            'uploaded_by_name', 'notes',
        ]
        read_only_fields = fields


class RawRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = RawRecord
        fields = ['id', 'row_index', 'raw_data', 'parse_error', 'created_at']


class NormalizedRecordSerializer(serializers.ModelSerializer):
    reviewed_by_name = serializers.CharField(source='reviewed_by.username', read_only=True)
    batch_id = serializers.IntegerField(source='raw_record.batch_id', read_only=True)
    raw_data = serializers.JSONField(source='raw_record.raw_data', read_only=True)

    class Meta:
        model = NormalizedRecord
        fields = [
            'id', 'batch_id', 'scope', 'category', 'source_type',
            'activity_value', 'activity_unit', 'activity_date',
            'period_start', 'period_end', 'facility_code', 'country',
            'emission_factor', 'emission_factor_source', 'co2e_kg',
            'status', 'reviewed_by_name', 'reviewed_at', 'review_note',
            'is_anomaly', 'anomaly_reason',
            'is_edited', 'edited_at', 'edit_note',
            'created_at', 'updated_at',
            'raw_data',
        ]
        read_only_fields = [
            'id', 'batch_id', 'scope', 'category', 'source_type',
            'activity_date', 'period_start', 'period_end',
            'emission_factor', 'emission_factor_source',
            'is_anomaly', 'anomaly_reason',
            'reviewed_by_name', 'reviewed_at',
            'created_at', 'updated_at', 'raw_data',
        ]
