from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.commerce.models import Order, Payment
from apps.commerce.views import release_order_stock

class Command(BaseCommand):
    help = 'Release inventory reserved by unpaid Razorpay orders after the reservation timeout.'
    def handle(self, *args, **options):
        expired=Order.objects.filter(payment_method=Order.PaymentMethod.RAZORPAY,
            payment_status=Order.PaymentStatus.PENDING,reservation_expires_at__lte=timezone.now(),stock_released_at__isnull=True)
        count=0
        for order in expired.iterator():
            release_order_stock(order)
            order.payment_status=Order.PaymentStatus.FAILED
            order.save(update_fields=['payment_status','updated_at'])
            order.payments.filter(status='created').update(status='expired')
            count+=1
        self.stdout.write(self.style.SUCCESS(f'Released stock for {count} expired order(s).'))
