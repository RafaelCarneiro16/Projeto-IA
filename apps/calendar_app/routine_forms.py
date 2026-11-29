from datetime import timedelta
from django import forms
from django.utils import timezone
from .models import RoutineCommitment


class RoutineForm(forms.ModelForm):
    recurrence=forms.ChoiceField(label='Recorrência',choices=[('weekly','Repetir semanalmente')],initial='weekly')
    second_start=forms.TimeField(label='Segundo período: início (opcional)',required=False,widget=forms.TimeInput(format='%H:%M',attrs={'type':'time'}))
    second_end=forms.TimeField(label='Segundo período: término (opcional)',required=False,widget=forms.TimeInput(format='%H:%M',attrs={'type':'time'}))
    weekdays = forms.TypedMultipleChoiceField(label='Dias da semana', coerce=int, widget=forms.CheckboxSelectMultiple,
        choices=list(enumerate(['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'])))
    confirm = forms.BooleanField(label='Confirmo o registro destes horários na minha agenda.')
    class Meta:
        model = RoutineCommitment
        fields = ['title', 'kind', 'weekdays', 'start_time', 'end_time', 'start_date', 'end_date']
        widgets = {'start_time': forms.TimeInput(format='%H:%M', attrs={'type': 'time'}),
                   'end_time': forms.TimeInput(format='%H:%M', attrs={'type': 'time'}),
                   'start_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
                   'end_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk and not self.is_bound:
            if not self.initial.get('start_date'):self.initial['start_date']=timezone.localdate()
            self.fields['end_date'].help_text='Informe até quando estes horários se repetem; a vigência não é presumida.'
        if 'recurrence' in self.fields:self.fields['recurrence'].required=False
        if self.instance.pk:
            self.fields.pop('second_start');self.fields.pop('second_end')

    def clean(self):
        data=super().clean()
        if bool(data.get('second_start'))!=bool(data.get('second_end')):raise forms.ValidationError('Informe início e término do segundo período.')
        return data


class RoutineProposalRow(RoutineForm):
    confirm = None
    recurrence=None
    second_start=None
    second_end=None


RoutineProposalFormSet = forms.formset_factory(RoutineProposalRow, extra=0, can_delete=True, max_num=20, validate_max=True, absolute_max=20)


class RoutineMessageForm(forms.Form):
    text = forms.CharField(label='Como está sua rotina?', max_length=4000, widget=forms.Textarea(attrs={'rows': 4,
        'placeholder': 'Conte seus compromissos, dias da semana e horários. Você poderá revisar tudo antes de salvar.'}))
    use_external = forms.BooleanField(required=False, label='Usar IA externa se a interpretação local não for suficiente',
        help_text='Envia apenas esta configuração ao provedor, com os limites e custos da sua conta. Não cria compromissos automaticamente.')


class RoutineDescriptionForm(forms.Form):
    constraints = forms.CharField(label='Condições e dificuldades que deseja registrar', max_length=1000, required=False,
        widget=forms.Textarea(attrs={'rows': 3}), help_text='Por exemplo: cansaço ao chegar em casa ou variação de horários. Este campo será salvo no perfil ao confirmar.')
    description = forms.CharField(label='Minha rotina atual', max_length=4000, required=False, widget=forms.Textarea(attrs={'rows': 4}))
    retain = forms.BooleanField(label='Guardar esta descrição no meu perfil para personalização.', required=False)
