from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User
from django.urls import reverse
from PIL import Image
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
from django.utils.text import slugify
import uuid


class DataAccessRequest(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    reason = models.TextField(blank=True)
    verification_code = models.UUIDField(default=uuid.uuid4, editable=False)
    verified = models.BooleanField(default=False)
    date_requested = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Data Access Request from {self.email}"


class DataDeletionRequest(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    reason = models.TextField(blank=True)
    verification_code = models.UUIDField(default=uuid.uuid4, editable=False)
    verified = models.BooleanField(default=False)
    date_requested = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Data Deletion Request from {self.email}"



class LegalPage(models.Model):
    LEGAL_TYPE_CHOICES = (
        ("privacy", "Privacy Policy"),
        ("cookies", "Cookies Policy"),
        ("terms", "Terms & Conditions"),
        ("other", "Other"),
    )

    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    legal_type = models.CharField(max_length=20, choices=LEGAL_TYPE_CHOICES)
    content = models.TextField()
    last_updated = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Legal page"
        verbose_name_plural = "Legal pages"
        ordering = ["legal_type", "title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("legal-page", kwargs={"slug": self.slug})


def validate_file_size(file):
    max_size = 500 * 1024 * 1024 # 500 mb
    if file.size > max_size:
        raise ValidationError("File size must be under 500MB.")
class Post(models.Model):
    title = models.CharField(max_length=100)
    content = models.TextField()
    date_posted = models.DateTimeField(default=timezone.now)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    
    #media
    
    image = models.ImageField(upload_to='post_images/', blank=True, null=True, validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png']), validate_file_size])

    #def save(self, *args, **kwargs):
        #super().save(*args, **kwargs)
        
        #if self.image:
            #img = Image.open(self.image.path)
            
            #max_size = (500,500)
            #if img.height > 500 or img.width > 500:
                #output_size = (300, 300)
                #img.thumbnail(max_size)
                #img.save(self.image.path)
    
    
    video = models.FileField(upload_to='post_videos/', blank=True, null=True, validators=[FileExtensionValidator(allowed_extensions=['mp4', 'mov', 'avi']), validate_file_size])
    document = models.FileField(upload_to='post_docs/', blank=True, null=True, validators=[FileExtensionValidator(allowed_extensions=['pdf', 'csv', 'docs', 'xlsx', 'xlsm', 'docx']), validate_file_size])
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('post-detail', kwargs={'pk': self.pk})
class Comment(models.Model):
    post = models.ForeignKey(Post, related_name="comments", on_delete=models.CASCADE)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

#class Like(models.Model):
    #post = models.ForeignKey(Post, related_name="likes", on_delete=models.CASCADE)
    #user = models.ForeignKey(User, on_delete=models.CASCADE)

    #class Meta:
        #unique_together = ("post", "user")  # prevents duplicate likes
        
        
class Category(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Service(models.Model):
    category = models.ForeignKey(Category, related_name='services', on_delete=models.CASCADE)
    title = models.CharField(max_length=150)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='USD')
    estimated_days = models.PositiveSmallIntegerField(null=True, blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.title} — {self.currency} {self.price}'

class ServiceRequest(models.Model):
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='requests')
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField(max_length=120)
    email = models.EmailField()
    description = models.TextField()
    budget = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    file = models.FileField(upload_to='service_requests/', null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    paid = models.BooleanField(default=False)
    payment_reference = models.CharField(max_length=200, blank=True)
    file_result = models.FileField(upload_to="services/results", null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[("pending", "Pending"), ("in_progress", "In_Progress"), ("completed", "Completed")],
        default="pending"
    )
    
    def __str__(self):
        return f'Request #{self.id} for {self.service.title} ({self.status})'
    def get_result_url(self):
        return reverse("service-request-status", kwargs={"pk": self.pk})


class PortfolioCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "Portfolio Categories"

    def __str__(self):
        return self.name


class PortfolioItem(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)  # for detail page URL
    category = models.ForeignKey(PortfolioCategory, on_delete=models.CASCADE, related_name="items")
    description = models.TextField()
    sample_file = models.FileField(upload_to="portfolio/files/", null=True, blank=True)  # Excel/CSV
    created_at = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.category.name})"


class PortfolioScreenshot(models.Model):
    item = models.ForeignKey(PortfolioItem, on_delete=models.CASCADE, related_name="screenshots")
    image = models.ImageField(upload_to="portfolio/screenshots/")

    def __str__(self):
        return f"Screenshot for {self.item.title}"
