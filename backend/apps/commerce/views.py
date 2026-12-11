from decimal import Decimal, ROUND_HALF_UP
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F
from django.http import HttpResponse
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.authentication import JWTAuthentication
from apps.accounts.models import Address
from apps.accounts.views import StoreAdminOnly
from apps.catalog.models import ProductVariant
from apps.catalog.pricing import best_discount
from .models import Cart, CartItem, ShippingRule, Order, OrderItem, Payment, WebhookEvent
from .serializers import CartItemInputSerializer, CheckoutSerializer, OrderSerializer
from .security import verify_razorpay_signature, verify_webhook_signature

CENT=Decimal('0.01')
def money(value): return Decimal(value).quantize(CENT,rounding=ROUND_HALF_UP)
def get_cart(request, create=False):
    if request.user.is_authenticated:
        cart, _=Cart.objects.get_or_create(user=request.user)
        return cart
    token=request.headers.get('X-Cart-Token') or request.data.get('cart_token')
    if not token:
        if not create: return None
        import uuid
        cart=Cart.objects.create(token=uuid.uuid4())
        return cart
    import uuid
    try: token=uuid.UUID(str(token))
    except ValueError: raise ValidationError({'cart_token':'Invalid cart token.'})
    cart, _=Cart.objects.get_or_create(token=token,user__isnull=True)
    return cart

def cart_payload(cart):
    rows=[]; subtotal=Decimal('0.00')
    if cart:
        for item in cart.items.select_related('variant__product').prefetch_related('variant__product__images'):
            price,percent=best_discount(item.variant,timezone.now()); total=money(price*item.quantity); subtotal+=total
            rows.append({'id':item.id,'variant_id':item.variant_id,'product':item.variant.product.name,'size':item.variant.size,'color':item.variant.color,'sku':item.variant.sku,'quantity':item.quantity,'unit_price':str(price),'discount_percent':percent,'line_total':str(total),'stock':item.variant.stock,'image':item.variant.product.images.first().image.url if item.variant.product.images.exists() else None})
    return {'items':rows,'subtotal':str(money(subtotal))}

class CartView(APIView):
    authentication_classes=[JWTAuthentication]; permission_classes=[AllowAny]
    def get(self,request): return Response(cart_payload(get_cart(request)))
    def post(self,request):
        serializer=CartItemInputSerializer(data=request.data); serializer.is_valid(raise_exception=True)
        cart=get_cart(request,True); variant=ProductVariant.objects.get(pk=serializer.validated_data['variant_id']); qty=serializer.validated_data['quantity']
        row,created=CartItem.objects.get_or_create(cart=cart,variant=variant,defaults={'quantity':qty})
        if not created: row.quantity=min(row.quantity+qty,99); row.save(update_fields=['quantity'])
        response=cart_payload(cart); response['cart_token']=str(cart.token) if cart.token else None
        return Response(response,status=201)
    def patch(self,request):
        cart=get_cart(request)
        if not cart:return Response({'detail':'Cart is empty.'},status=404)
        try: row=cart.items.get(pk=request.data.get('item_id'))
        except CartItem.DoesNotExist:return Response({'detail':'Cart item not found.'},status=404)
        qty=request.data.get('quantity')
        if not isinstance(qty,int) or not 1<=qty<=99:return Response({'quantity':'Enter an integer from 1 to 99.'},status=400)
        row.quantity=qty;row.save(update_fields=['quantity']);return Response(cart_payload(cart))
    def delete(self,request):
        cart=get_cart(request)
        if not cart:return Response(status=204)
        item_id=request.data.get('item_id') or request.query_params.get('item_id')
        if item_id: cart.items.filter(pk=item_id).delete()
        else: cart.items.all().delete()
        return Response(cart_payload(cart))

