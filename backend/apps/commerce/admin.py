from django.contrib import admin
from .models import ShippingRule, Cart, CartItem, Order, OrderItem, Payment, WebhookEvent
admin.site.register([ShippingRule,Cart,CartItem,Order,OrderItem,Payment,WebhookEvent])
