from django.urls import path
from .views import BatchUploadView, RecordListView, RecordDetailView, DashboardStatsView

urlpatterns = [
    path('batches/', BatchUploadView.as_view(), name='batches'),
    path('records/', RecordListView.as_view(), name='records'),
    path('records/<int:pk>/', RecordDetailView.as_view(), name='record-detail'),
    path('dashboard/stats/', DashboardStatsView.as_view(), name='dashboard-stats'),
]
