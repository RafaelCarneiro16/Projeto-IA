from django import forms
from django.utils import timezone
from apps.calendar_app.models import Event


class AwarenessForm(forms.Form):
    known_on=forms.DateField(label='Quando você tomou conhecimento desta demanda?',required=False,
        widget=forms.DateInput(format='%Y-%m-%d',attrs={'type':'date'}),
        help_text='Opcional. Deixe em branco se não lembrar. A data de cadastro não será usada como substituta.')

    def __init__(self,*args,demand,**kwargs):
        self.demand=demand
        super().__init__(*args,**kwargs)

    def clean_known_on(self):
        value=self.cleaned_data['known_on']
        if value and value>timezone.localdate():raise forms.ValidationError('Escolha hoje ou uma data anterior, ou deixe em branco.')
        started=Event.objects.filter(user_id=self.demand.user_id,study_task__plan__demand=self.demand,actual_started_at__isnull=False).order_by('actual_started_at').first()
        if value and started and value>timezone.localdate(started.actual_started_at):raise forms.ValidationError('A data de conhecimento precisa ser anterior ou igual ao início que você registrou.')
        if value:
            from apps.accounts.evolution import recorded_starts
            history=recorded_starts(self.demand.user,[self.demand])[self.demand.pk]
            if any(value>timezone.localdate(start) for start,_ in history):
                raise forms.ValidationError('A data de conhecimento precisa ser anterior ou igual ao início que você registrou.')
        return value
