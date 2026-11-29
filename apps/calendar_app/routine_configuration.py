from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from apps.accounts.models import User,StudentProfile,ProfileObservation
from apps.planner.forms import AvailabilityFormSet
from apps.planner.models import AvailabilityWindow
from .routine_forms import RoutineDescriptionForm


@never_cache
@login_required
@require_POST
def configure(request):
    with transaction.atomic():
        User.objects.select_for_update().get(pk=request.user.pk)
        description=RoutineDescriptionForm(request.POST)
        formset=AvailabilityFormSet(request.POST,queryset=AvailabilityWindow.objects.filter(user=request.user),form_kwargs={'user':request.user})
        if description.is_valid() and formset.is_valid():
            formset.save()
            profile,_=StudentProfile.objects.get_or_create(user=request.user)
            profile.routine_description=description.cleaned_data['description'] if description.cleaned_data['retain'] else ''
            profile.routine_context=description.cleaned_data['constraints'];profile.routine_reviewed_at=timezone.now()
            profile.save(update_fields=['routine_description','routine_context','routine_reviewed_at'])
            ProfileObservation.objects.create(user=request.user,section='routine',provenance='confirmed',data={'action':'availability_review','windows':AvailabilityWindow.objects.filter(user=request.user).count()})
            messages.success(request,'Rotina e disponibilidade atualizadas na Minha Agenda.')
            return redirect(reverse('calendar_app:index')+'?view=routine')
    from .agenda import index
    request.GET=request.GET.copy();request.GET['view']='routine'
    return index(request,extra={'description_form':description,'availability_formset':formset})
