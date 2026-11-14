"""Translate the Neon URL into Django settings without logging connection secrets."""

from django.core.exceptions import ImproperlyConfigured
from django.views.decorators.debug import sensitive_variables
from psycopg.conninfo import conninfo_to_dict


@sensitive_variables("url", "params", "password")
def neon_database(url, *, connect_timeout=15, conn_max_age=0):
    if not url or not url.startswith(("postgresql://", "postgres://")):
        raise ImproperlyConfigured("Defina NEON_DATABASE_URL com uma URL PostgreSQL válida.")
    try:
        params = conninfo_to_dict(url)
    except Exception:
        # libpq's parser errors may contain the original URL. Never propagate them.
        raise ImproperlyConfigured("NEON_DATABASE_URL inválida; confira a conexão no painel Neon.") from None

    host = params.pop("host", "")
    if not host.startswith("ep-") or not host.endswith(".neon.tech") or "," in host:
        raise ImproperlyConfigured("NEON_DATABASE_URL deve apontar para um único endpoint Neon.")
    if "-pooler" in host.split(".")[0]:
        raise ImproperlyConfigured("Use a conexão direta do Neon, sem pooling, nesta etapa.")
    if any(key in params for key in ("hostaddr", "service", "servicefile")):
        raise ImproperlyConfigured("Não substitua o destino Neon por parâmetros de serviço ou endereço.")

    name = params.pop("dbname", "")
    user = params.pop("user", "")
    password = params.pop("password", "")
    if not all((name, user, password)):
        raise ImproperlyConfigured("A URL Neon deve conter banco, role e senha.")

    params.setdefault("sslmode", "require")
    if params["sslmode"] not in {"require", "verify-ca", "verify-full"}:
        raise ImproperlyConfigured("A conexão Neon exige SSL obrigatório.")
    params.setdefault("channel_binding", "require")
    # Keep all libpq security parameters from the URL, including CA certificates.
    try:
        port = int(params.pop("port", "5432"))
        timeout = int(params.get("connect_timeout", connect_timeout))
        age = int(conn_max_age)
        if not (1 <= port <= 65535) or timeout <= 0 or age < 0:
            raise ValueError
    except (TypeError, ValueError):
        raise ImproperlyConfigured("Porta, timeout ou duração de conexão Neon inválidos.") from None
    params["connect_timeout"] = timeout

    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": name,
        "USER": user,
        "PASSWORD": password,
        "HOST": host,
        "PORT": port,
        "CONN_MAX_AGE": age,
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": params,
    }
