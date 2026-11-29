"""Weekly maintenance proposals reuse the tested deterministic session scheduler."""
from datetime import date,timedelta
from django.core.exceptions import ValidationError
from django.utils import timezone


def build_semester(facts,busy,**options):
    from .planning import build_schedule
    start=max(date.fromisoformat(facts.get('start_date',timezone.localdate(options['now']).isoformat())),timezone.localdate(options['now']))
    end=date.fromisoformat(facts['deadline'])
    if not 0 <= (end-start).days <= 180: raise ValidationError('Planeje um semestre de até 180 dias por proposta.')
    periods=[]; cursor=start
    while cursor<=end:
        stop=min(end,cursor+timedelta(days=6-cursor.weekday()))
        periods.append((cursor,stop)); cursor=stop+timedelta(days=1)
    parts=[]; progress=options.pop('progress',None) or {}
    units=(facts.get('effort_minutes',0)+4)//5
    allocations=[units//len(periods)+(i<units%len(periods)) for i in range(len(periods))] if units else None
    for index,(first,last) in enumerate(periods):
        week_facts={**facts,'planning_mode':'ongoing','start_date':first.isoformat(),'deadline':last.isoformat()}
        if allocations is not None:
            if allocations[index]==0: continue
            week_facts['effort_minutes']=allocations[index]*5
        week_progress=progress.get('weekly',{}).get(first.isoformat(),{})
        part=build_schedule(week_facts,busy,progress=week_progress,**options)
        for session in part['sessions']: session['week_start']=first.isoformat()
        parts.append(part)
    if not parts: raise ValidationError('Não há carga a distribuir nesse período.')
    result={**parts[0], 'facts':facts,'start_date':start.isoformat(),'progress':progress,
        'sessions':[s for p in parts for s in p['sessions']],
        'weeks':[{'start':a.isoformat(),'end':b.isoformat()} for a,b in periods],
        'algorithm':'eleva-semester-v1',
        'weekly_basis':'Acompanhamento inicial semanal com estimativas heurísticas; não representa o esforço para dominar um currículo inteiro.'}
    for key in ('estimated_minutes','scheduled_minutes','available_minutes','unscheduled_minutes'):
        result[key]=sum(p[key] for p in parts)
    result['warnings']=list(dict.fromkeys(w for p in parts for w in p['warnings']))+[result['weekly_basis']]
    if len(result['sessions'])>500:
        omitted=result['sessions'][500:]; result['sessions']=result['sessions'][:500]
        removed=sum(s['minutes'] for s in omitted if s['kind'] in ('study','review'))
        result['scheduled_minutes']-=removed; result['unscheduled_minutes']+=removed
        result['warnings'].append('A proposta atingiu 500 sessões. Divida o semestre em períodos menores para incluir o restante.')
    return result
