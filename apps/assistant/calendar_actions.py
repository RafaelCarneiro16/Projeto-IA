"""Versioned proposals using the existing calendar and routine domain services."""
from datetime import date, datetime, time, timedelta
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.calendar_app.models import Event, RoutineCommitment, RoutineException, ExecutionRecord
from apps.calendar_app.routine_services import save_series, remove_series, occurrences
from .models import CalendarProposal, Conversation, AgentAudit

ACTIONS = {'create', 'update', 'delete', 'move_study', 'create_series', 'update_series', 'delete_series', 'except','create_task','create_goal','update_task','delete_task','set_task_status'}
FIELDS = {'title', 'start', 'end', 'kind', 'weekdays', 'start_date', 'end_date', 'start_time', 'end_time', 'requested_time','due_date','objective','status','plan_related'}


def pending_card(conversation):
    proposal = conversation.calendar_proposals.filter(status='pending').order_by('-version').first()
    if proposal:
        return card(proposal)
    plan = conversation.proposals.filter(status='pending').order_by('-created_at').first()
    return {'id': str(plan.pk), 'version': 1, 'type': 'plan', 'objective': plan.objective} if plan else None


def pending_reference(conversation):
    calendar=conversation.calendar_proposals.filter(status='pending').order_by('-version').values_list('pk','version').first()
    if calendar:return {'id':str(calendar[0]),'version':calendar[1],'type':'calendar'}
    plan=conversation.proposals.filter(status='pending').order_by('-created_at').values_list('pk',flat=True).first()
    return {'id':str(plan),'version':1,'type':'plan'} if plan else None


def card(proposal):
    operations = []
    for op in proposal.operations:
        kind = 'series' if op['action'] in ('update_series','delete_series','except') else 'task' if op['action'] in ('update_task','delete_task','set_task_status') else 'event'
        previous = proposal.targets.get(kind+':'+str(op.get('target_id')), {})
        operations.append({**op, 'previous': previous if isinstance(previous, dict) else {}})
    return {'id': str(proposal.pk), 'version': proposal.version, 'type': 'calendar',
        'status': proposal.status, 'operations': operations}


def parse_datetime(value):
    try:
        parsed = datetime.fromisoformat(value)
        return parsed if timezone.is_aware(parsed) else timezone.make_aware(parsed)
    except (TypeError, ValueError):
        raise ValidationError('Informe a data e os horários completos do compromisso.') from None


def normalize_operations(operations):
    if not isinstance(operations, list) or not 1 <= len(operations) <= 40:
        raise ValidationError('Informe de uma a quarenta alterações.')
    result = []
    seen_targets = set()
    for operation in operations:
        if not isinstance(operation, dict) or set(operation) - FIELDS - {'action', 'target_id'} or operation.get('action') not in ACTIONS:
            raise ValidationError('Alteração de agenda não reconhecida.')
        op = {k: v for k, v in operation.items() if v is not None}
        action = op['action']
        if action not in ('create', 'create_series','create_task','create_goal') and type(op.get('target_id')) is not int:
            raise ValidationError('Selecione o compromisso que deseja alterar.')
        if action in ('create', 'create_series','create_task','create_goal') and 'target_id' in op:
            raise ValidationError('Uma nova atividade não pode alterar um compromisso existente.')
        if 'target_id' in op:
            key = ('series' if action in ('update_series', 'delete_series', 'except') else 'task' if action in ('update_task','delete_task','set_task_status') else 'event', op['target_id'])
            if key in seen_targets:
                raise ValidationError('Agrupe as alterações de cada compromisso em uma única operação.')
            seen_targets.add(key)
        for key in ('start', 'end'):
            if key in op: op[key] = parse_datetime(op[key]).isoformat()
        for key in ('start_date', 'end_date', 'start_time', 'end_time', 'requested_time','due_date'):
            if key in op:
                try:
                    parsed = (date if key.endswith('date') else time).fromisoformat(op[key])
                    if isinstance(parsed,time) and (parsed.tzinfo is not None or parsed.second or parsed.microsecond): raise ValueError()
                    op[key] = parsed.isoformat()
                except (TypeError, ValueError):
                    raise ValidationError('Informe dias e horários válidos para a rotina.') from None
        if 'title' in op and (not isinstance(op['title'], str) or not op['title'].strip() or len(op['title']) > 180):
            raise ValidationError('Informe um título de até 180 caracteres.')
        if 'weekdays' in op and (not isinstance(op['weekdays'], list) or not op['weekdays'] or any(type(d) is not int or not 0 <= d <= 6 for d in op['weekdays'])):
            raise ValidationError('Informe os dias da semana da rotina.')
        if 'plan_related' in op and type(op['plan_related']) is not bool:raise ValidationError('Vínculo de tarefa inválido.')
        allowed = {'action', 'target_id'} | ({'title', 'start', 'end', 'kind'} if action in ('create', 'update') else
            {'start_date', 'start', 'end', 'requested_time'} if action == 'move_study' else
            {'title', 'kind', 'weekdays', 'start_date', 'end_date', 'start_time', 'end_time'} if action in ('create_series', 'update_series') else
            {'start_date', 'end_date'} if action == 'except' else {'title','due_date','objective','plan_related'} if action in ('create_task','create_goal') else {'title','due_date'} if action=='update_task' else {'status'} if action=='set_task_status' else set())
        if set(op) - allowed: raise ValidationError('Campos incompatíveis com a alteração solicitada.')
        result.append(op)
    return result