class CheckoutView(APIView):
    authentication_classes=[JWTAuthentication];permission_classes=[AllowAny]
    def post(self,request):
        serializer=CheckoutSerializer(data=request.data);serializer.is_valid(raise_exception=True);data=serializer.validated_data
        cart=get_cart(request)
        if not cart:return Response({'detail':'Your cart is empty.'},status=400)
        items=list(cart.items.select_related('variant__product__category').all())
        if not items:return Response({'detail':'Your cart is empty.'},status=400)
        if request.user.is_authenticated and data.get('address_id'):
            try: saved=Address.objects.get(pk=data['address_id'],user=request.user)
            except Address.DoesNotExist:return Response({'address_id':'Address not found.'},status=400)
            address={'name':saved.full_name,'phone':saved.phone,'line1':saved.line1,'line2':saved.line2,'city':saved.city,'state':saved.state,'pincode':saved.pincode}
        else: address={'name':data.get('name') or request.user.get_full_name(),'phone':data.get('phone') or request.user.phone,'line1':data.get('line1'),'line2':data.get('line2',''),'city':data.get('city'),'state':data.get('state'),'pincode':data.get('pincode')}
        now=timezone.now(); reservation=now+timedelta(minutes=settings.ONLINE_PAYMENT_RESERVATION_MINUTES) if data['payment_method']=='razorpay' else None
        try:
            with transaction.atomic():
                subtotal=Decimal('0');discount=Decimal('0');lines=[]
                for row in items:
                    variant=ProductVariant.objects.select_for_update().select_related('product__category').get(pk=row.variant_id)
                    if not variant.is_active or not variant.product.is_visible: raise ValueError('An item in your cart is no longer available.')
                    updated=ProductVariant.objects.filter(pk=variant.pk,stock__gte=row.quantity).update(stock=F('stock')-row.quantity)
                    if not updated: raise ValueError(f'Not enough stock for {variant.product.name} ({variant.size}).')
                    unit, pct=best_discount(variant,now); base=money(variant.price*row.quantity); sale=money((variant.price-unit)*row.quantity)
                    subtotal+=base;discount+=sale;lines.append((variant,row.quantity,unit,sale))
                rule=ShippingRule.objects.filter(is_active=True).order_by('-updated_at').first()
                payable=money(subtotal-discount)
                ship=Decimal('0') if rule and rule.free_shipping_above is not None and payable>=rule.free_shipping_above else (rule.flat_fee if rule else Decimal('0'))
                tax_rate=Decimal(settings.GST_RATE_PERCENT or '0'); tax=money(payable*tax_rate/100)
                order=Order.objects.create(user=request.user if request.user.is_authenticated else None,
                    guest_name='' if request.user.is_authenticated else address['name'],guest_phone='' if request.user.is_authenticated else address['phone'],
                    guest_email=data.get('email',''),shipping_address=address,payment_method=data['payment_method'],
                    payment_status=Order.PaymentStatus.PENDING,subtotal=money(subtotal),discount_total=money(discount),
                    shipping_fee=money(ship),tax_rate_percent=tax_rate,tax_amount=tax,total=money(payable+ship+tax),reservation_expires_at=reservation)
                for variant,qty,unit,sale in lines:
                    OrderItem.objects.create(order=order,variant=variant,product_name=variant.product.name,sku=variant.sku,size=variant.size,color=variant.color,
                        quantity=qty,unit_price=unit,discount_amount=sale,line_total=money(unit*qty))
                if data['payment_method']=='razorpay': Payment.objects.create(order=order,amount=order.total)
                cart.items.all().delete()
        except ValueError as exc:return Response({'detail':str(exc)},status=409)
        result=OrderSerializer(order).data;result['guest_access_token']=str(order.guest_access_token)
        return Response(result,status=201)

class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=OrderSerializer
    def get_queryset(self):
        qs=Order.objects.prefetch_related('items').order_by('-created_at')
        if self.request.user.is_authenticated and self.request.user.is_store_admin:
            if self.request.query_params.get('status'): qs=qs.filter(status=self.request.query_params['status'])
            if self.request.query_params.get('payment_method'): qs=qs.filter(payment_method=self.request.query_params['payment_method'])
            return qs
        return qs.filter(user=self.request.user) if self.request.user.is_authenticated else qs.none()
    def retrieve(self,request,*args,**kwargs):
        pk=kwargs.get('pk')
        order=Order.objects.prefetch_related('items').filter(pk=pk).first()
        if not order:return Response({'detail':'Order not found.'},status=404)
        allowed=request.user.is_authenticated and (request.user.is_store_admin or order.user_id==request.user.id)
        if order.user_id is None:allowed=allowed or request.query_params.get('access_token')==str(order.guest_access_token)
        return Response(OrderSerializer(order).data) if allowed else Response({'detail':'Order not found.'},status=404)
    def get_permissions(self): return [AllowAny()] if self.action=='retrieve' else [IsAuthenticated()]

