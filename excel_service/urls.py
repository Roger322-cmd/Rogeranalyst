from django.urls import path
from . import views

urlpatterns = [
    path("upload/", views.upload_file, name="excel_upload"),
    path("preview/<int:pk>/", views.preview, name="excel_preview"),
    path("dashboard/<int:pk>/", views.dashboard, name="excel_dashboard"),
    #path("excel/preview-temp/", views.preview_temp, name="excel_preview_temp"),


    path("download/<int:pk>/excel/", views.download_cleaned_excel, name="excel_download_excel"),
    path("export/<int:pk>/pdf/", views.export_dashboard_pdf, name="excel_export_pdf"),
    path("export/<int:pk>/pptx/", views.export_dashboard_pptx, name="excel_export_pptx"),
    path("api/excel/datasets/<int:pk>/all-rows/", views.api_all_rows, name="api_all_rows"),

]
