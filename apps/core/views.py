from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe
from django.views.decorators.cache import never_cache


@never_cache
@require_safe
def index(request):
    context = {}
    if request.user.is_authenticated:
        from apps.accounts.profile_data import profile_progress, daily_summary
        context['setup'] = profile_progress(request.user)
        if context['setup']['complete']:
            context['daily'] = daily_summary(request.user)
    return render(request, "core/index.html", context)


@require_safe
def health(request):
    """Process liveness only; this does not verify database readiness."""
    response = JsonResponse({"status": "ok"})
    response["Cache-Control"] = "no-store"
    return response


def csrf_failure(request, reason=""):
    # Do not expose the underlying CSRF diagnostic or form data to the UI.
    return render(request, "403.html", status=403)
