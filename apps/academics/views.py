from django.shortcuts import render
from django.views.decorators.http import require_safe
from django.views.decorators.cache import never_cache
from django.db.models import Prefetch

from .models import Semester, Subject
from apps.calendar_app.models import Event


@never_cache
@require_safe
def index(request):
    context = {"semesters": [], "subjects": [], "assessments": [], "subject_count": 0, "semester_count": 0}
    if request.user.is_authenticated:
        from .followup import weekly_followup
        context['followup'] = weekly_followup(request.user)
        semesters = Semester.objects.filter(user=request.user).prefetch_related(Prefetch("subjects", queryset=Subject.objects.filter(user=request.user)))
        subjects = Subject.objects.filter(user=request.user).select_related("semester")
        context.update(semesters=semesters, subjects=subjects, assessments=Event.objects.filter(user=request.user, category__in=["exam", "assignment"]).select_related("subject"), subject_count=subjects.count(), semester_count=semesters.count())
    return render(request, "academics/index.html", context)
