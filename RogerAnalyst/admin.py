from django.contrib import admin
from django.core.mail import send_mail
from .models import Post
from .models import Category, Service, ServiceRequest, PortfolioCategory, PortfolioItem, PortfolioScreenshot, LegalPage, DataAccessRequest, DataDeletionRequest
from django.conf import settings

admin.site.register(Post)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {"slug": ("name",)}

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'price', 'currency', 'active', 'estimated_days')
    list_filter = ('category', 'active')
    prepopulated_fields = {"slug": ("title",)}

@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'service', 'name', 'email', 'status', 'created_at', 'paid', 'file', 'file_result')
    list_display_links = ('id', 'service', 'name')  # ✅ makes these fields clickable
    list_filter = ("status", 'paid', 'created_at')
    search_fields = ("name", "email", "service__title")

    fieldsets = (
        ("Client Info", {
            "fields": ("name", "email", "service", "description", "paid")
        }),
        ("Delivery", {
            "fields": ("status", "file_result"),
            "description": "Upload the finished file and mark status as completed here."
        }),
        ("Timestamps", {
            "fields": ("created_at",),
        }),
    )

    readonly_fields = ("created_at",)  #  created_at is readonly


    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.status == "completed" and obj.file_result:
            send_mail(
                subject="Your service from RogData Hub is Ready",
                message=(
                    f"Hello {obj.name},\n\n"
                    f"Your file is now available for download.\n\n"
                    f"You can access it here: https://rogdata.com/services/{obj.pk}/status\n\n"
                    "Thank you for trusting RogData Hub."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[obj.email],
                fail_silently=False,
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
    
    
    
from django.contrib import admin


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
