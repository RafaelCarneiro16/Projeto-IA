"""Weekly academic observations from existing records; no inferred mastery."""
from datetime import timedelta
from django.db.models import Q
from django.utils import timezone
from apps.calendar_app.models import Event, ClassReflection, ReviewRecommendation
from apps.calendar_app.execution import available_intervals
from apps.planner.models import AvailabilityWindow


def weekly_followup(user):
    from apps.accounts.evolution import completion_trend
    now = timezone.now()
    today = timezone.localdate()
    end = today + timedelta(days=7)
    has_declared_availability = AvailabilityWindow.objects.filter(user=user).exists()
    academic = Event.objects.filter(user=user).filter(Q(category__in=['study', 'exam', 'assignment', 'class']) | Q(study_task__isnull=False))
    week = academic.filter(start__date__gte=today, start__date__lt=end)
    study = week.filter(category='study')
    planned = sum(event.planned_minutes for event in study.only('start', 'end'))
    available = 0
    for offset in range(7):
        intervals = []
        for left, right in sorted(available_intervals(user, today + timedelta(days=offset))):
            left = max(left, now)
            if left >= right:
                continue
            if intervals and left <= intervals[-1][1]:
                intervals[-1] = (intervals[-1][0], max(right, intervals[-1][1]))
            else:
                intervals.append((left, right))
        available += sum(int((right-left).total_seconds()//60) for left, right in intervals)
    prior = academic.filter(start__gte=now-timedelta(days=14), end__lt=now)
    recorded = prior.filter(status__in=['done', 'partial', 'missed', 'deferred'])
    difficulties = list(ClassReflection.objects.filter(user=user, comprehension__lte=2,
        event__end__gte=now-timedelta(days=30)).select_related('event__subject').order_by('-event__end')[:5])
    pending = ReviewRecommendation.objects.filter(user=user, status='pending')
    return {'start':today, 'end':end-timedelta(days=1), 'completion_trend':completion_trend(user), 'planned_minutes':planned,
        'free_declared_minutes':available if has_declared_availability else None,
        'has_declared_availability':has_declared_availability, 'no_free_capacity':available == 0,
        'deadlines':list(week.filter(category__in=['exam', 'assignment']).order_by('start')[:8]),
        'difficulties':difficulties, 'pending_reviews':pending.count(),
        'overdue_review_proposals':pending.filter(suggested_date__lt=today).count(),
        'postponed':prior.filter(status__in=['missed', 'deferred']).count(),
        'done':recorded.filter(status='done').count(), 'recorded':recorded.count(),
        'unknown':prior.exclude(status__in=['done', 'partial', 'missed', 'deferred']).count()}
