import hmac
import hashlib
import os
import json
from django.conf import settings

def generate_signature(payload: dict) -> str:
    secret = settings.SECRET_KEY.encode()
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    signature = hmac.new(secret, payload_bytes, hashlib.sha256).hexdigest()
    return signature
