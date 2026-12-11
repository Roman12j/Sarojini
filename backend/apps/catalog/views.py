from django.db.models import Q, Min, Max
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from .models import Category, Product, ProductVariant, ProductImage, Collection, SaleRule
from .serializers import CategorySerializer, ProductSerializer, ProductWriteSerializer, ProductVariantSerializer, ProductVariantWriteSerializer, CollectionSerializer, SaleRuleSerializer, ProductImageSerializer
from apps.accounts.views import StoreAdminOnly

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.filter(is_active=True).order_by('sort_order','name')
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    def get_queryset(self):
        qs = Category.objects.all().order_by('sort_order','name')
        return qs if self.request.user.is_authenticated and self.request.user.is_store_admin else qs.filter(is_active=True)
    def get_permissions(self):
        return [AllowAny()] if self.request.method in ('GET','HEAD','OPTIONS') else [StoreAdminOnly()]

class ProductViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticatedOrReadOnly]
    search_fields = ['name','description','tags']
    ordering_fields = ['name','created_at','variants__price']
    def get_queryset(self):
        qs = Product.objects.select_related('category').prefetch_related('variants','images')
        if not (self.request.user.is_authenticated and self.request.user.is_store_admin): qs = qs.filter(is_visible=True, category__is_active=True, variants__is_active=True).distinct()
        params = self.request.query_params
        if params.get('category'): qs = qs.filter(Q(category__slug=params['category']) | Q(category__name__iexact=params['category']))
        if params.get('collection'): qs = qs.filter(collections__slug=params['collection'])
        if params.get('size'): qs = qs.filter(variants__size__iexact=params['size'])
        if params.get('color'): qs = qs.filter(variants__color__iexact=params['color'])
        if params.get('min_price'): qs = qs.filter(variants__price__gte=params['min_price'])
        if params.get('max_price'): qs = qs.filter(variants__price__lte=params['max_price'])
        return qs.distinct()
    def get_serializer_class(self): return ProductWriteSerializer if self.request.method in ('POST','PUT','PATCH') else ProductSerializer
    @action(detail=False, methods=['get'], url_path=r'slug/(?P<slug>[^/.]+)', permission_classes=[AllowAny])
    def by_slug(self, request, slug=None):
        product=self.get_queryset().filter(slug=slug).first()
        if not product: return Response({'detail':'Product not found.'}, status=404)
        return Response(ProductSerializer(product, context={'request':request}).data)
    def get_permissions(self):
        if self.request.method in ('GET','HEAD','OPTIONS'): return [AllowAny()]
        return [StoreAdminOnly()]

class ProductImageViewSet(viewsets.ModelViewSet):
    queryset = ProductImage.objects.select_related('product')
    serializer_class = ProductImageSerializer
    permission_classes = [StoreAdminOnly]

class CollectionViewSet(viewsets.ModelViewSet):
    serializer_class = CollectionSerializer
    def get_queryset(self):
        qs = Collection.objects.prefetch_related('products').order_by('-featured', '-created_at', 'id')
        if not (self.request.user.is_authenticated and self.request.user.is_store_admin):
            now = timezone.now(); qs = qs.filter(active=True).filter(Q(starts_at__isnull=True)|Q(starts_at__lte=now)).filter(Q(ends_at__isnull=True)|Q(ends_at__gt=now))
        return qs
    def get_permissions(self): return [AllowAny()] if self.request.method in ('GET','HEAD','OPTIONS') else [StoreAdminOnly()]

class SaleViewSet(viewsets.ModelViewSet):
    queryset = SaleRule.objects.all()
    serializer_class = SaleRuleSerializer
    permission_classes = [StoreAdminOnly]


class ProductVariantAdminViewSet(viewsets.ModelViewSet):
    queryset=ProductVariant.objects.select_related('product','product__category').all()
    serializer_class=ProductVariantWriteSerializer
    permission_classes=[StoreAdminOnly]
    filterset_fields=['product','size','color','is_active']






