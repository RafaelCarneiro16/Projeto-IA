from django import forms
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.shortcuts import get_object_or_404,render,redirect
from django.db import transaction
from apps.accounts.models import User
from .models import EducationEnrollment
from .catalog import COURSES

class EducationForm(forms.ModelForm):
    class Meta:
        model=EducationEnrollment
        fields=['kind','name','institution','status','main']
        widgets={'name':forms.TextInput(attrs={'list':'education-catalog','placeholder':'Pesquise ou escreva outro curso'})}

@never_cache
@login_required
@require_http_methods(['GET','POST'])
def edit(request,pk=None):
    obj=get_object_or_404(EducationEnrollment,user=request.user,pk=pk) if pk else EducationEnrollment(user=request.user)
    form=EducationForm(request.POST if request.method=='POST' else None,instance=obj)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            User.objects.select_for_update().get(pk=request.user.pk)
            record=form.save(commit=False)
            if record.main:EducationEnrollment.objects.filter(user=request.user,main=True).exclude(pk=record.pk).update(main=False)
            record.save()
        return redirect('accounts:profile_section',section='academic')
    return render(request,'academics/education_form.html',{'form':form,'courses':COURSES,'title':'Editar formação' if pk else 'Adicionar formação'})
