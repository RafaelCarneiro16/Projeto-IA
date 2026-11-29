import json
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction,IntegrityError
from django.http import JsonResponse, Http404
from django.shortcuts import get_object_or_404,redirect,render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods,require_POST
from apps.accounts.models import User
from .models import Event,ActivityChecklist,ExecutionRecord,ReplanningRequest
from .activity_forms import ActivityForm,ExecutionForm
from .execution import set_status,move_event,checklist_status,version_check,snapshot

@never_cache
@login_required
@require_http_methods(['GET','POST'])
def edit(request,pk=None):
    obj=get_object_or_404(Event,user=request.user,pk=pk) if pk else Event(user=request.user)
    initial={}
    if not pk:
        source=None
        if request.GET.get('copy'):
            if not request.GET['copy'].isdecimal():raise Http404
            source=get_object_or_404(Event,user=request.user,pk=request.GET['copy'])
        try:
            start=parse_datetime(request.GET.get('start','')) or timezone.now().replace(second=0,microsecond=0)
            if timezone.is_naive(start):start=timezone.make_aware(start)
            initial={'start':start,'end':start+timedelta(hours=1),'category':request.GET.get('category','personal'),'study_task':request.GET.get('task')}
        except ValueError:pass
        if source:
            initial={name:getattr(source,name) for name in ('title','category','start','end','all_day','subject','priority','executable','flexible','description')}
            initial['description']=source.display_description
    form=ActivityForm(request.POST if request.method=='POST' else None,instance=obj,user=request.user,initial=initial)
    if request.method=='POST' and form.is_valid():
        try:
            with transaction.atomic():
                User.objects.select_for_update().get(pk=request.user.pk)
                moved=False;before={}
                if not pk and form.cleaned_data.get('request_key'):
                    previous=Event.objects.filter(user=request.user,request_key=form.cleaned_data['request_key']).first()
                    if previous:return redirect('calendar_app:detail',pk=previous.pk)
                if pk:
                    current=Event.objects.select_for_update().get(pk=pk,user=request.user);version_check(current,form.cleaned_data.get('expected_version'))
                    before=snapshot(current)
                    moved=current.start!=form.cleaned_data['start'] or current.end!=form.cleaned_data['end']
                    if current.source=='planner' and (form.cleaned_data['start']!=current.start or form.cleaned_data['end']!=current.end):raise ValidationError('Solicite replanejamento para mudar esta sessão.')
                saved=form.save(commit=False)
                if not pk:saved.request_key=form.cleaned_data.get('request_key')
                if not pk and saved.study_task_id:saved.status=saved.study_task.execution_state
                if moved and saved.can_execute and saved.status!='done':saved.status='deferred'
                if Event.objects.filter(user=request.user,start__lt=saved.end,end__gt=saved.start).exclude(pk=saved.pk).exists() and not form.cleaned_data['confirm_overlap']:
                    raise ValidationError('Há um conflito de horários. Ajuste o período ou confirme explicitamente a sobreposição.')
                if saved.routine_series_id:saved.routine_override=True
                saved.save()
                existing=list(saved.checklist.all());by_title={i.title:i for i in existing}
                kept=[]
                for position,title in enumerate(form.checklist_lines):
                    item=by_title.get(title) or ActivityChecklist(user=request.user,event=saved,title=title)
                    item.position=position;item.save();kept.append(item.pk)
                saved.checklist.exclude(pk__in=kept).delete()
                ExecutionRecord.objects.create(user=request.user,event=saved,task=saved.study_task,action='reschedule' if moved else 'edit' if pk else 'create',before=before,after=snapshot(saved),provenance='user_action')
        except (ValidationError,IntegrityError) as e:
            form.add_error(None,'; '.join(e.messages) if isinstance(e,ValidationError) else 'Esta atividade mudou ou já foi agendada. Recarregue a página.')
        else:
            messages.success(request,'Atividade salva.');return redirect('calendar_app:detail',pk=saved.pk)
    return render(request,'calendar/activity_form.html',{'form':form,'event':obj,'editing':bool(pk),'agenda_view':'day','has_conflict':any('conflito' in str(e).lower() for e in form.non_field_errors())})

