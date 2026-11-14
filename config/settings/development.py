"""Local development, with PostgreSQL and all security middleware enabled."""

from .base import *  # noqa: F403
from config.environment import env

DEBUG = env.bool("DJANGO_DEBUG", default=True)
ALLOWED_HOSTS = env.list(
    "DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1", "[::1]"]
)
