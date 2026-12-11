from django.contrib import admin
from .models import Category, Product, ProductVariant, ProductImage, Collection, SaleRule
admin.site.register([Category,Product,ProductVariant,ProductImage,Collection,SaleRule])
