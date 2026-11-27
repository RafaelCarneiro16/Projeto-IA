from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from apps.core.themes import theme_registry

register = template.Library()


@lru_cache(maxsize=64)
def _asset_digest(path, modified_ns, size):
    return sha256(Path(path).read_bytes()).hexdigest()[:12]


@register.simple_tag
def versioned_static(asset):
    """Invalidate browser caches when an appearance asset changes in place."""
    url = static(asset)
    source = finders.find(asset)
    if not source:
        return url
    source = Path(source)
    stat = source.stat()
    digest = _asset_digest(str(source), stat.st_mtime_ns, stat.st_size)
    return f"{url}?v={digest}"


@register.inclusion_tag("components/theme_head.html")
def appearance_head():
    """Appearance assets also work in the standalone, database-free 500 page."""
    return {"appearance_themes": theme_registry()}
