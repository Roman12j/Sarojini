from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Q
from .models import SaleRule
CENT = Decimal('0.01')
def best_discount(variant, now):
    original = Decimal(variant.price)
    category_id = variant.product.category_id
    rules = SaleRule.objects.filter(is_active=True, starts_at__lte=now, ends_at__gt=now).filter(
        Q(applies_to_all=True) | Q(products=variant.product) | Q(categories=category_id)).distinct()
    best = Decimal('0.00')
    for sale in rules:
        value = Decimal(sale.value)
        discount = original * value / Decimal(100) if sale.kind == SaleRule.Kind.PERCENT else value
        best = max(best, min(discount, original))
    best = best.quantize(CENT, rounding=ROUND_HALF_UP)
    return (original - best).quantize(CENT), int((best / original * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP)) if original else 0

