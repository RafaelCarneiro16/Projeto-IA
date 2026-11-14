from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_safe
from django.views.decorators.cache import never_cache
from django.db.models import Prefetch

from .models import StudyPlan, StudyTask


@never_cache
@require_safe
def index(request):
    plans = StudyPlan.objects.filter(user=request.user).prefetch_related(Prefetch("tasks", queryset=StudyTask.objects.filter(user=request.user))) if request.user.is_authenticated else []
    return render(request, "study_plans/index.html", {"plans": plans})


@never_cache
@login_required
@require_POST
def toggle_task(request, pk):
    task = get_object_or_404(StudyTask.objects.filter(user=request.user), pk=pk)
    task.completed = not task.completed
    task.save(update_fields=["completed", "updated_at"])
    messages.success(request, "Atividade atualizada.")
    return redirect("study_plans:index")
