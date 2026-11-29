from django import forms
from .models import ClassReflection,ReviewAttempt


class ReflectionForm(forms.ModelForm):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for key in ('attendance','concentration','comprehension','importance'):
            self.fields[key].choices=[('','Não informado')]+[(value,label) for value,label in self.fields[key].choices if value!='']
    class Meta:
        model=ClassReflection
        fields=['attendance','concentration','comprehension','importance','content','difficulty','notes','wants_review']
        labels={'attendance':'Participação','concentration':'Concentração percebida','comprehension':'Compreensão percebida','importance':'Importância do conteúdo','content':'O que foi estudado?','difficulty':'Dificuldades','notes':'Observações','wants_review':'Quero uma proposta de revisão'}
        widgets={key:forms.Textarea(attrs={'rows':2}) for key in ('content','difficulty','notes')}


class AttemptForm(forms.ModelForm):
    actual_minutes=forms.IntegerField(label='Minutos realizados, se souber',min_value=1,max_value=1440,required=False)
    propose_next=forms.BooleanField(label='Quero ver uma proposta para a próxima revisão',required=False,initial=True)
    class Meta:
        model=ReviewAttempt
        fields=['retrieval','explanation','application','correct','attempted','notes']
        labels={'retrieval':'Conseguiu recuperar sem consultar?','explanation':'Conseguiu explicar?','application':'Conseguiu aplicar?','correct':'Exercícios corretos','attempted':'Exercícios tentados','notes':'Observações'}
        widgets={'notes':forms.Textarea(attrs={'rows':2})}
    def clean(self):
        data=super().clean()
        if not any(data.get(k) for k in ('retrieval','explanation','application','attempted')):
            raise forms.ValidationError('Registre pelo menos uma tentativa de recuperação, explicação ou aplicação.')
        return data
