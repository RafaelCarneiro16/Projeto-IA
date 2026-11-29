"""Learning observations create proposals; only explicit confirmation creates events."""
import json
from pathlib import Path
from datetime import datetime,timedelta
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.accounts.models import User,StudentProfile
from .models import Event,ClassReflection,ReviewRecommendation,ReviewAttempt,ExecutionRecord
from .execution import available_intervals,set_status,UNSET

POLICY=json.loads(Path(__file__).with_name('review_policy.json').read_text(encoding='utf-8'))


def rationale(interval,reason):
    return {'version':POLICY['version'],'interval_days':interval,'reason':reason,
        'evidence_id':POLICY['evidence_id'],'limitation':POLICY['limitation']}


@transaction.atomic
def save_reflection(user,event_id,data):
    User.objects.select_for_update().get(pk=user.pk)
    event=Event.objects.select_for_update().get(pk=event_id,user=user,category='class')
    if event.end>timezone.now(): raise ValidationError('Registre o acompanhamento após o término da aula.')
    reflection,_=ClassReflection.objects.get_or_create(user=user,event=event)
    for key in ('attendance','concentration','comprehension','importance','content','difficulty','notes','wants_review'):
        if key in data:setattr(reflection,key,data[key])
    reflection.save()
    root=reflection.reviews.filter(previous__isnull=True).first()
    if not reflection.wants_review and root and root.status=='pending':
        root.status='dismissed';root.save(update_fields=['status','updated_at'])
    if reflection.wants_review:
        existing=root
        if (existing is None or existing.status in ('pending','dismissed')) and ReviewRecommendation.objects.filter(user=user,status='pending').count()<POLICY['max_pending']:
            interval=POLICY['initial_days']
            reason='Acompanhamento inicial para tentar recuperar e aplicar o conteúdo.'
            if reflection.comprehension is not None and reflection.comprehension<=2:
                interval=POLICY['low_comprehension_days'];reason='Você relatou dúvidas; proponho uma tentativa inicial mais próxima.'
            elif event.subject_id and event.subject.difficulty>=4:
                interval=POLICY['high_subject_difficulty_days'];reason='Você cadastrou esta disciplina como difícil; proponho uma tentativa inicial mais próxima. Essa percepção não mede complexidade objetiva.'
            elif reflection.importance is not None and reflection.importance>=4:
                interval=POLICY['high_importance_days'];reason='Você destacou a importância deste conteúdo.'
            values={'topic':(reflection.content or event.title)[:180],'suggested_date':timezone.localdate()+timedelta(days=interval),
                'interval_days':interval,'duration_minutes':POLICY['duration_minutes'],'rationale':rationale(interval,reason),'status':'pending'}
            if existing:
                if any(getattr(existing,k)!=v for k,v in values.items()):
                    for key,value in values.items():setattr(existing,key,value)
                    existing.save()
            else:ReviewRecommendation.objects.create(user=user,reflection=reflection,**values)
    return reflection


def review_candidate(review):
    if review.event_id:return review.event.start,review.event.end
    first=max(review.suggested_date,timezone.localdate())
    deadline=None
    if review.reflection_id and review.reflection.event.subject_id:
        assessment=Event.objects.filter(user=review.user,subject_id=review.reflection.event.subject_id,
            category__in=['exam','assignment'],start__gt=timezone.now()).order_by('start').first()
        deadline=assessment.start if assessment else None
    profile=StudentProfile.objects.filter(user=review.user).first()
    daily_limit=profile.max_daily_study_minutes if profile else 180
    for offset in range(POLICY['search_horizon_days']):
        day=first+timedelta(days=offset)
        if deadline and day>timezone.localdate(deadline):break
        used=sum(e.planned_minutes for e in Event.objects.filter(user=review.user,category='study',start__date=day))
        if used+review.duration_minutes>daily_limit:continue
        for left,right in available_intervals(review.user,day):
            left=max(left,timezone.now()).replace(second=0,microsecond=0)
            if left<timezone.now():left+=timedelta(minutes=1)
            end=left+timedelta(minutes=review.duration_minutes)
            if end<=right and (deadline is None or end<=deadline):return left,end
    return None