def target(user, operation):
    from apps.study_plans.models import StudyTask
    model = RoutineCommitment if operation['action'] in ('update_series', 'delete_series', 'except') else Event
    if operation['action'] in ('update_task','delete_task','set_task_status'):model=StudyTask
    try:
        item = model.objects.get(pk=operation['target_id'], user=user)
    except model.DoesNotExist:
        raise ValidationError('O compromisso não está disponível nesta conta. Consulte a agenda novamente.') from None
    if isinstance(item, Event) and (item.source == 'planner' or item.study_task_id) and operation['action'] not in ('move_study','delete'):
        raise ValidationError('Este item pertence a um plano. Solicite o replanejamento para preservar suas atividades.')
    if isinstance(item, Event) and item.status == 'done':
        raise ValidationError('Este compromisso já foi concluído. Revise sua situação na agenda antes de alterá-lo.')
    if isinstance(item, RoutineCommitment) and not item.active:
        raise ValidationError('Esta série já foi removida. Consulte a rotina atual.')
    if isinstance(item,StudyTask) and operation['action']!='set_task_status' and (item.completed or Event.objects.filter(user=user,study_task=item).exists()):
        raise ValidationError('Esta tarefa foi concluída ou possui sessão vinculada. Solicite replanejamento para preservar os registros.')
    return item


