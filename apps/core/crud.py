from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def edit_record(request, *, model, form_class, title, return_name, pk=None, initial=None):
    obj = get_object_or_404(model.objects.filter(user=request.user), pk=pk) if pk else model(user=request.user)
    initial = dict(initial or {})
    # Relation querystrings are only initial values; the form's queryset enforces ownership.
    for name in ("semester", "subject", "plan"):
        if name in request.GET:
            initial[name] = request.GET[name]
    if model._meta.model_name == "event" and request.GET.get("start"):
        from django.utils.dateparse import parse_datetime
        from datetime import timedelta
        try:
            start = parse_datetime(request.GET["start"])
            if start:
                initial.update(start=start, end=start + timedelta(hours=1))
        except ValueError:
            pass
    form = form_class(request.POST if request.method == "POST" else None, instance=obj, user=request.user, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                if model._meta.model_name == 'event':
                    from apps.accounts.models import User
                    User.objects.select_for_update().get(pk=request.user.pk)
                form.save()
        except (IntegrityError, ValidationError):
            form.add_error(None, "Não foi possível salvar. Confira as relações e tente novamente.")
        else:
            messages.success(request, "Registro salvo com sucesso.")
            return redirect(return_name)
    delete_routes = {"semester": "academics:semester_delete", "subject": "academics:subject_delete", "event": "calendar_app:event_delete", "studyplan": "study_plans:plan_delete", "studytask": "study_plans:task_delete"}
    delete_url = reverse(delete_routes[model._meta.model_name], args=[obj.pk]) if obj.pk else None
    return render(request, "core/model_form.html", {"form": form, "title": title, "return_url": reverse(return_name), "delete_url": delete_url})


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def delete_record(request, *, model, return_name, pk, warning=None):
    obj = get_object_or_404(model.objects.filter(user=request.user), pk=pk)
    if model._meta.model_name == 'event' and obj.routine_series_id:
        warning = 'Exclui apenas esta ocorrência. Os demais compromissos da série permanecem na agenda. Para remover a série inteira, use Minha rotina no perfil.'
    elif model._meta.model_name == 'event' and obj.study_task_id:
        warning = 'O bloco e a atividade vinculada no plano de estudos serão excluídos.'
    if request.method == "POST":
        with transaction.atomic():
            if model._meta.model_name == 'event' and obj.routine_series_id:
                from apps.accounts.models import User
                from apps.calendar_app.models import RoutineException
                User.objects.select_for_update().get(pk=request.user.pk)
                RoutineException.objects.get_or_create(series=obj.routine_series, date=obj.routine_date)
            obj.delete()
        messages.success(request, "Registro excluído.")
        return redirect(return_name)
    return render(request, "core/confirm_delete.html", {"object": obj, "return_url": reverse(return_name), "delete_warning": warning})
