from django.urls import path
from . import api_views

urlpatterns = [
    path("datasets/", api_views.DataSetListCreateView.as_view(), name="api_datasets"),
    path("datasets/<int:pk>/rows/", api_views.dataset_rows, name="api_dataset_rows"),
    path("datasets/<int:pk>/summary/", api_views.dataset_summary, name="api_dataset_summary"),
    path("datasets/<int:pk>/all-rows/", api_views.dataset_all_rows, name="api_dataset_all_rows"),
]
