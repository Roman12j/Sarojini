from rest_framework import serializers, viewsets
from .models import ShippingRule
from .views import StoreAdminOnly
class ShippingRuleSerializer(serializers.ModelSerializer):
    class Meta: model=ShippingRule; fields=('id','flat_fee','free_shipping_above','is_active','updated_at'); read_only_fields=('id','updated_at')
    def validate_flat_fee(self,value):
        if value < 0: raise serializers.ValidationError('Shipping fee cannot be negative.')
        return value
    def validate_free_shipping_above(self,value):
        if value is not None and value < 0: raise serializers.ValidationError('Free-shipping threshold cannot be negative.')
        return value
class ShippingRuleViewSet(viewsets.ModelViewSet):
    queryset=ShippingRule.objects.all().order_by('-updated_at')
    serializer_class=ShippingRuleSerializer
    permission_classes=[StoreAdminOnly]
