from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.http import Http404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from apps.accounts.models import StudentProfile, User, ProfileObservation
from apps.accounts.profile_views import profile_context
from apps.planner.models import AvailabilityWindow
from apps.assistant.providers import ProviderUnavailable
from apps.assistant.limits import LimitReached
from .models import RoutineCommitment, RoutineDraft
from .routine_forms import RoutineForm, RoutineMessageForm, RoutineProposalFormSet, RoutineDescriptionForm
from .routine_services import save_series, remove_series, confirm_draft
from .routine_interpreter import interpret


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def routine(request):
    if request.method=='GET':return redirect(reverse('calendar_app:index')+'?view=routine')
    profile = StudentProfile.objects.filter(user=request.user).first() or StudentProfile(user=request.user)
    description = RoutineDescriptionForm(request.POST if request.method == 'POST' else None,
        initial={'description': profile.routine_description, 'retain': bool(profile.routine_description), 'constraints': profile.routine_context})
    if request.method == 'POST' and description.is_valid():
        profile.routine_description = description.cleaned_data['description'] if description.cleaned_data['retain'] else ''
        profile.routine_context = description.cleaned_data['constraints']
        profile.routine_reviewed_at = timezone.now()
        if profile.pk:
            profile.save(update_fields=['routine_description', 'routine_context', 'routine_reviewed_at'])
        else:
            profile.save()
        messages.success(request, 'Rotina revisada. Horários são cadastrados separadamente, com sua confirmação.')
        return redirect('accounts:routine')
    context = profile_context(request.user, 'routine')
    context.update(description_form=description, commitments=RoutineCommitment.objects.filter(user=request.user, active=True),
        availability=AvailabilityWindow.objects.filter(user=request.user))
    return render(request, 'accounts/routine.html', context)


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def routine_edit(request, pk=None):
    series = get_object_or_404(RoutineCommitment, pk=pk, user=request.user, active=True) if pk else RoutineCommitment(user=request.user)
    initial={}
    if not pk and request.GET.get('copy'):
        if not request.GET['copy'].isdecimal():raise Http404
        source=get_object_or_404(RoutineCommitment,user=request.user,pk=request.GET['copy'],active=True)
        initial={name:getattr(source,name) for name in ('title','kind','weekdays','start_time','end_time','start_date','end_date')}
    form = RoutineForm(request.POST if request.method == 'POST' else None, instance=series,initial=initial)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                saved=save_series(form.save(commit=False))
                if form.cleaned_data.get('second_start'):
                    from copy import copy
                    second=copy(saved);second.pk=None
                    second.start_time=form.cleaned_data['second_start'];second.end_time=form.cleaned_data['second_end']
                    save_series(second)
        except (ValidationError, IntegrityError) as error:
            form.add_error(None, error if isinstance(error, ValidationError) else 'A rotina mudou. Recarregue a página.')
        else:
            messages.success(request, 'Série recorrente salva na sua agenda.')
            return redirect('accounts:routine')
    context = profile_context(request.user, 'routine')
    context.update(form=form, editing=bool(pk), series=series,agenda_view='routine')
    return render(request, 'accounts/routine_form.html', context)


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def routine_delete(request, pk):
    series = get_object_or_404(RoutineCommitment, pk=pk, user=request.user, active=True)
    if request.method == 'POST':
        remove_series(series)
        messages.success(request, 'Série removida. Ocorrências editadas individualmente foram preservadas.')
        return redirect('accounts:routine')
    return render(request, 'core/confirm_delete.html', {'object': series, 'return_url': '/contas/perfil/rotina/',
        'delete_warning': 'Remove toda a série da agenda. Ocorrências editadas individualmente serão preservadas.'})


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def routine_assistant(request):
    if request.method=='GET':return redirect(reverse('assistant:index')+'?entry=routine')
    # No GET creates drafts; ownership always comes from the authenticated session.
    active = RoutineDraft.objects.filter(user=request.user, status__in=['draft', 'interpreting'])
    draft = active.order_by('-updated_at').first()
    message_form = RoutineMessageForm()
    formset = None
    description_form = RoutineDescriptionForm(initial={'description': draft.original_description if draft else ''})
    error = ''
    action = request.POST.get('action')
    if request.method == 'POST' and draft and draft.status == 'interpreting':
        if draft.updated_at > timezone.now() - timedelta(minutes=5):
            action = None
            error = 'Uma interpretação já está em andamento. Aguarde e recarregue a página antes de continuar.'
        else:
            # Recover only the editable draft, never replay a paid request.
            RoutineDraft.objects.filter(pk=draft.pk, status='interpreting').update(status='draft')
            draft.status = 'draft'
    if request.method == 'POST' and action == 'discard':
        with transaction.atomic():
            User.objects.select_for_update().get(pk=request.user.pk)
            if draft:
                current = RoutineDraft.objects.select_for_update().get(pk=draft.pk, user=request.user)
                if current.status == 'draft': current.delete()
        return redirect('accounts:routine_assistant')
    if request.method == 'POST' and action == 'interpret':
        message_form = RoutineMessageForm(request.POST)
        if message_form.is_valid():
            # Claim briefly; never hold user/financial locks during a network request.
            claimed = False
            with transaction.atomic():
                User.objects.select_for_update().get(pk=request.user.pk)
                draft = active.select_for_update().order_by('-updated_at').first()
                if draft is None:
                    draft = RoutineDraft.objects.create(user=request.user)
                if draft.status != 'draft' or str(draft.version) != request.POST.get('version', '1'):
                    error = 'A proposta mudou em outra aba. Recarregue antes de continuar.'
                else:
                    draft.status = 'interpreting'
                    draft.save(update_fields=['status', 'updated_at'])
                    claimed = True
            if claimed:
                try:
                    history, rows, questions = interpret(request.user, draft, message_form.cleaned_data['text'], message_form.cleaned_data['use_external'])
                except (ProviderUnavailable, LimitReached):
                    error = 'A consulta externa não está disponível neste momento. Sua proposta está preservada; você pode continuar manualmente.'
                except (ValidationError, KeyError, TypeError) as exc:
                    error = '; '.join(exc.messages) if isinstance(exc, ValidationError) else 'Não foi possível interpretar. Revise ou configure manualmente.'
                else:
                    draft.history, draft.proposal, draft.questions = history, rows, questions
                    if not draft.original_description:
                        draft.original_description = message_form.cleaned_data['text']
                    draft.version += 1
                finally:
                    draft.status = 'draft'
                    draft.save()
                if not error:
                    return redirect('accounts:routine_assistant')
    if draft:
        initial = [dict(row, start_date=timezone.localdate(), end_date=timezone.localdate()+timedelta(days=90)) for row in draft.proposal]
        formset = RoutineProposalFormSet(request.POST if action == 'confirm' else None, initial=initial)
        description_form = RoutineDescriptionForm(request.POST if action == 'confirm' else None, initial={'description': draft.original_description})
        if request.method == 'POST' and action == 'confirm':
            if request.POST.get('confirmed') != 'yes':
                error = 'Confirme explicitamente os compromissos antes de registrar.'
            elif formset.is_valid() and description_form.is_valid():
                rows = [{key: value for key, value in form.cleaned_data.items() if key in RoutineCommitmentFormFields}
                        for form in formset if form.cleaned_data and not form.cleaned_data.get('DELETE')]
                if not rows:
                    error = 'Mantenha pelo menos um compromisso na proposta.'
                else:
                    try:
                        confirm_draft(request.user, draft, rows, int(request.POST.get('version', '0')),
                            description_form.cleaned_data['description'], description_form.cleaned_data['retain'],
                            description_form.cleaned_data['constraints'])
                    except (ValidationError, IntegrityError, ValueError) as exc:
                        error = '; '.join(exc.messages) if isinstance(exc, ValidationError) else 'A proposta mudou. Recarregue a página.'
                    else:
                        messages.success(request, 'Rotina confirmada e registrada na agenda.')
                        return redirect('accounts:routine')
    context = profile_context(request.user, 'routine')
    context.update(draft=draft, message_form=message_form, proposal_formset=formset, description_form=description_form, routine_error=error)
    return render(request, 'accounts/routine_assistant.html', context)


RoutineCommitmentFormFields = {'title', 'kind', 'weekdays', 'start_time', 'end_time', 'start_date', 'end_date'}
