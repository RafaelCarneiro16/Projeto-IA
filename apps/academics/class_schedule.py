from datetime import datetime, time, timedelta

from django.utils import timezone

from apps.calendar_app.models import Event


def sync_classes(subject, semester):
    existing = {(event.start, event.end): event for event in subject.generated_classes.all()}
    slots = {
        int(day): [(time.fromisoformat(start), time.fromisoformat(end)) for start, end in times]
        for day, times in subject.class_times.items()
    }
    blocks = []
    renamed = []
    if slots:
        day = semester.start_date
        while day <= semester.end_date:
            for start_time, end_time in slots.get(day.weekday(), ()):
                start = timezone.make_aware(datetime.combine(day, start_time))
                end = timezone.make_aware(datetime.combine(day, end_time))
                event = existing.pop((start, end), None)
                if event is None:
                    blocks.append(Event(
                        user_id=subject.user_id, title=subject.name, category=Event.Category.CLASS,
                        subject=subject, class_subject=subject, start=start, end=end,
                    ))
                elif event.title != subject.name:
                    event.title = subject.name
                    event.updated_at = timezone.now()
                    renamed.append(event)
            if day == semester.end_date:
                break
            day += timedelta(days=1)

    obsolete = Event.objects.filter(pk__in=[event.pk for event in existing.values()])
    obsolete.filter(class_reflection__isnull=False).update(class_subject=None)
    obsolete.filter(class_reflection__isnull=True).delete()
    Event.objects.bulk_create(blocks)
    Event.objects.bulk_update(renamed, ["title", "updated_at"])
