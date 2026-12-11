from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.catalog.models import Category, Product, ProductVariant, SaleRule
from apps.catalog.pricing import best_discount
from apps.commerce.models import Cart, CartItem
from apps.commerce.security import verify_razorpay_signature, verify_webhook_signature
import hashlib, hmac, uuid

class PricingTests(TestCase):
    def setUp(self):
        category=Category.objects.create(name='Unisex',slug='unisex')
        product=Product.objects.create(name='Cotton Tee',slug='cotton-tee',category=category,description='Soft cotton')
        self.variant=ProductVariant.objects.create(product=product,size='M',color='Black',sku='TEE-M-BLK',price='1000.00',stock=4)
        now=timezone.now()
        for name,kind,value in [('Season',SaleRule.Kind.PERCENT,'20'),('Clearance',SaleRule.Kind.FLAT,'250')]:
            sale=SaleRule.objects.create(name=name,kind=kind,value=value,starts_at=now-timedelta(days=1),ends_at=now+timedelta(days=1),is_active=True)
            sale.products.add(product)
    def test_only_best_sale_applies(self):
        price,percent=best_discount(self.variant,timezone.now())
        self.assertEqual(str(price),'750.00')
        self.assertEqual(percent,25)

class CartApiTests(TestCase):
    def setUp(self):
        category=Category.objects.create(name='Women',slug='women')
        product=Product.objects.create(name='Linen Shirt',slug='linen-shirt',category=category,description='Lightweight')
        self.variant=ProductVariant.objects.create(product=product,size='S',color='Ivory',sku='LIN-S-IVY',price='1200',stock=2)
        self.client=APIClient()
    def test_guest_cart_returns_token_and_adds_item(self):
        response=self.client.post('/api/v1/cart',{'variant_id':self.variant.id,'quantity':1},format='json')
        self.assertEqual(response.status_code,201)
        self.assertTrue(response.data['cart_token'])
        self.assertEqual(len(response.data['items']),1)
        self.assertEqual(response.data['items'][0]['quantity'],1)
    def test_guest_cart_merges_on_login(self):
        token=str(uuid.uuid4())
        CartItem.objects.create(cart=Cart.objects.create(token=token),variant=self.variant,quantity=2)
        user=User.objects.create_user(username='shopper',password='safe-pass-12345')
        self.client.credentials(HTTP_X_CART_TOKEN=token)
        response=self.client.post('/api/v1/auth/login',{'username':'shopper','password':'safe-pass-12345'},format='json')
        self.assertEqual(response.status_code,200)
        self.assertEqual(user.cart.items.get().quantity,2)

class PaymentSignatureTests(TestCase):
    def test_payment_signature_verifies_and_rejects_tampering(self):
        expected=hmac.new(b'test-secret',b'order_123|pay_456',hashlib.sha256).hexdigest()
        self.assertTrue(verify_razorpay_signature('order_123','pay_456',expected,'test-secret'))
        self.assertFalse(verify_razorpay_signature('order_123','pay_456','0'*64,'test-secret'))
    def test_webhook_signature_verifies_raw_body(self):
        body=b'{"event":"payment.captured"}'
        signature=hmac.new(b'webhook-secret',body,hashlib.sha256).hexdigest()
        self.assertTrue(verify_webhook_signature(body,signature,'webhook-secret'))
        self.assertFalse(verify_webhook_signature(body+b' ',signature,'webhook-secret'))
from django.test import override_settings
from apps.commerce.models import Order, Payment, ShippingRule
import json

