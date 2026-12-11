from django.conf import settings
from django.db import models

class StoreSettings(models.Model):
    store_name = models.CharField(max_length=120, default='Sarojini')
    address = models.CharField(max_length=240, default='Bheruji Gali, Bikaner, Rajasthan, India')
    phone = models.CharField(max_length=24, blank=True)
    email = models.EmailField(blank=True)
    announcement = models.CharField(max_length=240, blank=True)
    map_url = models.URLField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    @classmethod
    def current(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

class Banner(models.Model):
    title = models.CharField(max_length=120)
    subtitle = models.CharField(max_length=240, blank=True)
    image = models.ImageField(upload_to='banners/%Y/%m/')
    link_url = models.CharField(max_length=240, blank=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    def __str__(self): return self.title

class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    message = models.TextField(max_length=3000)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
