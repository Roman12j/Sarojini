import uuid
from django.urls import include, path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from apps.accounts.views import RegisterView, LoginView, PasswordResetRequestView, PasswordResetConfirmView, ProfileView, AddressViewSet, LogoutView
from apps.catalog.views import CategoryViewSet, ProductViewSet, CollectionViewSet, SaleViewSet, ProductImageViewSet, ProductVariantAdminViewSet
from apps.commerce.views import CartView, CheckoutView, OrderViewSet, RazorpayVerifyView, RazorpayWebhookView, InvoiceView, RazorpayOrderCreateView, OrderAdminUpdateView, AdminDashboardView, AdminOrderListView, AdminCustomerViewSet, CancelOrderView, CheckoutQuoteView
from apps.commerce.admin_serializers import ShippingRuleViewSet
from apps.content.views import BannerViewSet, StoreSettingsView, ContactMessageView, AdminContactMessagesView

router=DefaultRouter()
for prefix,view,name in [
 ('categories',CategoryViewSet,'category'),('products',ProductViewSet,'product'),('collections',CollectionViewSet,'collection'),
 ('sales',SaleViewSet,'sale'),('addresses',AddressViewSet,'address'),('orders',OrderViewSet,'order'),('banners',BannerViewSet,'banner'),
 ('product-images',ProductImageViewSet,'product-image'),('admin/variants',ProductVariantAdminViewSet,'admin-variant'),('admin/product-images',ProductImageViewSet,'admin-product-image'),('admin/products',ProductViewSet,'admin-product'),
 ('admin/categories',CategoryViewSet,'admin-category'),('admin/collections',CollectionViewSet,'admin-collection'),
 ('admin/sales',SaleViewSet,'admin-sale'),('admin/banners',BannerViewSet,'admin-banner'),('admin/shipping-rules',ShippingRuleViewSet,'admin-shipping-rule'),
 ('admin/customers',AdminCustomerViewSet,'admin-customer')]: router.register(prefix,view,basename=name)
urlpatterns=[
 path('django-admin/',admin.site.urls),
 path('api/v1/auth/register',RegisterView.as_view()),path('api/v1/auth/login',LoginView.as_view()),
 path('api/v1/auth/password-reset',PasswordResetRequestView.as_view()),path('api/v1/auth/password-reset/confirm',PasswordResetConfirmView.as_view()),
 path('api/v1/auth/profile',ProfileView.as_view()),path('api/v1/auth/logout',LogoutView.as_view()),path('api/v1/auth/token/refresh',TokenRefreshView.as_view()),
 path('api/v1/cart',CartView.as_view()),path('api/v1/checkout/quote',CheckoutQuoteView.as_view()),path('api/v1/checkout',CheckoutView.as_view()),
 path('api/v1/orders/<int:order_id>/invoice',InvoiceView.as_view()),path('api/v1/orders/<int:order_id>/cancel',CancelOrderView.as_view()),path('api/v1/admin/orders/<int:order_id>/invoice',InvoiceView.as_view()),
 path('api/v1/admin/orders',AdminOrderListView.as_view()),path('api/v1/admin/orders/<int:order_id>',OrderAdminUpdateView.as_view()),path('api/v1/admin/dashboard',AdminDashboardView.as_view()),
 path('api/v1/admin/contact-messages',AdminContactMessagesView.as_view()),
 path('api/v1/orders/<int:order_id>/payments/razorpay',RazorpayOrderCreateView.as_view()),
 path('api/v1/payments/razorpay/verify',RazorpayVerifyView.as_view()),path('api/v1/payments/razorpay/webhook',RazorpayWebhookView.as_view()),
 path('api/v1/store/settings',StoreSettingsView.as_view()),path('api/v1/store/contact-message',ContactMessageView.as_view()),
 path('api/v1/',include(router.urls)),
]
if settings.DEBUG: urlpatterns+=static(settings.MEDIA_URL,document_root=settings.MEDIA_ROOT)




