from django import forms
from apps.planner.forms import StudyStyleForm
from .behavior import ALL_QUESTIONS, SCALE
from .forms import StudyRoutineForm
from .models import StudentProfile


class ProgressiveBehaviorForm(StudyStyleForm):
    def __init__(self, *args, page=1, **kwargs):
        super().__init__(*args, **kwargs)
        self.questions = ALL_QUESTIONS[(page - 1) * 6:page * 6]
        existing = self.fields
        self.fields = {}
        for q in self.questions:
            if q['id'].startswith('B'):
                field = forms.TypedChoiceField(label=q['texto'], choices=[('', 'Ainda não responder')] + SCALE,
                                               coerce=int, empty_value=None, widget=forms.RadioSelect)
            else:
                field = existing[q['id']]
            field.required = False
            self.fields[q['id']] = field

    def clean(self):
        data = forms.Form.clean(self)
        for q in self.questions:
            value = data.get(q['id'])
            if isinstance(value, list) and len(value) > q.get('max_respostas', 1):
                self.add_error(q['id'], f"Escolha no máximo {q['max_respostas']} opções.")
        return data


class HabitsForm(StudyRoutineForm):
    frequency = forms.ChoiceField(label='Em quantos dias da semana costuma estudar?', required=False,
        choices=[('', 'Ainda não informar')] + [(str(i), str(i)) for i in range(8)])
    habitual_minutes = forms.IntegerField(label='Tempo habitual por dia (minutos)', min_value=0, max_value=720, required=False)
    start_difficulty = forms.ChoiceField(label='O que dificulta começar?', required=False,
        choices=[('', 'Ainda não informar'), ('none', 'Não percebo dificuldade'), ('unclear', 'Não sei por onde começar'), ('tired', 'Cansaço'), ('distraction', 'Distrações'), ('complex', 'Tarefas complexas')])
    concentration = forms.ChoiceField(label='Como está sua concentração?', required=False,
        choices=[('', 'Ainda não informar'), ('steady', 'Consigo manter o foco'), ('variable', 'Varia conforme o dia'), ('difficult', 'Tenho dificuldade frequente')])
    strategies = forms.MultipleChoiceField(label='Estratégias que já utiliza', required=False, widget=forms.CheckboxSelectMultiple,
        choices=[('recall', 'Recordar sem consultar'), ('spacing', 'Revisar em dias diferentes'), ('exercises', 'Resolver exercícios'), ('reread', 'Reler'), ('summary', 'Resumir'), ('none', 'Ainda não tenho uma estratégia')])
    formats = forms.MultipleChoiceField(label='Formatos que prefere utilizar', required=False, widget=forms.CheckboxSelectMultiple,
        choices=[('reading', 'Leitura'), ('video', 'Vídeo'), ('exercises', 'Exercícios'), ('audio', 'Áudio')],
        help_text='Preferências de uso não comprovam que você aprende melhor por um formato.')
    environment = forms.CharField(label='Como é seu ambiente de estudo?', max_length=500, required=False, widget=forms.Textarea(attrs={'rows': 2}))
    experience = forms.CharField(label='Técnicas que conhece e como percebe seu desempenho', max_length=1000, required=False, widget=forms.Textarea(attrs={'rows': 3}))
    habit_keys = ('frequency', 'habitual_minutes', 'start_difficulty', 'concentration', 'strategies', 'formats', 'environment', 'experience')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.previous_preferences = {key: getattr(self.instance, key) for key in ('preferred_study_minutes', 'max_daily_study_minutes', 'weekly_goal_hours', 'peak_shift')}
        for key in self.habit_keys:
            self.initial[key] = self.instance.habits.get(key, '')
        # Partial saves must not force unrelated numeric settings to be entered.
        for field in self.fields.values():
            field.required = False

    def clean(self):
        data = super().clean()
        for key, previous in self.previous_preferences.items():
            if not data.get(key):
                data[key] = previous
        if 'none' in data.get('strategies', []) and len(data['strategies']) > 1:
            self.add_error('strategies', 'Escolha as estratégias que utiliza ou indique que ainda não utiliza nenhuma.')
        return data

    def save(self, commit=True):
        # Empty legacy numeric settings preserve the existing declared/default value.
        for key in ('preferred_study_minutes', 'max_daily_study_minutes', 'weekly_goal_hours', 'peak_shift'):
            if not self.cleaned_data.get(key):
                setattr(self.instance, key, self.previous_preferences[key])
        profile = super().save(commit=False)
        profile.habits = {key: self.cleaned_data[key] for key in self.habit_keys if self.cleaned_data.get(key) not in (None, '', [])}
        if commit:
            profile.save()
        return profile


class GoalForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ['study_goal']
        widgets = {'study_goal': forms.Textarea(attrs={'rows': 4, 'placeholder': 'O que você deseja aprender ou alcançar?'})}


class SimplePreferencesForm(StudyRoutineForm):
    formats = forms.MultipleChoiceField(label='Formatos que gosta de utilizar',required=False,widget=forms.CheckboxSelectMultiple,
        choices=[('reading','Leitura'),('video','Vídeo'),('exercises','Exercícios'),('audio','Áudio')],help_text='Preferências de uso não demonstram maior capacidade de aprender por um formato.')
    environment = forms.CharField(label='Ambiente e recursos disponíveis',max_length=500,required=False,widget=forms.Textarea(attrs={'rows':3}))
    class Meta(StudyRoutineForm.Meta):
        fields=('peak_shift','data_consent')
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for key in ('formats','environment'): self.initial[key]=self.instance.habits.get(key,'')
        self.fields['peak_shift'].required=False
    def clean_peak_shift(self):
        return self.cleaned_data.get('peak_shift') or self.instance.peak_shift
    def save(self,commit=True):
        profile=super().save(commit=False)
        profile.habits={**profile.habits,'peak_shift':profile.peak_shift,'formats':self.cleaned_data['formats'],'environment':self.cleaned_data['environment']}
        if commit:profile.save()
        return profile


class EducationForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ['education_level']