def place_study(user, event, operation, conversation, *, reserved=()):
    """Choose a point-move locally. Preserve all other sessions and the plan deadline."""
    from apps.planner.availability import Slot, merge_slots
    from .planning import profile_facts
    if (event.source != 'planner' and not event.study_task_id) or event.category != 'study' or event.status == Event.Status.DONE:
        raise ValidationError('Esta alteração é própria de uma sessão de estudo planejada.')
    if not operation.get('start_date'):
        raise ValidationError('Em qual data você deseja estudar?')
    day = date.fromisoformat(operation['start_date'])
    if not timezone.localdate() <= day <= timezone.localdate()+timedelta(days=180):
        raise ValidationError('Escolha uma data futura dentro dos próximos seis meses.')
    facts, profile = profile_facts(user, conversation)
    daily = Event.objects.filter(user=user,category='study',start__date=day).exclude(pk=event.pk)
    used_minutes = sum(int((e.end-e.start).total_seconds()/60) for e in daily)
    used_minutes += sum(int((end-start).total_seconds()/60) for start, end in reserved if timezone.localdate(start) == day)
    if used_minutes+int((event.end-event.start).total_seconds()/60) > (profile.max_daily_study_minutes if profile else 180):
        raise ValidationError('A troca ultrapassaria o limite diário do planejamento. Escolha outro dia ou solicite replanejamento.')
    windows = merge_slots([Slot(w['weekday'], time.fromisoformat(w['start']), time.fromisoformat(w['end'])) for w in facts.get('availability',[])])
    intervals = []
    for window in windows:
        if window.weekday != day.weekday(): continue
        left = timezone.make_aware(datetime.combine(day,window.start)); right = timezone.make_aware(datetime.combine(day,window.end))
        pieces = [(max(left,timezone.now()),right)]
        busy_times = list(Event.objects.filter(user=user,start__lt=right,end__gt=left)
                          .exclude(pk=event.pk).values_list('start', 'end'))
        for busy_start, busy_end in [*busy_times, *reserved]:
            pieces = [(a,b) for l,r in pieces for a,b in ((l,min(r,busy_start)),(max(l,busy_end),r)) if a < b]
        intervals.extend(pieces)
    duration = event.end-event.start
    original = timezone.localtime(event.start)
    preferred = timezone.make_aware(datetime.combine(day,original.time().replace(tzinfo=None)))
    if operation.get('requested_time'):
        start = timezone.make_aware(datetime.combine(day,time.fromisoformat(operation['requested_time'])))
        end = start+duration
    elif operation.get('start') or operation.get('end'):
        if not operation.get('start') or not operation.get('end'):
            raise ValidationError('Informe início e término da alteração, ou somente a data.')
        start,end = parse_datetime(operation['start']),parse_datetime(operation['end'])
        if timezone.localdate(start) != day or end-start != duration:
            raise ValidationError('A troca pontual preserva a duração da sessão. Para mudar a carga, solicite replanejamento.')
    else:
        options = [preferred]+[a for a,b in intervals if b-a >= duration]
        start = next((candidate for candidate in options if any(a<=candidate and candidate+duration<=b for a,b in intervals)), None)
        if start is None: raise ValidationError('Não há disponibilidade confirmada suficiente nessa data. Informe outro horário ou ajuste sua disponibilidade.')
        end = start+duration
    if not any(a<=start and end<=b for a,b in intervals):
        raise ValidationError('O novo horário está fora da disponibilidade confirmada ou tem conflito.')
    if event.study_task_id:
        plan = event.study_task.plan
        if timezone.localdate(start) < plan.start_date or timezone.localdate(end-timedelta(microseconds=1)) > plan.deadline:
            raise ValidationError('O novo horário precisa estar dentro do período do plano.')
    validate_study_order(event,start,end)
    return start,end


def validate_study_order(event,start,end):
    from .models import PlanProposal
    for proposal in PlanProposal.objects.filter(events=event):
        sessions = proposal.data.get('sessions',[])
        selected = next((s for s in sessions if s.get('event_id') == event.pk or
            (parse_datetime(s['start']) == event.start and parse_datetime(s['end']) == event.end)), None)
        if not selected: raise ValidationError('Não foi possível vincular a sessão ao plano. Solicite replanejamento.')
        facts = proposal.data.get('facts',{})
        if facts.get('deadline_at') and end > parse_datetime(facts['deadline_at']):
            raise ValidationError('A sessão ficaria depois da avaliação. Escolha um horário anterior.')
        topics = {t['name']:t for t in facts.get('topics',[])}
        live = {e.pk:e for e in proposal.events.all()}
        def interval(session):
            related = live.get(session.get('event_id'))
            return (related.start,related.end) if related else (parse_datetime(session['start']),parse_datetime(session['end']))
        prerequisites = set(topics.get(selected['topic'],{}).get('prerequisites',[]))
        if selected['kind'] == 'review': prerequisites.add(selected['topic'])
        for session in sessions:
            if session is selected or session['kind'] != 'study': continue
            left,right = interval(session)
            if session['topic'] in prerequisites and right > start:
                raise ValidationError('A troca colocaria a sessão antes de um pré-requisito. Solicite replanejamento ou escolha outro horário.')
            if selected['kind'] == 'study' and selected['topic'] in topics.get(session['topic'],{}).get('prerequisites',[]) and end > left:
                raise ValidationError('A troca ultrapassaria uma sessão que depende deste conteúdo. Solicite replanejamento.')


