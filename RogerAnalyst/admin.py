from django.contrib import admin
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

from .models import (
    Post,
    Category,
    Service,
    ServiceRequest,
    PortfolioCategory,
    PortfolioItem,
    PortfolioScreenshot,
    LegalPage,
    DataAccessRequest,
    DataDeletionRequest,
)

admin.site.register(Post)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "price", "currency", "active", "estimated_days")
    list_filter = ("category", "active")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "service", "name", "email", "status", "created_at", "paid", "file", "file_result")
    list_display_links = ("id", "service", "name")
    list_filter = ("status", "paid", "created_at")
    search_fields = ("name", "email", "service__title")

    fieldsets = (
        ("Client Info", {"fields": ("name", "email", "service", "description", "paid")}),
        (
            "Delivery",
            {
                "fields": ("status", "file_result"),
                "description": "Upload the finished file and mark status as completed here.",
            },
        ),
        ("Timestamps", {"fields": ("created_at",)}),
    )

    readonly_fields = ("created_at",)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        # When admin marks the request as completed and a file exists, notify the user.
        if obj.status == "completed" and obj.file_result:
            ctx = {
                "name": obj.name,
                "service_title": obj.service.title,
                "request_id": obj.pk,
                "status_url": f"https://rogeranalyst.com/services/{obj.pk}/status/",
            }

            subject = "Your service is paid & ready"

            html_message = render_to_string(
                "Emails/service_request_completed.html", ctx
            )
            text_message = render_to_string(
                "Emails/service_request_completed.txt", ctx
            ).strip()

            send_mail(
                subject,
                text_message,
                settings.DEFAULT_FROM_EMAIL,
                [obj.email],
                fail_silently=False,
                html_message=html_message,
            )



class PortfolioScreenshotInline(admin.TabularInline):
    model = PortfolioScreenshot
    extra = 1


@admin.register(PortfolioCategory)
class PortfolioCategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)


@admin.register(PortfolioItem)
class PortfolioItemAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "created_at")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [PortfolioScreenshotInline]


@admin.register(LegalPage)
class LegalPageAdmin(admin.ModelAdmin):
    list_display = ("title", "legal_type", "is_active", "last_updated")
    list_filter = ("legal_type", "is_active")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "content")


@admin.register(DataAccessRequest)
class DataAccessAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "verified", "date_requested")
    search_fields = ("email",)


@admin.register(DataDeletionRequest)
class DataDeletionAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "verified", "date_requested")
    search_fields = ("email",)

