import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError

from .models import OneTimeCode

CODE_TTL_MINUTES = 1
MAX_ATTEMPTS = 5
RESEND_WAIT_SECONDS = 60
logger = logging.getLogger(__name__)


class OtpDeliveryUnavailable(APIException):
    status_code = 503
    default_detail = "Hiện chưa thể gửi email OTP. Vui lòng thử lại sau hoặc liên hệ quản trị viên."
    default_code = "otp_delivery_unavailable"


def _hash_code(code):
    return hmac.new(settings.SECRET_KEY.encode(), code.encode(), hashlib.sha256).hexdigest()


def issue_code(email, purpose, payload=None):
    email = email.strip().lower()
    now = timezone.now()
    if OneTimeCode.objects.filter(email=email, purpose=purpose, created_at__gt=now - timedelta(seconds=RESEND_WAIT_SECONDS)).exists():
        raise ValidationError({"detail": "Vui lòng đợi một phút trước khi yêu cầu mã mới."})

    OneTimeCode.objects.filter(email=email, purpose=purpose, is_used=False).update(is_used=True)
    raw_code = f"{secrets.randbelow(1_000_000):06d}"
    record = OneTimeCode.objects.create(
        email=email,
        purpose=purpose,
        code_hash=_hash_code(raw_code),
        payload=payload or {},
        expires_at=now + timedelta(minutes=CODE_TTL_MINUTES),
    )
    subject = {
        OneTimeCode.Purpose.REGISTER: "Mã xác thực LabSpace",
        OneTimeCode.Purpose.PASSWORD_RESET: "Mã đặt lại mật khẩu LabSpace",
        OneTimeCode.Purpose.EMAIL_CHANGE: "Mã xác nhận đổi email LabSpace",
    }[purpose]
    try:
        sent = send_mail(
            subject,
            f"Mã xác thực của bạn là: {raw_code}\nMã có hiệu lực trong {CODE_TTL_MINUTES} phút và chỉ sử dụng một lần.\n\nNếu bạn không yêu cầu mã này, hãy bỏ qua email.",
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=False,
        )
    except Exception as error:
        record.delete()
        if not isinstance(error, (OSError, ValueError)):
            raise
        logger.warning(
            "OTP mail delivery failed for %s (%s, SMTP status %s).",
            purpose, type(error).__name__, getattr(error, "smtp_code", "unknown"),
        )
        raise OtpDeliveryUnavailable() from None

    if not sent:
        record.delete()
        logger.warning("The mail backend did not send the OTP for %s.", purpose)
        raise OtpDeliveryUnavailable()


def consume_code(email, purpose, raw_code, *, expected_payload=None):
    now = timezone.now()
    error_detail = None
    consumed_record = None
    with transaction.atomic():
        record = (
            OneTimeCode.objects.select_for_update()
            .filter(
                email=email.strip().lower(),
                purpose=purpose,
                is_used=False,
                created_at__gt=now - timedelta(minutes=CODE_TTL_MINUTES),
                expires_at__gt=now,
            )
            .order_by("-created_at")
            .first()
        )
        if (
            record is None
            or record.attempts >= MAX_ATTEMPTS
            or (expected_payload is not None and record.payload != expected_payload)
        ):
            error_detail = "Mã không đúng hoặc đã hết hạn. Hãy yêu cầu mã mới."
        elif not hmac.compare_digest(record.code_hash, _hash_code(raw_code)):
            record.attempts += 1
            if record.attempts >= MAX_ATTEMPTS:
                record.is_used = True
            record.save(update_fields=["attempts", "is_used"])
            error_detail = "Mã không đúng hoặc đã hết hạn. Hãy kiểm tra lại."
        else:
            record.is_used = True
            record.save(update_fields=["is_used"])
            consumed_record = record

    # Raise only after leaving atomic so a failed attempt remains counted.
    if error_detail:
        raise ValidationError({"code": error_detail})
    return consumed_record