def apply(user, operations, expected=None, conversation=None):
    """Used both for atomic execution and a rolled-back validation preview."""
    versions = {}
    plans={}
    for op in operations:
        action = op['action']
        if action in ('create_task','create_goal'):
            from apps.study_plans.models import StudyPlan,StudyTask,DailyGoal
            if not all(op.get(key) for key in ('title','due_date','objective')):raise ValidationError('Informe tarefa, objetivo e prazo.')
            day=date.fromisoformat(op['due_date'])
            if not timezone.localdate()<=day<=timezone.localdate()+timedelta(days=366):raise ValidationError('Use um prazo futuro de até um ano.')
            objective=op['objective']
            if not isinstance(objective,str) or len(objective)>500:raise ValidationError('Objetivo inválido.')
            if objective not in plans:
                deadlines=[date.fromisoformat(p['due_date']) for p in operations if p['action'] in ('create_task','create_goal') and p.get('objective')==objective and p.get('due_date')]
                plans[objective]=StudyPlan.objects.create(user=user,name=objective[:160],objective=objective,deadline=max(deadlines))
            task=StudyTask.objects.create(user=user,plan=plans[objective],title=op['title'],due_date=day)
            if action=='create_goal':DailyGoal.objects.create(user=user,task=task,date=day)
            continue
        item = target(user, op) if action not in ('create', 'create_series') else None
        if item:
            key = ('series' if isinstance(item, RoutineCommitment) else 'task' if action in ('update_task','delete_task','set_task_status') else 'event') + ':' + str(item.pk)
            value = item.updated_at.isoformat()
            versions[key] = {'updated_at': value, 'title': item.title}
            if isinstance(item, Event): versions[key].update(start=item.start.isoformat(), end=item.end.isoformat())
            elif isinstance(item,RoutineCommitment): versions[key].update(weekdays=item.weekdays, start_time=item.start_time.isoformat(), end_time=item.end_time.isoformat(),
                start_date=item.start_date.isoformat(),end_date=item.end_date.isoformat(),occurrences=item.occurrences.filter(routine_override=False).count())
            expected_version = expected.get(key) if expected is not None else None
            if isinstance(expected_version, dict): expected_version = expected_version.get('updated_at')
            if expected is not None and expected_version != value:
                raise ValidationError('O compromisso mudou depois desta proposta. Peça uma nova prévia.')
        if action=='set_task_status':
            from apps.calendar_app.execution import task_status
            if op.get('status') not in ('planned','done','partial','deferred','missed'):raise ValidationError('Situação de tarefa inválida.')
            task_status(user,item,op['status'])
        elif action=='update_task':
            from apps.study_plans.models import DailyGoal
            if 'title' in op:item.title=op['title']
            if 'due_date' in op:
                day=date.fromisoformat(op['due_date'])
                if day<timezone.localdate():raise ValidationError('Escolha um prazo futuro.')
                item.due_date=day
            item.save()
            if item.due_date:DailyGoal.objects.filter(task=item,user=user).update(date=item.due_date)
        elif action=='delete_task':item.delete()
        elif action == 'move_study':
            start,end = place_study(user,item,op,conversation)
            op['start'], op['end'] = start.isoformat(), end.isoformat()
            before = {'start':item.start.isoformat(),'end':item.end.isoformat(), 'status':item.status}
            if item.study_task_id:
                task = item.study_task
                if timezone.localdate(end-timedelta(microseconds=1)) > task.plan.deadline:
                    raise ValidationError('O novo horário ultrapassa o prazo do plano.')
                if task.due_date and timezone.localdate(end-timedelta(microseconds=1)) > task.due_date:
                    task.due_date = timezone.localdate(end-timedelta(microseconds=1)); task.save()
            # Anchor legacy sessions before moving. The original proposal remains
            # a snapshot; observed progress is resolved through the event identity.
            from .models import PlanProposal
            for plan in PlanProposal.objects.filter(events=item):
                for session in plan.data.get('sessions',[]):
                    if session['start'] == before['start'] and session['end'] == before['end']:
                        session['event_id'] = item.pk
                plan.save(update_fields=['data'])
            item.start, item.end = start, end
            if item.status == Event.Status.MISSED:
                item.status = Event.Status.PLANNED
            item.save()
            ExecutionRecord.objects.create(user=user,event=item,task=item.study_task,action='reschedule',before=before,after={'start':start.isoformat(),'end':end.isoformat(), 'status':item.status})
        elif action in ('create_series', 'update_series'):
            item = item or RoutineCommitment(user=user, origin='assisted')
            for field in ('title', 'kind', 'weekdays', 'start_date', 'end_date', 'start_time', 'end_time'):
                if field in op:
                    value = op[field]
                    if field.endswith('date'): value = date.fromisoformat(value)
                    elif field.endswith('time'): value = time.fromisoformat(value)
                    setattr(item, field, value)
            required = ('title', 'weekdays', 'start_date', 'end_date', 'start_time', 'end_time')
            if any(not getattr(item, k, None) for k in required):
                raise ValidationError('Faltam dias, horários ou a vigência da rotina. Informe o período antes de confirmar.')
            save_series(item)
        elif action == 'delete_series':
            remove_series(item)
        elif action == 'except':
            if not op.get('start_date') or not op.get('end_date'):
                raise ValidationError('Informe início e fim das exceções.')
            first, last = date.fromisoformat(op['start_date']), date.fromisoformat(op['end_date'])
            if not 0 <= (last-first).days <= 366 or first < item.start_date or last > item.end_date:
                raise ValidationError('As exceções precisam estar dentro da vigência da série, em até um ano.')
            if item.occurrences.filter(routine_date__range=(first, last), routine_override=True).exists():
                raise ValidationError('Há ocorrências editadas individualmente nesse período. Revise-as na agenda.')
            for day, _, _ in occurrences(item):
                if first <= day <= last:
                    RoutineException.objects.get_or_create(series=item, date=day)
            item.occurrences.filter(routine_date__range=(first, last), routine_override=False).delete()
            item.save()  # advances version so older proposals are invalidated
        elif action == 'delete':
            if item.routine_series_id:
                RoutineException.objects.get_or_create(series=item.routine_series, date=item.routine_date)
            item.delete()
        elif action in ('create', 'update'):
            item = item or Event(user=user, category='personal')
            before = {'start': item.start.isoformat(), 'end': item.end.isoformat()} if item.pk else {}
            for field in ('title', 'start', 'end'):
                if field in op: setattr(item, field, parse_datetime(op[field]) if field != 'title' else op[field])
            if 'kind' in op:
                kind = op['kind']
                if kind in dict(RoutineCommitment.KINDS):
                    from apps.calendar_app.routine_services import category
                    kind = category(kind)
                if kind not in dict(Event.Category.choices): raise ValidationError('Categoria de compromisso inválida.')
                item.category = kind
            if not item.start or not item.end or not item.title:
                raise ValidationError('Informe nome, início e término do compromisso.')
            if item.start <= timezone.now(): raise ValidationError('Escolha um horário futuro para o compromisso.')
            if Event.objects.filter(user=user, start__lt=item.end, end__gt=item.start).exclude(pk=item.pk).exists():
                raise ValidationError('Há um conflito de horários. Ajuste a proposta antes de confirmar.')
            if item.routine_series_id: item.routine_override = True
            item.save()
            ExecutionRecord.objects.create(user=user, event=item, action='reschedule' if before else 'create',
                before=before, after={'start': item.start.isoformat(), 'end': item.end.isoformat()})
    return versions