class OrderAdminUpdateView(APIView):
    permission_classes=[StoreAdminOnly]
    def patch(self,request,order_id):
        try: order=Order.objects.get(pk=order_id)
        except Order.DoesNotExist:return Response({'detail':'Order not found.'},status=404)
        cancel_requested=False
        if 'status' in request.data:
            if request.data['status'] not in Order.Status.values:return Response({'status':'Invalid status.'},status=400)
            was_cancelled=order.status==Order.Status.CANCELLED
            order.status=request.data['status']
            cancel_requested=order.status==Order.Status.CANCELLED and not was_cancelled
        if request.data.get('mark_cod_paid'):
            if order.payment_method!='cod' or order.status!='delivered':return Response({'detail':'COD can be marked paid after delivery.'},status=400)
            order.payment_status=Order.PaymentStatus.PAID
        order.save()
        if cancel_requested:
            release_order_stock(order); order.refresh_from_db()
        return Response(OrderSerializer(order).data)

def create_razorpay_order(request,order_id):
    if request.user.is_authenticated:
        query=Order.objects.filter(pk=order_id,user=request.user,payment_method='razorpay',payment_status='pending')
    else:
        query=Order.objects.filter(pk=order_id,user__isnull=True,guest_access_token=request.data.get('access_token'),payment_method='razorpay',payment_status='pending')
    order=query.first()
    if not order:return Response({'detail':'Pending online order not found.'},status=404)
    key_id=settings.RAZORPAY_KEY_ID;secret=settings.RAZORPAY_KEY_SECRET
    if not key_id or not secret:return Response({'detail':'Online payment is not configured.'},status=503)
    import razorpay
    client=razorpay.Client(auth=(key_id,secret))
    try: remote=client.order.create({'amount':int(order.total*100),'currency':'INR','receipt':order.invoice_number})
    except Exception:return Response({'detail':'Payment provider is temporarily unavailable.'},status=502)
    payment=order.payments.first();payment.provider_order_id=remote['id'];payment.save(update_fields=['provider_order_id'])
    return Response({'key_id':key_id,'razorpay_order_id':remote['id'],'amount':remote['amount'],'currency':'INR','order_id':order.id})

class RazorpayOrderCreateView(APIView):
    permission_classes=[AllowAny]
    def post(self,request,order_id):return create_razorpay_order(request,order_id)

class RazorpayVerifyView(APIView):
    permission_classes=[AllowAny]
    def post(self,request):
        pay_order=request.data.get('razorpay_order_id','');pay_id=request.data.get('razorpay_payment_id','');signature=request.data.get('razorpay_signature','')
        payments=Payment.objects.filter(provider_order_id=pay_order).select_related('order')
        if request.user.is_authenticated: payments=payments.filter(order__user=request.user)
        else: payments=payments.filter(order__user__isnull=True,order__guest_access_token=request.data.get('access_token'))
        payment=payments.first()
        if not payment:return Response({'detail':'Payment order not found.'},status=404)
        if not verify_razorpay_signature(pay_order,pay_id,signature,settings.RAZORPAY_KEY_SECRET):return Response({'detail':'Payment signature verification failed.'},status=400)
        with transaction.atomic():
            order=Order.objects.select_for_update().get(pk=payment.order_id)
            if order.payment_status!=Order.PaymentStatus.PAID:
                payment.provider_payment_id=pay_id;payment.status='paid';payment.signature_verified_at=timezone.now();payment.save()
                order.payment_status=Order.PaymentStatus.PAID;order.reservation_expires_at=None;order.save()
        return Response({'detail':'Payment verified.','order_id':order.id,'payment_status':order.payment_status})

class RazorpayWebhookView(APIView):
    authentication_classes=[];permission_classes=[AllowAny]
    def post(self,request):
        if not verify_webhook_signature(request.body,request.headers.get('X-Razorpay-Signature',''),settings.RAZORPAY_WEBHOOK_SECRET):return Response({'detail':'Invalid webhook signature.'},status=400)
        import json
        payload=json.loads(request.body or b'{}');event_id=request.headers.get('X-Razorpay-Event-Id') or payload.get('id')
        if not event_id:return Response({'detail':'Missing event id.'},status=400)
        try:
            with transaction.atomic():
                event,created=WebhookEvent.objects.get_or_create(provider_event_id=event_id,defaults={'event_type':payload.get('event','unknown')})
                if not created:return Response({'detail':'Already processed.'},status=200)
                entity=payload.get('payload',{}).get('payment',{}).get('entity',{})
                provider_order_id=entity.get('order_id');payment=Payment.objects.select_for_update().filter(provider_order_id=provider_order_id).first()
                if payment and payload.get('event') in ('payment.captured','order.paid'):
                    payment.provider_payment_id=entity.get('id','');payment.status='paid';payment.signature_verified_at=timezone.now();payment.save()
                    order=payment.order;order.payment_status=Order.PaymentStatus.PAID;order.reservation_expires_at=None;order.save()
        except Exception as exc:
            if exc.__class__.__name__=='IntegrityError':return Response({'detail':'Already processed.'},status=200)
            raise
        return Response({'detail':'Webhook processed.'})

