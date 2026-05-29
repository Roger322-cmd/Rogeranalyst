from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class PasswordResetOTP(models.Model):

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="password_reset_otps"
    )

    # Store an OTP as a string so leading zeros are preserved
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(default=timezone.now)

    # Whether the OTP has been used
    used = models.BooleanField(default=False)

    def is_expired(self, *, ttl_seconds: int) -> bool:
        return (timezone.now() - self.created_at).total_seconds() > ttl_seconds

    def __str__(self) -> str:
        return f"PasswordResetOTP(user={self.user_id}, used={self.used})"


class Profile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="profile"
    )

    image = models.ImageField(
        upload_to="profile_pics/", blank=True, null=True, default="default.jpg"
    )

    def __str__(self) -> str:
        return f"Profile({self.user.username})"

