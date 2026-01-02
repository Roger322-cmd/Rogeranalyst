from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()


class TemplateCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name_plural = "Template categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ExcelTemplate(models.Model):
    category = models.ForeignKey(
        TemplateCategory, related_name="templates", on_delete=models.CASCADE
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    short_description = models.TextField(max_length=400)
    full_description = models.TextField(blank=True)
    price_usd = models.DecimalField(max_digits=8, decimal_places=2)
    promo_video_url = models.URLField(
        blank=True, help_text="YouTube or Vimeo link (optional)."
    )
    preview_image = models.ImageField(
        upload_to="template_previews/", blank=True, null=True
    )
    download_file = models.FileField(
        upload_to="template_files/",
        help_text="The actual Excel template file (.xlsx, .xlsm, etc.)",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("template-detail", kwargs={"slug": self.slug})


class PurchaseRequest(models.Model):
    PAYMENT_METHOD_CHOICES = (
        ("paypal", "PayPal"),
        ("manual", "Manual (bank/mobile money)"),
    )

    template = models.ForeignKey(
        ExcelTemplate, related_name="purchase_requests", on_delete=models.CASCADE
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    company = models.CharField(max_length=200, blank=True)
    message = models.TextField(blank=True)
    payment_method = models.CharField(
        max_length=20, choices=PAYMENT_METHOD_CHOICES, default="paypal"
    )
    created_at = models.DateTimeField(default=timezone.now)

    # Admin confirmation
    approved = models.BooleanField(
        default=False, help_text="Tick this after payment is confirmed (for manual)."
    )

    # Payment info
    is_paid = models.BooleanField(default=False)
    provider = models.CharField(max_length=50, blank=True)  # e.g. "PayPal"
    transaction_id = models.CharField(max_length=200, blank=True)

    # Download link
    download_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    download_sent = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.full_name} - {self.template.title}"

    def get_download_url(self):
        return reverse("template-download", kwargs={"token": self.download_token})


class TemplateReview(models.Model):
    template = models.ForeignKey(
        ExcelTemplate, related_name="reviews", on_delete=models.CASCADE
    )
    name = models.CharField(max_length=100)
    rating = models.PositiveSmallIntegerField(default=5)
    comment = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    approved = models.BooleanField(
        default=True,
        help_text="Uncheck to hide review without deleting it.",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Review for {self.template.title} by {self.name}"
