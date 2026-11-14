from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe


@require_safe
def index(request):
    """Public entry point, without querying academic account data."""
    return render(request, "core/index.html")


@require_safe
def health(request):
    """Process liveness only; this does not verify database readiness."""
    response = JsonResponse({"status": "ok"})
    response["Cache-Control"] = "no-store"
    return response


def csrf_failure(request, reason=""):
    # Do not expose the underlying CSRF diagnostic or form data to the UI.
    return render(request, "403.html", status=403)
