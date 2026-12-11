from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from rest_framework import generics, status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from apps.commerce.models import Cart, CartItem
from .models import Address
from .serializers import RegisterSerializer, ProfileSerializer, AddressSerializer

User = get_user_model()
class StoreAdminOnly:
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_store_admin)

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data); serializer.is_valid(raise_exception=True)
        user = serializer.save(); tokens = RefreshToken.for_user(user)
        merge_guest_cart(user, request.headers.get('X-Cart-Token'))
        return Response({'user': ProfileSerializer(user).data, 'access': str(tokens.access_token), 'refresh': str(tokens)}, status=201)

class LoginThrottle(AnonRateThrottle):
    scope = 'login'
class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]
    def post(self, request):
        identity = request.data.get('username') or request.data.get('email') or ''
        username = User.objects.filter(email__iexact=identity).values_list('username', flat=True).first() if '@' in identity else identity
        user = authenticate(request, username=username, password=request.data.get('password'))
        if not user: return Response({'detail':'Invalid username/email or password.'}, status=401)
        merge_guest_cart(user, request.headers.get('X-Cart-Token'))
        tokens = RefreshToken.for_user(user)
        return Response({'user':ProfileSerializer(user).data, 'access':str(tokens.access_token), 'refresh':str(tokens)})

def merge_guest_cart(user, token):
    if not token: return
    try:
        guest = Cart.objects.get(token=token, user__isnull=True)
    except (Cart.DoesNotExist, ValueError): return
    cart, _ = Cart.objects.get_or_create(user=user)
    for item in guest.items.select_related('variant'):
        row, created = CartItem.objects.get_or_create(cart=cart, variant=item.variant, defaults={'quantity':item.quantity})
        if not created: row.quantity = min(row.quantity + item.quantity, 99); row.save(update_fields=['quantity'])
    guest.delete()

class PasswordResetThrottle(AnonRateThrottle): scope = 'password_reset'
class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]; throttle_classes = [PasswordResetThrottle]
    def post(self, request):
        email = (request.data.get('email') or '').strip()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk)); token = default_token_generator.make_token(user)
            frontend = settings.FRONTEND_PASSWORD_RESET_URL
            link = f'{frontend}?uid={uid}&token={token}'
            send_mail('Reset your Sarojini password', f'Reset your password using this link: {link}', None, [email])
        return Response({'detail':'If an account matches that email, reset instructions have been sent.'}, status=202)

class PasswordResetConfirmThrottle(AnonRateThrottle): scope = 'password_reset'
class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetConfirmThrottle]
    def post(self, request):
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(request.data.get('uid', ''))))
        except Exception: return Response({'detail':'Invalid or expired reset link.'}, status=400)
        token = request.data.get('token', '')
        password = request.data.get('password', '')
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError
        try: validate_password(password, user)
        except ValidationError as exc: return Response({'password':list(exc.messages)}, status=400)
        if not default_token_generator.check_token(user, token): return Response({'detail':'Invalid or expired reset link.'}, status=400)
        user.set_password(password); user.save(update_fields=['password'])
        return Response({'detail':'Password updated.'})

class ProfileView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request): return Response(ProfileSerializer(request.user).data)
    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True); serializer.is_valid(raise_exception=True); serializer.save()
        return Response(serializer.data)

class AddressViewSet(viewsets.ModelViewSet):
    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]
    def get_queryset(self): return Address.objects.filter(user=self.request.user)
    def perform_create(self, serializer): serializer.save(user=self.request.user)


class LogoutView(APIView):
    permission_classes=[IsAuthenticated]
    def post(self,request):
        try:RefreshToken(request.data.get('refresh','')).blacklist()
        except TokenError:return Response({'detail':'Invalid refresh token.'},status=400)
        return Response(status=204)
