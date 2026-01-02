from django.contrib import admin
from .models import TemplateCategory, ExcelTemplate, PurchaseRequest, TemplateReview


@admin.register(TemplateCategory)
class TemplateCategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
    list_display = ("name",)


@admin.register(ExcelTemplate)
class ExcelTemplateAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("title",)}
    list_display = ("title", "category", "price_usd", "is_active", "created_at")
    list_filter = ("category", "is_active")
    search_fields = ("title", "short_description", "full_description")


@admin.register(PurchaseRequest)
class PurchaseRequestAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "email",
        "template",
        "payment_method",
        "is_paid",
        "approved",
        "download_sent",
        "created_at",
    )
    list_filter = ("payment_method", "is_paid", "approved", "created_at")
    search_fields = ("full_name", "email", "template__title", "transaction_id")
    readonly_fields = ("download_token",)


@admin.register(TemplateReview)
class TemplateReviewAdmin(admin.ModelAdmin):
    list_display = ("template", "name", "rating", "approved", "created_at")
    list_filter = ("approved", "rating")
    search_fields = ("template__title", "name", "comment")
