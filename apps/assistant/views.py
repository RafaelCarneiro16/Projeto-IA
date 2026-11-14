from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe


@require_safe
def index(request):
    return render(request, "assistant/index.html")


@never_cache
@login_required(redirect_field_name=None)
@require_POST
def start_conversation(request):
    """Authenticated boundary only; no AI request or conversation is persisted yet."""
    return JsonResponse(
        {"detail": "As conversas com a IA ainda não estão disponíveis."}, status=501,
    )
