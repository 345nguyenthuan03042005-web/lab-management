from .production import *


if DB_ENGINE == "mssql":
    required_sql_settings = ("MSSQL_HOST", "MSSQL_USER", "MSSQL_PASSWORD")
    missing_sql_settings = [name for name in required_sql_settings if not os.getenv(name, "").strip()]
    if missing_sql_settings:
        raise RuntimeError(f"Set these SQL Server variables in Render Environment: {', '.join(missing_sql_settings)}.")

if os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS = [*ALLOWED_HOSTS, os.environ["RENDER_EXTERNAL_HOSTNAME"]]
CORS_ALLOWED_ORIGINS = [FRONTEND_URL.rstrip("/")]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

MIDDLEWARE = [MIDDLEWARE[0], "whitenoise.middleware.WhiteNoiseMiddleware", *MIDDLEWARE[1:]]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10
