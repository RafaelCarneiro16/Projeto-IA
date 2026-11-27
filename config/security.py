import re
import logging
from django.conf import settings

from django.views.debug import SafeExceptionReporterFilter


class DatabaseSecretFilter(SafeExceptionReporterFilter):
    """Treat database connection strings as secrets in Django's production error reports."""

    hidden_settings = re.compile(
        SafeExceptionReporterFilter.hidden_settings.pattern + "|DATABASE_URL", re.IGNORECASE,
    )

    def is_active(self, request):
        # Honor sensitive_variables even on local DEBUG error pages.
        return True


class SecretRedactionFilter(logging.Filter):
    """Last defense for configured console logs, including exception messages."""
    def filter(self, record):
        def redact(value):
            key = getattr(settings, 'OPENAI_API_KEY', '') if settings.configured else ''
            if key:
                value = value.replace(key, '[REDACTED]')
            return re.sub(r'\bsk-[A-Za-z0-9_-]{10,}', '[REDACTED]', value)
        record.msg = redact(record.getMessage())
        record.args = ()
        if record.exc_info:
            record.exc_text = redact(logging.Formatter().formatException(record.exc_info))
            record.exc_info = None
        if record.stack_info:
            record.stack_info = redact(record.stack_info)
        return True
