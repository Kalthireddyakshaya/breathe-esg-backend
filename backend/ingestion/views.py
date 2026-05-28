from django.utils import timezone
from django.db.models import Count, Sum, Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from .models import IngestionBatch, NormalizedRecord
from .serializers import IngestionBatchSerializer, NormalizedRecordSerializer
from .services.normalizer import process_batch
from audit.services import log_event


class BatchUploadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        source_type = request.data.get('source_type')
        if source_type not in (IngestionBatch.SOURCE_SAP, IngestionBatch.SOURCE_UTILITY, IngestionBatch.SOURCE_TRAVEL):
            return Response({'error': 'Invalid source_type'}, status=400)

        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file provided'}, status=400)

        org = request.user.organisation
        if not org:
            return Response({'error': 'User has no organisation'}, status=400)

        batch = IngestionBatch.objects.create(
            organisation=org,
            uploaded_by=request.user,
            source_type=source_type,
            file_name=file.name,
            file=file,
        )

        file.seek(0)
        file_bytes = file.read()
        process_batch(batch, file_bytes)

        return Response(IngestionBatchSerializer(batch).data, status=201)

    def get(self, request):
        org = request.user.organisation
        batches = IngestionBatch.objects.filter(organisation=org).order_by('-created_at')
        return Response(IngestionBatchSerializer(batches, many=True).data)


class RecordListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org = request.user.organisation
        qs = NormalizedRecord.objects.filter(organisation=org).select_related(
            'raw_record', 'reviewed_by'
        ).order_by('-created_at')

        # Filters
        status_filter = request.query_params.get('status')
        scope_filter = request.query_params.get('scope')
        source_filter = request.query_params.get('source_type')
        batch_filter = request.query_params.get('batch_id')

        if status_filter:
            qs = qs.filter(status=status_filter)
        if scope_filter:
            qs = qs.filter(scope=scope_filter)
        if source_filter:
            qs = qs.filter(source_type=source_filter)
        if batch_filter:
            qs = qs.filter(raw_record__batch_id=batch_filter)

        return Response(NormalizedRecordSerializer(qs, many=True).data)


class RecordDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_record(self, pk, org):
        try:
            return NormalizedRecord.objects.select_related('raw_record', 'reviewed_by').get(
                pk=pk, organisation=org
            )
        except NormalizedRecord.DoesNotExist:
            return None

    def get(self, request, pk):
        record = self._get_record(pk, request.user.organisation)
        if not record:
            return Response(status=404)
        return Response(NormalizedRecordSerializer(record).data)

    def patch(self, request, pk):
        record = self._get_record(pk, request.user.organisation)
        if not record:
            return Response(status=404)

        action = request.data.get('action')

        if action in ('approve', 'reject', 'flag'):
            new_status = {
                'approve': NormalizedRecord.STATUS_APPROVED,
                'reject': NormalizedRecord.STATUS_REJECTED,
                'flag': NormalizedRecord.STATUS_FLAGGED,
            }[action]
            record.status = new_status
            record.reviewed_by = request.user
            record.reviewed_at = timezone.now()
            record.review_note = request.data.get('note', '')
            record.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'review_note'])
            log_event(record, request.user, new_status, record.review_note)

        elif action == 'edit':
            allowed_fields = {'activity_value', 'activity_unit', 'co2e_kg', 'facility_code', 'country'}
            for field in allowed_fields:
                if field in request.data:
                    setattr(record, field, request.data[field])
            record.is_edited = True
            record.edited_by = request.user
            record.edited_at = timezone.now()
            record.edit_note = request.data.get('note', '')
            record.save()
            log_event(record, request.user, 'edited', record.edit_note)

        else:
            return Response({'error': 'Invalid action'}, status=400)

        return Response(NormalizedRecordSerializer(record).data)


class DashboardStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org = request.user.organisation
        qs = NormalizedRecord.objects.filter(organisation=org)

        stats = qs.aggregate(
            total=Count('id'),
            pending=Count('id', filter=Q(status='pending')),
            flagged=Count('id', filter=Q(status='flagged')),
            approved=Count('id', filter=Q(status='approved')),
            rejected=Count('id', filter=Q(status='rejected')),
            total_co2e=Sum('co2e_kg'),
        )

        by_scope = list(
            qs.filter(status='approved').values('scope').annotate(co2e=Sum('co2e_kg'))
        )
        by_source = list(
            qs.values('source_type').annotate(count=Count('id'))
        )

        return Response({
            'summary': stats,
            'by_scope': by_scope,
            'by_source': by_source,
        })
