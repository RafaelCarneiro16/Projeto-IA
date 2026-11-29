"""One canonical recurring series, materialized into the existing calendar."""
from datetime import datetime, timedelta
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from apps.accounts.models import User, StudentProfile, ProfileObservation
from .models import Event, RoutineCommitment, RoutineException


def occurrences(series):
    day = series.start_date
    while day <= series.end_date:
        if day.weekday() in series.weekdays:
            start = timezone.make_aware(datetime.combine(day, series.start_time))
            end_day = day + timedelta(days=int(series.end_time <= series.start_time))
            end = timezone.make_aware(datetime.combine(end_day, series.end_time))
            yield day, start, end
        day += timedelta(days=1)


def category(kind):
    return {'class': 'class', 'rest': 'break', 'sleep': 'break'}.get(kind, 'personal')


def preserve_observations(series):
    if not series.pk:return
    Event.objects.filter(user_id=series.user_id,routine_series=series,routine_override=False).filter(
        Q(start__lt=timezone.now())|Q(class_reflection__isnull=False)|Q(actual_started_at__isnull=False)|Q(status__in=['done','partial','missed'])
    ).update(routine_override=True,updated_at=timezone.now())


@transaction.atomic
def save_series(series):
    User.objects.select_for_update().get(pk=series.user_id)
    series.full_clean()
    if not series.active:
        raise ValidationError('Reative a série antes de alterar seus horários.')
    existing = RoutineCommitment.objects.filter(user_id=series.user_id, active=True, title__iexact=series.title,
        kind=series.kind, start_time=series.start_time, end_time=series.end_time, weekdays=series.weekdays,
        start_date=series.start_date, end_date=series.end_date).exclude(pk=series.pk).first()
    if existing:
        raise ValidationError('Esse compromisso recorrente já está cadastrado.')
    preserve_observations(series)
    # Preserve edited/deleted single occurrences, including when editing the series.
    skipped = set(RoutineException.objects.filter(series_id=series.pk).values_list('date', flat=True)) if series.pk else set()
    overrides = set(Event.objects.filter(routine_series_id=series.pk, routine_override=True).values_list('routine_date', flat=True)) if series.pk else set()
    proposed = [(day, start, end) for day, start, end in occurrences(series) if day not in skipped | overrides]
    if not proposed:
        raise ValidationError('Não há ocorrências nos dias e datas escolhidos.')
    conflicts = Event.objects.filter(user_id=series.user_id, start__lt=proposed[-1][2], end__gt=proposed[0][1])
    if series.pk:
        conflicts = conflicts.exclude(routine_series_id=series.pk, routine_override=False)
    conflicts = list(conflicts)
    for day, start, end in proposed:
        conflict = next((e for e in conflicts if e.start < end and e.end > start), None)
        if conflict:
            raise ValidationError(f'Conflito em {day:%d/%m/%Y} com “{conflict.title}”. Ajuste os horários antes de confirmar.')
    series.save()
    Event.objects.filter(routine_series=series, routine_override=False).delete()
    for day, start, end in proposed:
        Event.objects.create(user_id=series.user_id, title=series.title, category=category(series.kind),
            start=start, end=end, routine_series=series, routine_date=day)
    profile, _ = StudentProfile.objects.get_or_create(user_id=series.user_id)
    profile.routine_reviewed_at = timezone.now()
    profile.save(update_fields=['routine_reviewed_at'])
    ProfileObservation.objects.create(user_id=series.user_id, section='routine', provenance='confirmed',
        data={'series_id': series.pk, 'origin': series.origin, 'occurrences': len(proposed)})
    return series


@transaction.atomic
def remove_series(series):
    User.objects.select_for_update().get(pk=series.user_id)
    series = RoutineCommitment.objects.select_for_update().get(pk=series.pk, user_id=series.user_id)
    preserve_observations(series)
    # Series removal is explicit; individually edited occurrences remain as standalone events.
    Event.objects.filter(routine_series=series, routine_override=False).delete()
    Event.objects.filter(routine_series=series, routine_override=True).update(routine_series=None, routine_date=None, routine_override=False)
    series.active = False
    series.save(update_fields=['active', 'updated_at'])
    ProfileObservation.objects.create(user_id=series.user_id, section='routine', provenance='confirmed', data={'removed_series_id': series.pk})


@transaction.atomic
def confirm_draft(user, draft, rows, expected_version, description, retain, constraints=''):
    from .models import RoutineDraft
    User.objects.select_for_update().get(pk=user.pk)
    draft = RoutineDraft.objects.select_for_update().get(pk=draft.pk, user=user)
    if draft.status == 'confirmed':
        return False
    if draft.status != 'draft':
        raise ValidationError('A interpretação ainda está em andamento. Aguarde antes de confirmar.')
    if draft.version != expected_version:
        raise ValidationError('A proposta mudou em outra aba. Recarregue antes de confirmar.')
    for row in rows:
        series = RoutineCommitment(user=user, origin='assisted', **row)
        save_series(series)
    profile, _ = StudentProfile.objects.get_or_create(user=user)
    profile.routine_description = description if retain else ''
    profile.routine_context = constraints
    profile.routine_reviewed_at = timezone.now()
    profile.save(update_fields=['routine_description', 'routine_context', 'routine_reviewed_at'])
    # Raw conversation used only while configuring. Retention of the original is opt-in.
    draft.history = []; draft.original_description = ''
    draft.proposal = []; draft.questions = []; draft.retain_description = retain
    draft.status = 'confirmed'; draft.version += 1
    draft.save()
    return True
