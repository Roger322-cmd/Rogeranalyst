from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import FileExtensionValidator

class DataSet(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=255)

    original_file = models.FileField(
        upload_to="excel_service/original/",
        blank=True,
        null=True,
        validators=[FileExtensionValidator(['csv', 'xlsx', 'xlsm', 'xls'])]
    )

    cleaned_file = models.FileField(
        upload_to="excel_service/cleaned/",
        null=True,
        blank=True
    )

    schema = models.JSONField(null=True, blank=True)   # summary stats, chart config
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.name} ({self.user})"
