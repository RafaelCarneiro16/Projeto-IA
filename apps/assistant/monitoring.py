from contextlib import contextmanager
import time

from .models import ComponentRun
from .models import Interaction
from django.utils import timezone


@contextmanager
def track(interaction,component):
    start=time.monotonic()
    Interaction.objects.filter(pk=interaction.pk, status='processing').update(heartbeat_at=timezone.now())
    try:
        yield
    except Exception:
        ComponentRun.objects.create(interaction=interaction,component=component,status='failed',duration_ms=int((time.monotonic()-start)*1000))
        raise
    else:
        ComponentRun.objects.create(interaction=interaction,component=component,status='succeeded',duration_ms=int((time.monotonic()-start)*1000))
