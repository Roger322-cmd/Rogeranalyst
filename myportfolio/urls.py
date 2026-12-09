"""
URL configuration for myportfolio project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from users import views as user_views
from django.http import HttpResponse


def johon(request):
    r = HttpResponse("johon\n")
    r["x-kilo"] = "johon"
    return r

urlpatterns = [
    path('johon', johon, name='johon'),
    path('admin/', admin.site.urls),
    path('register/', user_views.register, name='register'),
    path('profile/', user_views.profile, name='profile'),
    path('login/', auth_views.LoginView.as_view(template_name='users/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(template_name='users/logout.html'), name='logout'),

    # Password reset (OTP flow)
    # IMPORTANT: This replaces Django's built-in password reset routes.
    path(
        'password-reset/',
        user_views.password_reset_otp_request,
        name='password_reset',
    ),
    path(
        'password-reset/verify/',
        user_views.password_reset_otp_verify,
        name='password_reset_verify',
    ),

    path("excel/", include("excel_service.urls")),
    path("api/excel/", include("excel_service.api_urls")),
    path("shop/", include("excel_shop.urls")),

    path('', include('RogerAnalyst.urls')),
    path('accounts/', include('allauth.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
