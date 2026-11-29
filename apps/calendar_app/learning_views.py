from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404,redirect,render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST,require_http_methods
from .models import Event,ClassReflection,ReviewRecommendation
from .learning_forms import ReflectionForm,AttemptForm
from .learning import save_reflection,confirm_review,complete_review,review_candidate,start_activity,dismiss_review


@never_cache
@login_required
@require_POST
def reflect(request,pk):
    event=get_object_or_404(Event,user=request.user,pk=pk,category='class')
    reflection=ClassReflection.objects.filter(user=request.user,event=event).first()
    form=ReflectionForm(request.POST,instance=reflection)
    if form.is_valid():
        try:save_reflection(request.user,event.pk,form.cleaned_data)
        except ValidationError as error:messages.error(request,' '.join(error.messages))
        else:messages.success(request,'Acompanhamento salvo. Suas percepções não são uma medição de domínio.')
    else:messages.error(request,'Confira as respostas do acompanhamento. '+str(form.errors.as_text()))
    return redirect('calendar_app:detail',pk=event.pk)


@never_cache
@login_required
@require_http_methods(['GET','POST'])
def review(request,pk):
    recommendation=get_object_or_404(ReviewRecommendation,user=request.user,pk=pk)
    form=AttemptForm(request.POST if request.method=='POST' and request.POST.get('action')=='complete' else None)
    if request.method=='POST':
        try:
            if request.POST.get('action')=='confirm' and request.POST.get('confirm')=='yes':
                event=confirm_review(request.user,pk,request.POST.get('version'),request.POST.get('start'))
                messages.success(request,'Revisão adicionada à sua agenda.');return redirect('calendar_app:detail',pk=event.pk)
            elif request.POST.get('action')=='dismiss' and request.POST.get('confirm')=='yes':
                dismiss_review(request.user,pk)
                messages.success(request,'Proposta dispensada. Nenhuma atividade foi alterada.');return redirect('calendar_app:index')
            elif request.POST.get('action')=='complete' and form.is_valid():
                data=dict(form.cleaned_data);minutes=data.pop('actual_minutes');next_review=data.pop('propose_next')
                complete_review(request.user,pk,data,minutes,next_review)
                messages.success(request,'Resultado registrado. A próxima proposta só entra na agenda se você confirmar.');return redirect('calendar_app:index')
        except ValidationError as error:form.add_error(None,error)
    candidate=review_candidate(recommendation)
    return render(request,'calendar/review.html',{'review':recommendation,'candidate':candidate,
        'proposal_version':recommendation.updated_at.isoformat(),'candidate_start':candidate[0].isoformat() if candidate else '',
        'form':form,'agenda_view':'day'})


@never_cache
@login_required
@require_POST
def start(request,pk):
    event=get_object_or_404(Event,user=request.user,pk=pk)
    try:start_activity(request.user,event.pk)
    except ValidationError as error:messages.error(request,' '.join(error.messages))
    else:messages.success(request,'Início registrado. Informe o tempo realizado quando concluir.')
    return redirect('calendar_app:detail',pk=event.pk)


@login_required
@require_POST
def awareness(request,pk):
    from django.db import transaction
    from apps.accounts.models import User
    from apps.assistant.models import LearningDemand
    from apps.study_plans.demand_forms import AwarenessForm
    with transaction.atomic():
        User.objects.select_for_update().get(pk=request.user.pk)
        event=get_object_or_404(Event,user=request.user,pk=pk)
        demand=get_object_or_404(LearningDemand.objects.select_for_update(),user=request.user,source_event=event)
        form=AwarenessForm(request.POST,demand=demand)
        if form.is_valid():
            demand.known_on=form.cleaned_data['known_on'];demand.save(update_fields=['known_on','updated_at'])
            messages.success(request,'Data de conhecimento atualizada. Ela permanece separada da data de cadastro.')
        else:messages.error(request,' '.join(error for errors in form.errors.values() for error in errors))
    return redirect('calendar_app:detail',pk=event.pk)
