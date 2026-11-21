from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.accounts.forms import StudyRoutineForm
from apps.accounts.models import StudentProfile
from .availability import Slot, weekly_minutes
from . import style as study_style
from .forms import AvailabilityFormSet, StudyStyleForm
from .models import AvailabilityWindow, StudyStyleAnswer


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def routine(request):
    """Hábitos de estudo mais disponibilidade semanal, salvos juntos. A propriedade vem apenas da sessão."""
    # Contas criadas por admin/script podem ainda não ter perfil (mesma regra da página de configurações).
    profile = StudentProfile.objects.filter(user=request.user).first() or StudentProfile(user=request.user)
    bound = request.method == "POST"
    form = StudyRoutineForm(request.POST if bound else None, instance=profile)
    formset = AvailabilityFormSet(
        request.POST if bound else None,
        queryset=AvailabilityWindow.objects.filter(user=request.user),
        form_kwargs={"user": request.user},
    )
    if bound and form.is_valid() and formset.is_valid():
        try:
            with transaction.atomic():
                saved = form.save()
                formset.save()
        except (IntegrityError, ValidationError):
            form.add_error(None, "Não foi possível salvar. Confira os horários e tente novamente.")
        else:
            slots = [
                Slot(w.weekday, w.start_time, w.end_time)
                for w in AvailabilityWindow.objects.filter(user=request.user)
            ]
            available = weekly_minutes(slots)
            if not slots:
                messages.warning(request, "Rotina salva, mas você ainda não informou horários disponíveis.")
            elif saved.weekly_goal_hours * 60 > available:
                messages.warning(
                    request,
                    f"Rotina salva. Sua meta ({saved.weekly_goal_hours} h por semana) é maior que o tempo "
                    f"disponível informado ({available / 60:.1f} h). O plano vai priorizar o que couber.",
                )
            else:
                messages.success(request, "Rotina salva com sucesso.")
            answered = StudyStyleAnswer.objects.filter(user=request.user).exists()
            return redirect("planner:routine" if answered else "planner:style")
    return render(request, "planner/routine.html", {"form": form, "formset": formset})


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def style(request):
    """Questionário de estilo; respostas e pontuação pertencem ao usuário autenticado."""
    saved = {answer.question_key: answer.value for answer in StudyStyleAnswer.objects.filter(user=request.user)}
    bound = request.method == "POST"
    form = StudyStyleForm(request.POST if bound else None, initial=saved)
    if bound and form.is_valid():
        values = form.cleaned_values()
        try:
            with transaction.atomic():
                for key, value in values.items():
                    StudyStyleAnswer.objects.update_or_create(
                        user=request.user,
                        question_key=key,
                        defaults={"value": value},
                    )
                profile = StudentProfile.objects.filter(user=request.user).first() or StudentProfile(user=request.user)
                profile.procrastination_level = study_style.procrastination_level(
                    study_style.compute_scores(values)
                )
                profile.save()
        except (IntegrityError, ValidationError):
            form.add_error(None, "Não foi possível salvar. Tente novamente.")
        else:
            messages.success(request, "Respostas salvas. Veja abaixo como o plano vai se adaptar ao seu ritmo.")
            return redirect("planner:style")
    complete = len(saved) == len(study_style.QUESTIONS)
    summary = study_style.describe(study_style.compute_scores(saved)) if complete else []
    return render(request, "planner/style.html", {"form": form, "summary": summary})
