from django.urls import path
from . import views

urlpatterns = [
    path("templates/", views.template_list, name="template-list"),
    path("templates/<slug:slug>/", views.template_detail, name="template-detail"),
    path("templates/<slug:slug>/request/", views.purchase_request_view, name="template-purchase-request"),
    path("templates/download/<uuid:token>/", views.secure_download_view, name="template-download"),

    # PayPal callback (client-side approval)
    path("templates/<slug:slug>/paypal-complete/", views.paypal_complete_view, name="template-paypal-complete"),

    # Review submission
    path("templates/<slug:slug>/review/", views.submit_review, name="template-review"),
]