@never_cache
@login_required
@require_http_methods(['GET','POST'])
def detail(request,pk):
    event=get_object_or_404(Event.objects.select_related('subject','study_task__plan','routine_series').prefetch_related('checklist'),pk=pk,user=request.user)
    form=ExecutionForm(request.POST if request.method=='POST' else None,initial={'status':event.status,'actual_minutes':event.actual_minutes,'difficulty':event.difficulty_note,'perception':event.learning_perception,'version':event.updated_at.isoformat()})
    if request.method=='POST' and form.is_valid():
        try:set_status(request.user,event.pk,form.cleaned_data['status'],form.cleaned_data['actual_minutes'],form.cleaned_data['difficulty'],form.cleaned_data['perception'],form.cleaned_data['version'])
        except ValidationError as e:form.add_error(None,'; '.join(e.messages))
        else:return redirect('calendar_app:detail',pk=pk)
    from .learning_forms import ReflectionForm
    from .models import ClassReflection,ReviewRecommendation
    reflection=ClassReflection.objects.filter(user=request.user,event=event).first() if event.category=='class' else None
    from apps.assistant.models import LearningDemand
    from apps.study_plans.demand_forms import AwarenessForm
    demand=LearningDemand.objects.filter(user=request.user,source_event=event).first()
    return render(request,'calendar/detail.html',{'event':event,'form':form,'agenda_view':'day',
        'reflection_form':ReflectionForm(instance=reflection) if event.category=='class' else None,
        'can_reflect':event.end<=timezone.now(),'reflection':reflection,
        'learning_review':ReviewRecommendation.objects.filter(user=request.user,event=event).first(),
        'demand':demand, 'awareness_form':AwarenessForm(demand=demand,initial={'known_on':demand.known_on}) if demand else None})

@never_cache
@login_required
@require_POST
def status(request,pk):
    event=get_object_or_404(Event,user=request.user,pk=pk)
    try:set_status(request.user,event.pk,request.POST.get('status'),version=request.POST.get('version'))
    except ValidationError as e:messages.error(request,'; '.join(e.messages))
    return redirect(reverse('calendar_app:index')+'?date='+timezone.localdate(event.start).isoformat())

@never_cache
@login_required
@require_POST
def checklist(request,pk):
    item=get_object_or_404(ActivityChecklist,user=request.user,event__user=request.user,pk=pk)
    checklist_status(request.user,item.pk,request.POST.get('completed')=='yes')
    return redirect('calendar_app:detail',pk=item.event_id)

@never_cache
@login_required
@require_POST
def move(request,pk):
    get_object_or_404(Event,user=request.user,pk=pk)
    try:
        if len(request.body)>2048:raise ValueError()
        data=json.loads(request.body);start=parse_datetime(data.get('start',''));end=parse_datetime(data.get('end',''))
        if not start or not end or timezone.is_naive(start) or timezone.is_naive(end) or data.get('confirmed') is not True or not data.get('version'):raise ValueError()
        event=move_event(request.user,pk,start,end,data['version'])
    except (ValueError,TypeError,AttributeError,ValidationError) as e:return JsonResponse({'detail':'; '.join(e.messages) if isinstance(e,ValidationError) else 'Confirme uma alteração válida.'},status=409)
    return JsonResponse({'saved':True,'version':event.updated_at.isoformat()})

@never_cache
@login_required
@require_http_methods(['GET','POST'])
def replan(request,pk):
    event=get_object_or_404(Event,user=request.user,pk=pk)
    from django import forms
    class ReplanForm(forms.Form):reason=forms.CharField(label='O que precisa mudar?',max_length=1000,widget=forms.Textarea(attrs={'rows':4}))
    form=ReplanForm(request.POST if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        plan=event.study_task.plan if event.study_task_id else None
        with transaction.atomic():
            User.objects.select_for_update().get(pk=request.user.pk)
            ReplanningRequest.objects.get_or_create(user=request.user,event=event,status='pending',reason=form.cleaned_data['reason'],defaults={'plan':plan})
        messages.success(request,'Pedido registrado. Os horários permanecem como estão até você revisar e confirmar um novo planejamento.')
        return redirect('calendar_app:detail',pk=pk)
    return render(request,'calendar/replan.html',{'form':form,'event':event,'agenda_view':'day'})


@never_cache
@login_required
@require_POST
def resolve_replan(request,pk):
    with transaction.atomic():
        User.objects.select_for_update().get(pk=request.user.pk)
        item=get_object_or_404(ReplanningRequest.objects.select_for_update(),pk=pk,user=request.user)
        if item.status!='resolved':
            item.status='resolved';item.save(update_fields=['status','updated_at'])
            ExecutionRecord.objects.create(user=request.user,event=item.event,action='replan_reviewed',before={'status':'pending'},after={'request_id':item.pk,'status':'resolved'},provenance='user_action')
    if item.event_id:return redirect('calendar_app:detail',pk=item.event_id)
    return redirect('calendar_app:index')