@transaction.atomic
def propose(conversation, operations):
    get_user_model().objects.select_for_update().get(pk=conversation.user_id)
    conversation = Conversation.objects.select_for_update().get(pk=conversation.pk, deleted_at__isnull=True)
    operations = normalize_operations(operations)
    # Domain validation is shared with execution, including conflicts within a batch.
    # The savepoint is always rolled back: previews persist no calendar/profile data.
    with transaction.atomic():
        versions = apply(conversation.user, operations, conversation=conversation)
        transaction.set_rollback(True)
    conversation.calendar_proposals.filter(status='pending').update(status='replaced')
    conversation.proposals.filter(status='pending').update(status='replaced')
    last = conversation.calendar_proposals.order_by('-version').first()
    proposal = CalendarProposal.objects.create(conversation=conversation, operations=operations, targets=versions, version=last.version+1 if last else 1)
    return {'kind': 'calendar_proposal', 'text': 'Confira as alterações propostas. Só vou aplicá-las após sua confirmação.', 'calendar_proposal': card(proposal)}


def propose_missed_studies(conversation, study_date=None, request_text=''):
    from .intents import normalize
    from .planning import profile_facts

    user = conversation.user
    today = timezone.localdate()
    sessions = Event.objects.filter(
        user=user, category=Event.Category.STUDY, status=Event.Status.MISSED, end__lte=timezone.now(),
        study_task__plan__status='active', study_task__plan__user=user,
    ).select_related('study_task__plan').order_by('start', 'pk')
    if study_date:
        sessions = sessions.filter(start__date=study_date)
    sessions = list(sessions)
    if not sessions:
        return None
    plans = {event.study_task.plan_id: event.study_task.plan for event in sessions}
    if len(plans) > 1:
        named = [plan for plan in plans.values() if normalize(plan.name) in request_text]
        if len(named) != 1:
            return {'kind': 'questions', 'text': 'Há sessões não cumpridas em mais de um plano. Qual deles você quer ajustar? '
                    + ', '.join(plan.name for plan in plans.values()) + '.'}
        sessions = [event for event in sessions if event.study_task.plan_id == named[0].pk]
    plan = sessions[0].study_task.plan
    if plan.deadline < today:
        return {'kind': 'questions', 'text': f'O prazo de “{plan.name}” já passou. Informe um novo prazo para poder reagendar.'}
    facts, _ = profile_facts(user, conversation)
    weekdays = {window['weekday'] for window in facts.get('availability', [])}
    if not weekdays:
        return {'kind': 'questions', 'text': 'Informe os dias e horários em que você pode estudar para eu encaixar as sessões não cumpridas.'}

    operations, reserved, remaining = [], [], []
    for event in sessions:
        day = max(today, plan.start_date)
        while len(operations) < 40 and day <= min(plan.deadline, today + timedelta(days=180)):
            if day.weekday() in weekdays:
                operation = {'action': 'move_study', 'target_id': event.pk, 'start_date': day.isoformat()}
                try:
                    start, end = place_study(user, event, operation, conversation, reserved=reserved)
                except ValidationError:
                    pass
                else:
                    operations.append({**operation, 'start': start.isoformat(), 'end': end.isoformat()})
                    reserved.append((start, end))
                    break
            day += timedelta(days=1)
        else:
            remaining.append(event.title)
    if not operations:
        return {'kind': 'questions', 'text': f'Não encontrei um horário livre para as sessões não cumpridas de “{plan.name}” '
                f'até {plan.deadline:%d/%m}. Informe outros horários disponíveis para eu tentar novamente.'}
    response = propose(conversation, operations)
    response['text'] = 'Encontrei novos horários para as sessões não cumpridas. Confira e confirme para atualizar a agenda.'
    if remaining:
        response['clarifications'] = ['Continuam pendentes: ' + ', '.join(remaining) + '.']
    return response


