from django.utils import timezone
from rest_framework import serializers
from .models import Category, Collection, Product, ProductVariant, ProductImage, SaleRule
from .pricing import best_discount

class CategorySerializer(serializers.ModelSerializer):
    class Meta: model = Category; fields = '__all__'

class ProductImageSerializer(serializers.ModelSerializer):
    class Meta: model = ProductImage; fields = ('id', 'product', 'image', 'alt_text', 'sort_order')
    def validate_image(self, upload):
        if upload.size > 8 * 1024 * 1024:
            raise serializers.ValidationError('Images must be 8 MB or smaller.')
        if upload.content_type not in ('image/jpeg', 'image/png', 'image/webp'):
            raise serializers.ValidationError('Upload a JPEG, PNG, or WebP image.')
        from PIL import Image
        from io import BytesIO
        from django.core.files.base import ContentFile
        try:
            image = Image.open(upload)
            image.verify()
            upload.seek(0)
            image = Image.open(upload).convert('RGB')
            image.thumbnail((1800, 1800))
            output = BytesIO()
            image.save(output, format='WEBP', quality=82, method=6)
            upload.seek(0)
            return ContentFile(output.getvalue(), name=f'{upload.name.rsplit(".", 1)[0]}.webp')
        except Exception as exc:
            raise serializers.ValidationError('The uploaded file is not a valid image.') from exc

class ProductVariantSerializer(serializers.ModelSerializer):
    effective_price = serializers.SerializerMethodField()
    discount_percent = serializers.SerializerMethodField()
    class Meta: model = ProductVariant; fields = ('id','size','color','sku','price','stock','is_active','effective_price','discount_percent')
    def get_effective_price(self, obj):
        return str(best_discount(obj, timezone.now())[0])
    def get_discount_percent(self, obj):
        return best_discount(obj, timezone.now())[1]

class ProductSerializer(serializers.ModelSerializer):
    variants = ProductVariantSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    class Meta: model = Product; fields = ('id','name','slug','category','category_name','description','tags','is_visible','variants','images','created_at')

class ProductWriteSerializer(serializers.ModelSerializer):
    variants = ProductVariantSerializer(many=True, required=False)
    class Meta: model = Product; fields = ('id','name','slug','category','description','tags','is_visible','variants')
    def create(self, validated_data):
        variants = validated_data.pop('variants', [])
        product = Product.objects.create(**validated_data)
        for variant in variants: ProductVariant.objects.create(product=product, **{k:v for k,v in variant.items() if k in ('size','color','sku','price','stock','is_active')})
        return product
    def update(self, instance, validated_data):
        variants = validated_data.pop('variants', None)
        for key, value in validated_data.items(): setattr(instance, key, value)
        instance.save()
        if variants is not None:
            existing = {v.sku:v for v in instance.variants.all()}
            for item in variants:
                values = {k:v for k,v in item.items() if k in ('size','color','sku','price','stock','is_active')}
                sku = values.get('sku')
                if sku in existing:
                    obj = existing.pop(sku)
                    for key,value in values.items(): setattr(obj,key,value)
                    obj.save()
                else: ProductVariant.objects.create(product=instance, **values)
        return instance

class CollectionSerializer(serializers.ModelSerializer):
    class Meta: model = Collection; fields = '__all__'

class SaleRuleSerializer(serializers.ModelSerializer):
    class Meta: model = SaleRule; fields = '__all__'
    def validate_value(self, value):
        if value <= 0: raise serializers.ValidationError('Discount must be greater than zero.')
        kind=self.initial_data.get('kind',getattr(self.instance,'kind',None))
        if kind == SaleRule.Kind.PERCENT and value > 100: raise serializers.ValidationError('Percentage discounts cannot exceed 100%.')
        return value
    def validate(self, attrs):
        start=attrs.get('starts_at',getattr(self.instance,'starts_at',None)); end=attrs.get('ends_at',getattr(self.instance,'ends_at',None))
        kind=attrs.get('kind',getattr(self.instance,'kind',None)); value=attrs.get('value',getattr(self.instance,'value',None))
        if kind == SaleRule.Kind.PERCENT and value is not None and value > 100: raise serializers.ValidationError({'value':'Percentage discounts cannot exceed 100%.'})
        if start and end and end <= start: raise serializers.ValidationError({'ends_at':'End date must be after the start date.'})
        return attrs
from rest_framework import serializers
from .models import ProductVariant

class ProductVariantWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model=ProductVariant
        fields=('id','product','size','color','sku','price','stock','is_active')
