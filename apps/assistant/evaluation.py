"""Independent assessment against declared constraints, not model self-grading."""
from datetime import datetime, timedelta, time
import time as timer

from django.utils import timezone


def assess(sessions, scenario):
    expected = scenario['expected_minutes']
    availability = scenario['facts']['availability']
    busy = [(datetime.fromisoformat(a),datetime.fromisoformat(b)) for a,b in scenario.get('busy',[])]
    covered = {name:0 for name in expected}
    outside, conflicts, overlaps, invalid, late = 0,0,0,0,0
    allocated=0
    session_limit_violations = 0
    daily_minutes = {}
    parsed = []
    for session in sessions:
        try:
            left,right = datetime.fromisoformat(session['start']),datetime.fromisoformat(session['end'])
            if left.tzinfo is None or right.tzinfo is None or right<=left:
                raise ValueError()
            local_left,local_right=timezone.localtime(left),timezone.localtime(right)
            valid = any(w['weekday']==local_left.weekday() and local_left.date()==local_right.date() and time.fromisoformat(w['start'])<=local_left.time() and local_right.time()<=time.fromisoformat(w['end']) for w in availability)
            outside += not valid
            conflict=any(left<b and right>a for a,b in busy)
            overlap=any(left<b and right>a for a,b in parsed)
            deadline_ok=facts_deadline(scenario,local_right)
            conflicts += conflict
            overlaps += overlap
            late+=not deadline_ok
            parsed.append((left,right))
            duration=int((right-left).total_seconds()//60); allocated+=duration
            if scenario.get('max_session_minutes') and duration > scenario['max_session_minutes']:
                session_limit_violations += 1
            day = local_left.date().isoformat()
            daily_minutes[day] = daily_minutes.get(day, 0)+duration
            if valid and not conflict and not overlap and deadline_ok and session['topic'] in covered:
                covered[session['topic']]+=duration
        except (KeyError,ValueError,TypeError):
            invalid+=1
    clipped={name:min(covered[name],minutes) for name,minutes in expected.items()}
    weights=scenario.get('priority_weights',{name:1 for name in expected})
    weighted_total=sum(expected[name]*weights.get(name,1) for name in expected)
    return {'coverage':round(sum(clipped.values())/max(1,sum(expected.values())),4),
        'weighted_coverage':round(sum(clipped[n]*weights.get(n,1) for n in expected)/max(1,weighted_total),4),
        'outside_availability':outside,'calendar_conflicts':conflicts,'session_overlaps':overlaps,'invalid_sessions':invalid,
        'deadline_violations':late,'scheduled_minutes':allocated,'excess_minutes':sum(max(0,covered[n]-expected[n]) for n in expected),
        'effort_efficiency':round(sum(clipped.values())/max(1,allocated),4),
        'covered_minutes':covered,'perceived_quality':None,
        'total_effort_excess_minutes':max(0,allocated-scenario['facts'].get('effort_minutes',allocated)),
        'unrecognized_topic_labels':sorted({s.get('topic','') for s in sessions if s.get('topic') not in expected}),
        'session_limit_violations':session_limit_violations,
        'daily_limit_violations':sum(v>scenario['daily_limit'] for v in daily_minutes.values()) if scenario.get('daily_limit') else 0}


def facts_deadline(scenario,end):
    facts=scenario['facts']
    if facts.get('deadline_at'):
        return end<=datetime.fromisoformat(facts['deadline_at'])
    return facts['start_date']<=end.date().isoformat()<=facts['deadline']


def conventional(scenario):
    """Equal time slices, in topic rotation, with no difficulty/prioritization."""
    facts=scenario['facts']
    names=list(scenario['expected_minutes'])
    day=datetime.fromisoformat(facts['start_date']).date()
    deadline=datetime.fromisoformat(facts['deadline']).date()
    busy=[(datetime.fromisoformat(a),datetime.fromisoformat(b)) for a,b in scenario.get('busy',[])]
    sessions=[]
    quota=sum(scenario['expected_minutes'].values())/max(1,len(names))
    allocated={name:0 for name in names}
    while day<=deadline:
        for w in facts['availability']:
            if w['weekday']!=day.weekday(): continue
            cursor=timezone.make_aware(datetime.combine(day,time.fromisoformat(w['start'])))
            end=timezone.make_aware(datetime.combine(day,time.fromisoformat(w['end'])))
            while cursor+timedelta(minutes=1)<=end and any(v<quota for v in allocated.values()):
                eligible=[name for name in names if allocated[name]<quota]
                name=eligible[len(sessions)%len(eligible)]
                minutes=min(25,int(quota-allocated[name]),int((end-cursor).total_seconds()//60))
                if minutes<1: break
                finish=cursor+timedelta(minutes=minutes)
                if not any(cursor<b and finish>a for a,b in busy):
                    sessions.append({'topic':name,'start':cursor.isoformat(),'end':finish.isoformat()})
                    allocated[name]+=minutes
                cursor=finish+timedelta(minutes=5)
        day+=timedelta(days=1)
    return sessions
