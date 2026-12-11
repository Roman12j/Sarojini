import hashlib
import hmac

def verify_razorpay_signature(order_id, payment_id, signature, secret):
    if not (order_id and payment_id and signature and secret): return False
    expected=hmac.new(secret.encode(),f'{order_id}|{payment_id}'.encode(),hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected,signature)

def verify_webhook_signature(body, signature, secret):
    if not (signature and secret): return False
    expected=hmac.new(secret.encode(),body,hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected,signature)
