from contextlib import contextmanager
import time

from .models import ComponentRun


@contextmanager
def track(interaction,component):
    start=time.monotonic()
    try:
        yield
    except Exception:
        ComponentRun.objects.create(interaction=interaction,component=component,status='failed',duration_ms=int((time.monotonic()-start)*1000))
        raise
    else:
        ComponentRun.objects.create(interaction=interaction,component=component,status='succeeded',duration_ms=int((time.monotonic()-start)*1000))
