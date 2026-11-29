from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST
from apps.planner.models import StudyStyleAnswer
from apps.academics.models import Semester
from apps.study_plans.models import StudyPlan
from .models import StudentProfile, BehavioralAnswer, ProfileObservation
from .forms import ProfileForm
from .profile_forms import ProgressiveBehaviorForm, SimplePreferencesForm as HabitsForm, GoalForm, EducationForm
from .profile_data import profile_progress, personalization_context
from .behavior import answer_summary

SECTIONS = [('personal', 'Informações pessoais', 'user'), ('behavior', 'Perfil comportamental', 'sparkles'),
            ('learning', 'Perfil de aprendizagem', 'book'),
            ('routine', 'Minha rotina', 'calendar'), ('habits', 'Preferências e hábitos', 'book'),
            ('academic', 'Contexto acadêmico', 'book'), ('goals', 'Meus objetivos', 'target'), ('evolution', 'Minha evolução', 'target')]


def profile_context(user, section):
    return {'student': user, 'section': section, 'sections': SECTIONS, 'setup': profile_progress(user),
            'section_title': dict((k, t) for k, t, _ in SECTIONS)[section]}


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def section(request, section='personal'):
    if section not in {s[0] for s in SECTIONS}:
        raise Http404
    if section == 'routine':
        return redirect('accounts:routine')
    if section in ('behavior','learning'):
        from .questionnaire_views import questionnaire
        return questionnaire(request,kind=section)
    profile = StudentProfile.objects.filter(user=request.user).first() or StudentProfile(user=request.user)
    context = profile_context(request.user, section)
    form = None
    bound = request.POST if request.method == 'POST' else None
    if section == 'personal':
        form = ProfileForm(bound, instance=request.user)
    elif section == 'habits':
        form = HabitsForm(bound, instance=profile)
    elif section == 'goals':
        form = GoalForm(bound, instance=profile)
        context['plans'] = StudyPlan.objects.filter(user=request.user).prefetch_related('tasks')[:12]
    elif section == 'academic':
        form = EducationForm(bound, instance=profile)
        context['semesters'] = Semester.objects.filter(user=request.user).prefetch_related('subjects')[:10]
        from apps.academics.models import EducationEnrollment
        context['enrollments']=EducationEnrollment.objects.filter(user=request.user)
    elif section == 'behavior':
        try: page = int(request.GET.get('page', '1'))
        except ValueError: page = 1
        page = max(1, min(page, 4))
        saved = {a.question_key: a.value for a in StudyStyleAnswer.objects.filter(user=request.user)}
        saved.update({a.question_key: a.value for a in BehavioralAnswer.objects.filter(user=request.user)})
        form = ProgressiveBehaviorForm(bound, page=page, initial=saved)
        context.update(page=page, next_page=min(page + 1, 4), pages=range(1, 5), answers=answer_summary(request.user))
    else:
        context['execution'] = personalization_context(request.user, 'execution')
        from .evolution import metrics,insights
        context['evolution']=metrics(request.user)
        context['learning_insights']=insights(request.user,context['evolution'])
        context['revisions'] = ProfileObservation.objects.filter(user=request.user).order_by('-created_at')[:10]
    if request.method == 'POST' and form and form.is_valid():
        try:
            with transaction.atomic():
                # Serialize concurrent section saves without allowing stale section objects to
                # overwrite other sections. Each form writes only its own fields.
                from .models import User
                User.objects.select_for_update().get(pk=request.user.pk)
                if section == 'behavior':
                    for key, value in form.cleaned_data.items():
                        model = BehavioralAnswer if key.startswith('B') else StudyStyleAnswer
                        if value not in (None, '', []):
                            model.objects.update_or_create(user=request.user, question_key=key, defaults={'value': value})
                        else:
                            model.objects.filter(user=request.user, question_key=key).delete()
                    data = form.cleaned_data
                elif section == 'personal':
                    user = form.save(commit=False)
                    user.save(update_fields=['first_name', 'last_name', 'email'])
                    data = {'fields_updated': ['first_name', 'last_name', 'email']}
                else:
                    obj = form.save(commit=False)
                    if section == 'habits':
                        fields = list(form._meta.fields) + ['habits', 'onboarding_completed', 'data_consent_at']
                        data = {**obj.habits, 'preferred_study_minutes': obj.preferred_study_minutes, 'peak_shift': obj.peak_shift}
                    else:
                        fields = list(form._meta.fields)
                        data = {key: getattr(obj, key) for key in fields}
                    if obj.pk:
                        obj.save(update_fields=fields)
                    else:
                        obj.save()
                ProfileObservation.objects.create(user=request.user, section=section, provenance='self_report' if section == 'behavior' else 'declared', data=data)
        except (IntegrityError, ValidationError):
            form.add_error(None, 'Não foi possível salvar. Confira as informações ou recarregue a página.')
        else:
            messages.success(request, 'Informações salvas. Você pode continuar quando quiser.')
            if section == 'behavior' and request.POST.get('continue'):
                return redirect(f"{request.path}?page={context['next_page']}")
            if section == 'behavior':
                return redirect(f"{request.path}?page={context['page']}")
            return redirect('accounts:profile_section', section=section)
    context['form'] = form
    return render(request, 'accounts/profile.html', context)


@never_cache
@login_required
@require_POST
def setup_visibility(request):
    profile, _ = StudentProfile.objects.get_or_create(user=request.user)
    profile.setup_dismissed_until = timezone.now() + timedelta(days=7) if request.POST.get('action') == 'dismiss' else None
    profile.save(update_fields=['setup_dismissed_until'])
    return redirect('core:index' if request.POST.get('action') == 'dismiss' else 'accounts:profile')
