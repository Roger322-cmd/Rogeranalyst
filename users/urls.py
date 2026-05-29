from django.urls import path

from . import views

urlpatterns = [
    path('password-reset-otp/', views.password_reset_otp_request, name='password_reset_otp_request'),
    path('password-reset-otp/verify/', views.password_reset_otp_verify, name='password_reset_otp_verify'),
]