@transaction.atomic
def resolve(user, proposal_id, version, action, conversation_id=None):
    get_user_model().objects.select_for_update().get(pk=user.pk)
    try:
        proposal = CalendarProposal.objects.select_for_update().select_related('conversation').get(
            pk=proposal_id, conversation__user=user, conversation__deleted_at__isnull=True)
    except (CalendarProposal.DoesNotExist, ValueError):
        raise ValidationError('Proposta indisponível nesta conta.') from None
    if conversation_id and str(proposal.conversation_id) != str(conversation_id):
        raise ValidationError('A proposta pertence a outra conversa.')
    if type(version) is not int or proposal.version != version:
        raise ValidationError('A proposta mudou. Confira a versão atual antes de confirmar.')
    if action not in ('confirm', 'cancel'): raise ValidationError('Ação desconhecida.')
    if proposal.status == 'confirmed' and action == 'confirm':
        return {'kind': 'message', 'text': 'Estas alterações já foram aplicadas à agenda.'}
    if proposal.status != 'pending': raise ValidationError('Esta proposta foi cancelada ou substituída. Confira a proposta atual.')
    if action == 'confirm': apply(user, proposal.operations, proposal.targets, conversation=proposal.conversation)
    proposal.status = 'confirmed' if action == 'confirm' else 'cancelled'
    proposal.finished_at = timezone.now()
    proposal.save(update_fields=['status', 'finished_at'])
    proposal.conversation.context['_flow']={**proposal.conversation.context.get('_flow',{}),'stage':'saved' if action=='confirm' else 'cancelled'}
    proposal.conversation.context['_flow']['proposal_ref']={'id':str(proposal.pk),'version':proposal.version,'type':'calendar'}
    proposal.conversation.context['_flow'].pop('card',None)
    proposal.conversation.save(update_fields=['context','updated_at'])
    AgentAudit.objects.create(actor=user, action='calendar.'+action, target=f'{proposal.pk}:v{proposal.version}')
    return {'kind': 'message', 'text': 'Alterações aplicadas à agenda.' if action == 'confirm' else 'Proposta cancelada. Sua agenda foi preservada.'}
