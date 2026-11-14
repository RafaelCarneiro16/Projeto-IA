"""Public page scaffold shared by the modules, without account data queries."""

from django.shortcuts import render
from django.views.decorators.http import require_safe


@require_safe
def organization_page(request, *, title, module):
    return render(request, "core/organization.html", {"page_title": title, "draft_module": module})