@transaction.atomic
def confirm_review(user,review_id,version,expected_start):
    User.objects.select_for_update().get(pk=user.pk)
    review=ReviewRecommendation.objects.select_for_update().get(pk=review_id,user=user)
    if review.event_id:return review.event
    if review.status!='pending':raise ValidationError('Esta proposta já foi encerrada.')
    if version!=review.updated_at.isoformat():raise ValidationError('A proposta mudou. Confira os dados atuais antes de confirmar.')
    candidate=review_candidate(review)
    if candidate is None:raise ValidationError('Ainda não há disponibilidade confirmada para essa revisão. Ajuste seus horários na agenda.')
    start,end=candidate
    if expected_start!=start.isoformat():raise ValidationError('A agenda mudou. Confira o novo horário antes de confirmar.')
    event=Event.objects.create(user=user,title=('Revisão: '+review.topic)[:180],category='study',source='planner',
        start=start,end=end,description='Revisão confirmada por você. Tente recuperar, explicar ou aplicar o conteúdo antes de consultar o material. '+POLICY['limitation'])
    review.event=event;review.status='confirmed';review.save(update_fields=['event','status','updated_at'])
    ExecutionRecord.objects.create(user=user,event=event,action='review_confirm',before={},after={'recommendation':review.pk},provenance='user_action')
    return event


@transaction.atomic
def complete_review(user,review_id,data,actual_minutes=None,propose_next=True):
    User.objects.select_for_update().get(pk=user.pk)
    review=ReviewRecommendation.objects.select_for_update().get(pk=review_id,user=user)
    if review.status=='completed':return review
    if review.status!='confirmed' or not review.event_id:raise ValidationError('Adicione a revisão à agenda antes de registrar o resultado.')
    attempt=ReviewAttempt.objects.create(user=user,recommendation=review,**data)
    set_status(user,review.event_id,'done',actual_minutes=actual_minutes if actual_minutes is not None else UNSET)
    review.status='completed';review.save(update_fields=['status','updated_at'])
    if propose_next and ReviewRecommendation.objects.filter(user=user,status='pending').count()<POLICY['max_pending']:
        results=[getattr(attempt,k) for k in ('retrieval','explanation','application') if getattr(attempt,k)]
        enough_exercises=attempt.attempted is not None and attempt.attempted>=POLICY['minimum_exercise_observations']
        success=(enough_exercises and attempt.correct/attempt.attempted>=POLICY['exercise_success_threshold']) or (attempt.attempted is None and bool(results) and all(v=='independent' for v in results))
        failed_exercises=enough_exercises and attempt.correct/attempt.attempted<POLICY['exercise_failure_threshold']
        interval=review.interval_days
        reason='Manter uma nova tentativa, conforme o resultado que você informou.'
        if 'not_yet' in results or failed_exercises:
            interval=max(1,interval//2);reason='Você relatou dificuldade para recuperar ou aplicar; proponho uma tentativa mais próxima.'
        elif success:
            interval=min(POLICY['max_interval_days'],interval*2);reason='Você relatou recuperação ou aplicação bem-sucedida; proponho ampliar o intervalo.'
        ReviewRecommendation.objects.get_or_create(user=user,previous=review,defaults={'reflection':review.reflection,'topic':review.topic,
            'suggested_date':timezone.localdate()+timedelta(days=interval),'interval_days':interval,'duration_minutes':review.duration_minutes,'rationale':rationale(interval,reason)})
    return review


@transaction.atomic
def start_activity(user,event_id):
    User.objects.select_for_update().get(pk=user.pk)
    event=Event.objects.select_for_update().get(pk=event_id,user=user)
    if not event.can_execute or event.status=='done':raise ValidationError('Escolha uma atividade pendente para registrar o início.')
    if event.actual_started_at is None:
        event.actual_started_at=timezone.now();event.save(update_fields=['actual_started_at','updated_at'])
        after={'started_at':event.actual_started_at.isoformat()}
        if event.study_task_id and event.study_task.plan.demand_id:
            after['demand_deadline']=event.study_task.plan.demand.deadline.isoformat()
            after['demand_id']=str(event.study_task.plan.demand_id)
        ExecutionRecord.objects.create(user=user,event=event,task=event.study_task,action='start',before={},after=after,provenance='user_action')
    return event


@transaction.atomic
def dismiss_review(user,review_id):
    User.objects.select_for_update().get(pk=user.pk)
    review=ReviewRecommendation.objects.select_for_update().get(pk=review_id,user=user)
    if review.status=='dismissed':return review
    if review.status!='pending':raise ValidationError('Esta revisão já foi agendada ou concluída. Gerencie a atividade na agenda.')
    review.status='dismissed';review.save(update_fields=['status','updated_at'])
    return review
