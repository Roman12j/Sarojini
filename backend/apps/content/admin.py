from django.contrib import admin
from .models import Banner, StoreSettings, ContactMessage
admin.site.register([Banner,StoreSettings,ContactMessage])
