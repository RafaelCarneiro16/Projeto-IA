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
    from apps.calendar_app.execution import task_status
    task_status(request.user,task,'planned' if task.completed else 'done')
    messages.success(request, "Atividade atualizada.")
    return redirect("study_plans:index")


@never_cache
@login_required
@require_safe
def detail(request,pk):
    from django.utils import timezone
    plan=get_object_or_404(StudyPlan.objects.prefetch_related(Prefetch('tasks',queryset=StudyTask.objects.filter(user=request.user).select_related('scheduled_event')),'replanning_requests'),user=request.user,pk=pk)
    from .demand_forms import AwarenessForm
    return render(request,'study_plans/detail.html',{'plan':plan,'days_left':(plan.deadline-timezone.localdate()).days,
        'awareness_form':AwarenessForm(demand=plan.demand,initial={'known_on':plan.demand.known_on}) if plan.demand_id else None})


@login_required
@require_POST
def awareness(request,pk):
    from django.contrib import messages
    from django.db import transaction
    from apps.accounts.models import User
    from apps.assistant.models import LearningDemand
    from .demand_forms import AwarenessForm
    with transaction.atomic():
        User.objects.select_for_update().get(pk=request.user.pk)
        plan=get_object_or_404(StudyPlan,user=request.user,pk=pk)
        demand=get_object_or_404(LearningDemand.objects.select_for_update(),user=request.user,pk=plan.demand_id)
        form=AwarenessForm(request.POST,demand=demand)
        if form.is_valid():
            demand.known_on=form.cleaned_data['known_on'];demand.save(update_fields=['known_on','updated_at'])
            messages.success(request,'Data de conhecimento atualizada. Ela permanece separada da data de cadastro.')
        else:messages.error(request,' '.join(error for errors in form.errors.values() for error in errors))
    return redirect('study_plans:detail',pk=plan.pk)
