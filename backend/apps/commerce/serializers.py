from rest_framework import serializers
from .models import CartItem, Order, OrderItem
from apps.catalog.models import ProductVariant
class CartItemInputSerializer(serializers.Serializer):
    variant_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1,max_value=99)
    def validate_variant_id(self, value):
        if not ProductVariant.objects.filter(pk=value,is_active=True,product__is_visible=True).exists(): raise serializers.ValidationError('Product option is unavailable.')
        return value
class CheckoutSerializer(serializers.Serializer):
    payment_method = serializers.ChoiceField(choices=Order.PaymentMethod.choices)
    address_id = serializers.IntegerField(required=False)
    name = serializers.CharField(max_length=120,required=False)
    phone = serializers.RegexField(r'^\+?[0-9 ()-]{8,20}$',required=False)
    email = serializers.EmailField(required=False,allow_blank=True)
    line1 = serializers.CharField(max_length=200,required=False)
    line2 = serializers.CharField(max_length=200,required=False,allow_blank=True)
    city = serializers.CharField(max_length=100,required=False)
    state = serializers.CharField(max_length=100,required=False)
    pincode = serializers.RegexField(r'^\d{6}$',required=False)
    def validate(self,data):
        if not data.get('address_id') and not all(data.get(key) for key in ('name','phone','line1','city','state','pincode')):
            raise serializers.ValidationError('Enter the complete delivery address.')
        return data
class OrderItemSerializer(serializers.ModelSerializer):
    class Meta: model=OrderItem; fields=('product_name','sku','size','color','quantity','unit_price','discount_amount','line_total')
class OrderSerializer(serializers.ModelSerializer):
    items=OrderItemSerializer(many=True,read_only=True)
    class Meta:
        model=Order; exclude=('guest_access_token',)
