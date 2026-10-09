from .base import *

DEBUG = False
if SECRET_KEY == "local-development-only-change-me":
    raise RuntimeError("DJANGO_SECRET_KEY must be set in production")
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_REFERRER_POLICY = "same-origin"
