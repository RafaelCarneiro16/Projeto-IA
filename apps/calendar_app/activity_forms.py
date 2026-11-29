from django import forms
import uuid
from django.core.exceptions import ValidationError
from django.db.models import Q
from apps.core.forms import OwnedModelForm
from .models import Event

class ActivityForm(OwnedModelForm):
    checklist_text=forms.CharField(label='Checklist (uma etapa por linha)',max_length=5000,required=False,widget=forms.Textarea(attrs={'rows':4}))
    confirm_overlap=forms.BooleanField(label='Revisei o conflito e desejo manter os horários sobrepostos.',required=False)
    expected_version=forms.CharField(required=False,widget=forms.HiddenInput)
    request_key=forms.UUIDField(required=False,widget=forms.HiddenInput)
    class Meta:
        model=Event
        fields=['title','category','start','end','all_day','subject','study_task','priority','executable','flexible','description']
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['category'].label='Tipo de atividade'
        self.fields['priority'].required=False
        self.fields['executable'].help_text='Tarefas e sessões de estudo já permitem conclusão. Ative para outros tipos, se fizer sentido.'
        self.fields['flexible'].help_text='Permite reagendar pelo calendário. Séries e sessões do planejador conservam suas restrições.'
        task_choices=Q(scheduled_event__isnull=True)
        if self.instance.pk:task_choices|=Q(scheduled_event=self.instance.pk)
        self.fields['study_task'].queryset=self.fields['study_task'].queryset.filter(task_choices)
        if self.instance.pk:
            self.initial['expected_version']=self.instance.updated_at.isoformat()
            self.initial['checklist_text']='\n'.join(self.instance.checklist.values_list('title',flat=True))
        elif not self.is_bound:self.initial['request_key']=uuid.uuid4()
    def clean(self):
        data=super().clean()
        lines=[x.strip() for x in data.get('checklist_text','').splitlines() if x.strip()]
        if len(lines)>30 or any(len(x)>180 for x in lines):self.add_error('checklist_text','Use até 30 etapas, com até 180 caracteres cada.')
        self.checklist_lines=lines
        if data.get('study_task'):
            self.instance.executable=True;data['executable']=True
        if self.instance.pk and self.instance.source=='planner' and (data.get('start')!=self.instance.start or data.get('end')!=self.instance.end):
            self.add_error(None,'Sessões do planejador precisam de replanejamento antes de alterar horários.')
        return data

    def clean_priority(self):return self.cleaned_data.get('priority') or self.instance.priority or 2

class ExecutionForm(forms.Form):
    status=forms.ChoiceField(label='Situação',choices=Event.Status.choices)
    actual_minutes=forms.IntegerField(label='Tempo realizado em minutos (opcional)',required=False,min_value=0,max_value=1440)
    difficulty=forms.CharField(label='Dificuldades (opcional)',required=False,max_length=1000,widget=forms.Textarea(attrs={'rows':3}))
    perception=forms.ChoiceField(label='Como percebe sua aprendizagem? (opcional)',required=False,choices=[('','Ainda não informar')]+list(Event._meta.get_field('learning_perception').choices))
    version=forms.CharField(widget=forms.HiddenInput)
