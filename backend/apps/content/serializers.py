from rest_framework import serializers
from .models import Banner, StoreSettings, ContactMessage
class BannerSerializer(serializers.ModelSerializer):
    class Meta: model = Banner; fields = '__all__'
class StoreSettingsSerializer(serializers.ModelSerializer):
    class Meta: model = StoreSettings; fields = '__all__'
    read_only_fields = ('id','updated_at')
class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta: model = ContactMessage; fields = ('name','email','phone','message')
