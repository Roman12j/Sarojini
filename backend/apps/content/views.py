from django.utils import timezone
from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from apps.accounts.views import StoreAdminOnly
from .models import Banner, StoreSettings, ContactMessage
from .serializers import BannerSerializer, StoreSettingsSerializer, ContactMessageSerializer

class BannerViewSet(viewsets.ModelViewSet):
    serializer_class = BannerSerializer
    def get_queryset(self):
        qs = Banner.objects.all().order_by('sort_order','id')
        if not (self.request.user.is_authenticated and self.request.user.is_store_admin):
            now=timezone.now(); qs=qs.filter(is_active=True).filter(Q(starts_at__isnull=True)|Q(starts_at__lte=now)).filter(Q(ends_at__isnull=True)|Q(ends_at__gt=now))
        return qs.order_by('sort_order','id')
    def get_permissions(self): return [AllowAny()] if self.request.method in ('GET','HEAD','OPTIONS') else [StoreAdminOnly()]

class StoreSettingsView(APIView):
    def get_permissions(self): return [AllowAny()] if self.request.method == 'GET' else [StoreAdminOnly()]
    def get(self, request): return Response(StoreSettingsSerializer(StoreSettings.current()).data)
    def patch(self, request):
        obj=StoreSettings.current(); serializer=StoreSettingsSerializer(obj,data=request.data,partial=True); serializer.is_valid(raise_exception=True); serializer.save()
        return Response(serializer.data)

class ContactThrottle(AnonRateThrottle): scope='contact'
class ContactMessageView(APIView):
    permission_classes=[AllowAny]; throttle_classes=[ContactThrottle]
    def post(self, request):
        serializer=ContactMessageSerializer(data=request.data); serializer.is_valid(raise_exception=True); serializer.save()
        return Response({'detail':'Thanks, your message was received.'},status=201)
from rest_framework.views import APIView
from apps.accounts.views import StoreAdminOnly
from rest_framework.response import Response
from rest_framework import status
from .models import ContactMessage

class AdminContactMessagesView(APIView):
    permission_classes=[StoreAdminOnly]
    def get(self,request):
        rows=ContactMessage.objects.order_by('-created_at')[:200]
        return Response([{'id':m.id,'name':m.name,'email':m.email,'phone':m.phone,'message':m.message,'created_at':m.created_at,'is_read':m.is_read} for m in rows])
    def patch(self,request):
        try:row=ContactMessage.objects.get(pk=request.data.get('id'))
        except ContactMessage.DoesNotExist:return Response({'detail':'Message not found.'},status=404)
        row.is_read=bool(request.data.get('is_read',True));row.save(update_fields=['is_read'])
        return Response({'id':row.id,'is_read':row.is_read})