class InvoiceView(APIView):
    authentication_classes=[JWTAuthentication];permission_classes=[AllowAny]
    def get(self,request,order_id):
        try:order=Order.objects.prefetch_related('items').get(pk=order_id)
        except Order.DoesNotExist:return Response({'detail':'Order not found.'},status=404)
        allowed=request.user.is_authenticated and (request.user.is_store_admin or order.user_id==request.user.id)
        if order.user_id is None:allowed=allowed or request.query_params.get('access_token')==str(order.guest_access_token)
        if not allowed:return Response({'detail':'Not found.'},status=404)
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4
        import io
        buffer=io.BytesIO();pdf=canvas.Canvas(buffer,pagesize=A4);width,height=A4;y=height-48
        pdf.setTitle(f'Invoice {order.invoice_number}');pdf.setFont('Helvetica-Bold',18);pdf.drawString(44,y,'Sarojini');y-=26
        pdf.setFont('Helvetica',10);pdf.drawString(44,y,'Bheruji Gali, Bikaner, Rajasthan, India');y-=24
        pdf.drawString(44,y,f'Invoice: {order.invoice_number}    Date: {order.created_at:%d %b %Y}');y-=18
        pdf.drawString(44,y,f'Ship to: {order.shipping_address.get("name",order.guest_name)} | {order.shipping_address.get("phone",order.guest_phone)}');y-=18
        pdf.drawString(44,y,f'{order.shipping_address.get("line1","")}, {order.shipping_address.get("city","")}, {order.shipping_address.get("state","")} - {order.shipping_address.get("pincode","")}');y-=32
        pdf.setFont('Helvetica-Bold',10);pdf.drawString(44,y,'Item');pdf.drawString(330,y,'Qty');pdf.drawString(390,y,'Unit');pdf.drawString(470,y,'Total');y-=16;pdf.setFont('Helvetica',9)
        for item in order.items.all():
            pdf.drawString(44,y,f'{item.product_name} ({item.size}, {item.color})'[:48]);pdf.drawRightString(355,y,str(item.quantity));pdf.drawRightString(440,y,f'Rs {item.unit_price:.2f}');pdf.drawRightString(550,y,f'Rs {item.line_total:.2f}');y-=16
            if y<100:pdf.showPage();y=height-50
        y-=12;pdf.drawRightString(550,y,f'Subtotal: Rs {order.subtotal:.2f}');y-=16
        pdf.drawRightString(550,y,f'Discount: -Rs {order.discount_total:.2f}');y-=16
        pdf.drawRightString(550,y,f'Shipping: Rs {order.shipping_fee:.2f}');y-=16
        pdf.drawRightString(550,y,f'GST ({order.tax_rate_percent}%): Rs {order.tax_amount:.2f}');y-=20
        pdf.setFont('Helvetica-Bold',12);pdf.drawRightString(550,y,f'Total: Rs {order.total:.2f}');pdf.save()
        response=HttpResponse(buffer.getvalue(),content_type='application/pdf');response['Content-Disposition']=f'attachment; filename="{order.invoice_number}.pdf"';return response
from django.contrib.auth import get_user_model
from django.db.models import Sum, Count
from django.utils import timezone
from rest_framework.viewsets import ReadOnlyModelViewSet
from .serializers import OrderSerializer

class AdminDashboardView(APIView):
    permission_classes=[StoreAdminOnly]
    def get(self,request):
        today=timezone.localdate()
        today_orders=Order.objects.filter(created_at__date=today)
        sales=today_orders.filter(payment_status=Order.PaymentStatus.PAID).aggregate(total=Sum('total'))['total'] or Decimal('0.00')
        recent=Order.objects.prefetch_related('items').order_by('-created_at')[:8]
        low_stock=ProductVariant.objects.select_related('product').filter(is_active=True,stock__lte=5).order_by('stock')[:20]
        all_sales=Order.objects.filter(payment_status=Order.PaymentStatus.PAID).aggregate(total=Sum('total'))['total'] or Decimal('0.00')
        return Response({'today_orders':today_orders.count(),'today_paid_sales':str(sales),'total_paid_sales':str(all_sales),
            'low_stock':[{'variant_id':v.id,'product':v.product.name,'size':v.size,'color':v.color,'stock':v.stock} for v in low_stock],
            'recent_orders':OrderSerializer(recent,many=True).data})

