import re

from django.views.debug import SafeExceptionReporterFilter


class DatabaseSecretFilter(SafeExceptionReporterFilter):
    """Treat database connection strings as secrets in Django's production error reports."""

    hidden_settings = re.compile(
        SafeExceptionReporterFilter.hidden_settings.pattern + "|DATABASE_URL", re.IGNORECASE,
    )
