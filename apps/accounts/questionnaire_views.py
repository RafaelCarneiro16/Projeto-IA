import json
from django import forms
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods,require_POST
from django.http import JsonResponse,Http404
from django.shortcuts import render,redirect
from django.db import transaction
from apps.planner.models import StudyStyleAnswer
from .models import BehavioralAnswer,ProfileObservation,User
from .questionnaires import SETS,VERSION,options,valid,saved_answers,report

class QuestionForm(forms.Form):
    def __init__(self,*args,question,**kwargs):
        super().__init__(*args,**kwargs)
        if question.get('tipo')=='multipla':
            self.fields['value']=forms.MultipleChoiceField(label=question['texto'],choices=options(question),required=False,widget=forms.CheckboxSelectMultiple)
        else:
            self.fields['value']=forms.ChoiceField(label=question['texto'],choices=options(question),required=False,widget=forms.RadioSelect)

def save_answer(user,kind,key,value):
    q=next((q for q in SETS[kind] if q['id']==key),None)
    if q is None: raise ValueError('Pergunta desconhecida.')
    if key.startswith(('B','P')) and value not in (None,''):
        if isinstance(value,str) and value in ('1','2','3','4','5'): value=int(value)
    empty=value in (None,'',[])
    if not empty and not valid(q,value): raise ValueError('Selecione uma resposta válida para esta pergunta.')
    model=StudyStyleAnswer if key.startswith('Q') else BehavioralAnswer
    with transaction.atomic():
        User.objects.select_for_update().get(pk=user.pk)
        previous=model.objects.filter(user=user,question_key=key).first()
        if empty: model.objects.filter(user=user,question_key=key).delete()
        else:
            defaults={'value':value}
            if model is BehavioralAnswer: defaults['version']=VERSION
            model.objects.update_or_create(user=user,question_key=key,defaults=defaults)
        if (previous.value if previous else None)!=(None if empty else value):
            ProfileObservation.objects.create(user=user,section=kind,provenance='self_report',version=VERSION,data={'key':key,'value':None if empty else value})

@never_cache
@login_required
@require_http_methods(['GET','POST'])
def questionnaire(request,kind):
    if kind not in SETS: raise Http404
    from .profile_views import profile_context
    questions=SETS[kind]; saved=saved_answers(request.user,kind)
    try: index=max(0,min(int(request.GET.get('q','1'))-1,len(questions)-1))
    except ValueError: index=0
    if 'q' not in request.GET:
        index=next((i for i,q in enumerate(questions) if q['id'] not in saved),0)
    q=questions[index]
    form=QuestionForm(request.POST if request.method=='POST' else None,question=q,initial={'value':saved.get(q['id'])})
    if request.method=='POST' and form.is_valid():
        try: save_answer(request.user,kind,q['id'],form.cleaned_data['value'])
        except ValueError as e: form.add_error('value',str(e))
        else:
            if len(saved_answers(request.user,kind)) == len(questions): return redirect(f'{request.path}?results=1')
            return redirect(f'{request.path}?q={min(index+2,len(questions))}')
    context=profile_context(request.user,kind)
    context.update(form=form,question=q,kind=kind,quiz_version=VERSION,position=index+1,total=len(questions),
        previous=max(1,index),next=min(index+2,len(questions)),answered=len(saved),percent=round(len(saved)/len(questions)*100),
        results=report(request.user,kind),show_results=request.GET.get('results')=='1' or ('q' not in request.GET and len(saved)==len(questions)),
        previous_evaluations=ProfileObservation.objects.filter(user=request.user,section=kind,data__action='retake').order_by('-created_at')[:5])
    return render(request,'accounts/questionnaire.html',context)

@never_cache
@login_required
@require_POST
def autosave(request,kind):
    if kind not in SETS: raise Http404
    try:
        if len(request.body)>4096: raise ValueError('Resposta muito longa.')
        data=json.loads(request.body)
        if not isinstance(data,dict) or data.get('version')!=VERSION: raise ValueError('A avaliação mudou. Recarregue a página.')
        save_answer(request.user,kind,data.get('key'),data.get('value'))
    except (ValueError,TypeError,AttributeError): return JsonResponse({'detail':'Não foi possível salvar. Confira a resposta e recarregue se necessário.'},status=400)
    return JsonResponse({'saved':True,'answered':len(saved_answers(request.user,kind)),'total':len(SETS[kind])})

@never_cache
@login_required
@require_http_methods(['GET','POST'])
def retake(request,kind):
    if kind not in SETS: raise Http404
    if request.method=='POST':
        with transaction.atomic():
            User.objects.select_for_update().get(pk=request.user.pk)
            ProfileObservation.objects.create(user=request.user,section=kind,provenance='self_report',version=VERSION,data={'action':'retake','answers':saved_answers(request.user,kind),'result':report(request.user,kind)})
            keys=[q['id'] for q in SETS[kind]]
            StudyStyleAnswer.objects.filter(user=request.user,question_key__in=keys).delete()
            BehavioralAnswer.objects.filter(user=request.user,question_key__in=keys).delete()
        return redirect('accounts:profile_section',section=kind)
    return render(request,'core/confirm_delete.html',{'object':'as respostas desta avaliação','return_url':f'/contas/perfil/{kind}/?results=1','delete_warning':'Somente esta avaliação será reiniciada. O resultado anterior permanece no histórico privado; a outra avaliação não será alterada.'})