class AdminOrderListView(APIView):
    permission_classes=[StoreAdminOnly]
    def get(self,request):
        qs=Order.objects.prefetch_related('items').order_by('-created_at')
        if request.query_params.get('status'):qs=qs.filter(status=request.query_params['status'])
        if request.query_params.get('payment_method'):qs=qs.filter(payment_method=request.query_params['payment_method'])
        if request.query_params.get('payment_status'):qs=qs.filter(payment_status=request.query_params['payment_status'])
        page=self.paginate_queryset(qs) if hasattr(self,'paginate_queryset') else None
        return Response(OrderSerializer(qs[:100],many=True).data)

class AdminCustomerViewSet(ReadOnlyModelViewSet):
    permission_classes=[StoreAdminOnly]
    def list(self,request,*args,**kwargs):
        User=get_user_model(); qs=User.objects.filter(role='customer').annotate(order_count=Count('orders')).order_by('-date_joined')[:200]
        data=[{'id':u.id,'name':u.get_full_name(),'email':u.email,'phone':u.phone,'joined_at':u.date_joined,'order_count':u.order_count} for u in qs]
        return Response(data)
    def retrieve(self,request,pk=None):
        User=get_user_model()
        try:user=User.objects.get(pk=pk,role='customer')
        except User.DoesNotExist:return Response({'detail':'Customer not found.'},status=404)
        orders=Order.objects.filter(user=user).prefetch_related('items').order_by('-created_at')
        return Response({'customer':{'id':user.id,'name':user.get_full_name(),'email':user.email,'phone':user.phone},'orders':OrderSerializer(orders,many=True).data})


def release_order_stock(order):
    if order.stock_released_at: return
    with transaction.atomic():
        locked=Order.objects.select_for_update().get(pk=order.pk)
        if locked.stock_released_at: return
        for line in locked.items.select_related('variant').all():
            if line.variant_id: ProductVariant.objects.filter(pk=line.variant_id).update(stock=F('stock')+line.quantity)
        locked.stock_released_at=timezone.now(); locked.reservation_expires_at=None
        locked.save(update_fields=['stock_released_at','reservation_expires_at','updated_at'])

class CancelOrderView(APIView):
    authentication_classes=[JWTAuthentication]; permission_classes=[AllowAny]
    def post(self,request,order_id):
        try: order=Order.objects.get(pk=order_id)
        except Order.DoesNotExist:return Response({'detail':'Order not found.'},status=404)
        allowed=(request.user.is_authenticated and (request.user.is_store_admin or order.user_id==request.user.id))
        if order.user_id is None: allowed=allowed or request.data.get('access_token')==str(order.guest_access_token)
        if not allowed:return Response({'detail':'Order not found.'},status=404)
        if order.status not in (Order.Status.PLACED,Order.Status.CONFIRMED) or order.payment_status==Order.PaymentStatus.PAID:
            return Response({'detail':'This order can no longer be cancelled online.'},status=400)
        order.status=Order.Status.CANCELLED; order.save(update_fields=['status','updated_at']); release_order_stock(order)
        return Response(OrderSerializer(order).data)
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status

class CheckoutQuoteView(APIView):
    authentication_classes=[JWTAuthentication]; permission_classes=[AllowAny]
    def get(self,request):
        cart=get_cart(request)
        if not cart or not cart.items.exists(): return Response({'detail':'Your cart is empty.'},status=400)
        now=timezone.now(); subtotal=Decimal('0');discount=Decimal('0')
        for item in cart.items.select_related('variant__product__category'):
            variant=item.variant
            if not variant.is_active or not variant.product.is_visible: continue
            price,_=best_discount(variant,now); subtotal+=money(variant.price*item.quantity); discount+=money((variant.price-price)*item.quantity)
        subtotal=money(subtotal);discount=money(discount);payable=money(subtotal-discount)
        rule=ShippingRule.objects.filter(is_active=True).order_by('-updated_at').first()
        shipping=Decimal('0') if rule and rule.free_shipping_above is not None and payable>=rule.free_shipping_above else (rule.flat_fee if rule else Decimal('0'))
        tax_rate=Decimal(settings.GST_RATE_PERCENT or '0');tax=money(payable*tax_rate/100)
        return Response({'subtotal':str(subtotal),'discount_total':str(discount),'shipping_fee':str(money(shipping)),'tax_rate_percent':str(tax_rate),'tax_amount':str(tax),'total':str(money(payable+shipping+tax))})