class CheckoutTests(TestCase):
    def setUp(self):
        category=Category.objects.create(name='Kids',slug='kids')
        product=Product.objects.create(name='Everyday Tee',slug='everyday-tee',category=category,description='Cotton')
        self.variant=ProductVariant.objects.create(product=product,size='6Y',color='Blue',sku='TEE-6-BLU',price='1000.00',stock=3)
        now=timezone.now()
        sale=SaleRule.objects.create(name='Twenty off',kind=SaleRule.Kind.PERCENT,value='20',starts_at=now-timedelta(days=1),ends_at=now+timedelta(days=1))
        sale.products.add(product)
        ShippingRule.objects.create(flat_fee='50.00',free_shipping_above='500.00',is_active=True)
        self.token=str(uuid.uuid4());cart=Cart.objects.create(token=self.token)
        CartItem.objects.create(cart=cart,variant=self.variant,quantity=1)
        self.client=APIClient(HTTP_X_CART_TOKEN=self.token)
    @override_settings(GST_RATE_PERCENT='5')
    def test_checkout_recalculates_best_offer_shipping_tax_and_stock(self):
        response=self.client.post('/api/v1/checkout',{'payment_method':'cod','name':'Riya','phone':'9876543210','line1':'Bheruji Gali','city':'Bikaner','state':'Rajasthan','pincode':'334001'},format='json')
        self.assertEqual(response.status_code,201,response.data)
        self.assertEqual(response.data['discount_total'],'200.00')
        self.assertEqual(response.data['shipping_fee'],'0.00')
        self.assertEqual(response.data['tax_amount'],'40.00')
        self.assertEqual(response.data['total'],'840.00')
        self.variant.refresh_from_db();self.assertEqual(self.variant.stock,2)
    def test_guest_cancellation_releases_stock_once(self):
        response=self.client.post('/api/v1/checkout',{'payment_method':'cod','name':'Riya','phone':'9876543210','line1':'Bheruji Gali','city':'Bikaner','state':'Rajasthan','pincode':'334001'},format='json')
        order_id=response.data['id'];token=response.data['guest_access_token']
        cancel=self.client.post(f'/api/v1/orders/{order_id}/cancel',{'access_token':token},format='json')
        self.assertEqual(cancel.status_code,200,cancel.data)
        self.variant.refresh_from_db();self.assertEqual(self.variant.stock,3)

class RazorpayApiTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(username='buyer',email='buyer@example.com',password='long-safe-pass-123')
        self.order=Order.objects.create(user=self.user,shipping_address={'name':'Buyer'},payment_method=Order.PaymentMethod.RAZORPAY,subtotal='500',total='500')
        self.payment=Payment.objects.create(order=self.order,amount='500',provider_order_id='order_test123')
        self.client=APIClient();self.client.force_authenticate(user=self.user)
    @override_settings(RAZORPAY_KEY_SECRET='test-secret')
    def test_verified_payment_marks_order_paid(self):
        signature=hmac.new(b'test-secret',b'order_test123|pay_test456',hashlib.sha256).hexdigest()
        response=self.client.post('/api/v1/payments/razorpay/verify',{'razorpay_order_id':'order_test123','razorpay_payment_id':'pay_test456','razorpay_signature':signature},format='json')
        self.assertEqual(response.status_code,200,response.data)
        self.order.refresh_from_db();self.assertEqual(self.order.payment_status,Order.PaymentStatus.PAID)
    @override_settings(RAZORPAY_WEBHOOK_SECRET='webhook-test-secret')
    def test_webhook_is_idempotent(self):
        body=json.dumps({'event':'payment.captured','payload':{'payment':{'entity':{'order_id':'order_test123','id':'pay_webhook'}}}})
        signature=hmac.new(b'webhook-test-secret',body.encode(),hashlib.sha256).hexdigest()
        headers={'HTTP_X_RAZORPAY_SIGNATURE':signature,'HTTP_X_RAZORPAY_EVENT_ID':'evt_test_1'}
        first=self.client.post('/api/v1/payments/razorpay/webhook',body,content_type='application/json',**headers)
        second=self.client.post('/api/v1/payments/razorpay/webhook',body,content_type='application/json',**headers)
        self.assertEqual(first.status_code,200,first.data);self.assertEqual(second.status_code,200,second.data)
        self.order.refresh_from_db();self.assertEqual(self.order.payment_status,Order.PaymentStatus.PAID)
        self.assertEqual(self.order.payments.count(),1)
