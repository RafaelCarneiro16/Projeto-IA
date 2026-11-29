"""Optional learning observations, separate from completion and academic grades."""
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator,MaxValueValidator
from django.db import models
from apps.core.models import OwnedModel

RATING=[(1,'Muito baixa'),(2,'Baixa'),(3,'Intermediária'),(4,'Boa'),(5,'Muito boa')]


class ClassReflection(OwnedModel):
    event=models.OneToOneField('calendar_app.Event',on_delete=models.CASCADE,related_name='class_reflection')
    attendance=models.CharField(max_length=10,blank=True,choices=[('present','Estive presente'),('partial','Parcialmente'),('absent','Não participei')])
    concentration=models.PositiveSmallIntegerField(null=True,blank=True,choices=RATING)
    comprehension=models.PositiveSmallIntegerField(null=True,blank=True,choices=RATING)
    importance=models.PositiveSmallIntegerField(null=True,blank=True,choices=RATING)
    content=models.CharField(max_length=2000,blank=True)
    difficulty=models.CharField(max_length=1000,blank=True)
    notes=models.CharField(max_length=1000,blank=True)
    wants_review=models.BooleanField(default=False)
    owned_relations=('event',)

    def clean(self):
        super().clean()
        if self.event_id and self.event.category!='class': raise ValidationError('Este acompanhamento é próprio de uma aula.')


class ReviewRecommendation(OwnedModel):
    reflection=models.ForeignKey(ClassReflection,null=True,blank=True,on_delete=models.SET_NULL,related_name='reviews')
    previous=models.OneToOneField('self',null=True,blank=True,on_delete=models.SET_NULL,related_name='next_review')
    event=models.OneToOneField('calendar_app.Event',null=True,blank=True,on_delete=models.SET_NULL,related_name='review_recommendation')
    topic=models.CharField(max_length=180)
    suggested_date=models.DateField()
    interval_days=models.PositiveSmallIntegerField(default=3,validators=[MinValueValidator(1),MaxValueValidator(60)])
    duration_minutes=models.PositiveSmallIntegerField(default=25,validators=[MinValueValidator(5),MaxValueValidator(120)])
    status=models.CharField(max_length=15,default='pending',choices=[('pending','Proposta'),('confirmed','Agendada'),('completed','Concluída'),('dismissed','Dispensada')])
    rationale=models.JSONField(default=dict)
    owned_relations=('reflection','previous','event')

    class Meta:
        constraints=[models.UniqueConstraint(fields=['reflection'],condition=models.Q(previous__isnull=True),name='one_root_review_per_reflection')]


class ReviewAttempt(OwnedModel):
    RESULT=[('independent','Consegui sem consultar'),('with_help','Consegui com ajuda'),('not_yet','Ainda não consegui')]
    recommendation=models.OneToOneField(ReviewRecommendation,on_delete=models.CASCADE,related_name='attempt')
    retrieval=models.CharField(max_length=15,choices=RESULT,blank=True)
    explanation=models.CharField(max_length=15,choices=RESULT,blank=True)
    application=models.CharField(max_length=15,choices=RESULT,blank=True)
    correct=models.PositiveSmallIntegerField(null=True,blank=True)
    attempted=models.PositiveSmallIntegerField(null=True,blank=True)
    notes=models.CharField(max_length=1000,blank=True)
    owned_relations=('recommendation',)

    def clean(self):
        super().clean()
        if (self.correct is None)!=(self.attempted is None) or (self.correct is not None and (self.attempted<1 or self.correct>self.attempted)):
            raise ValidationError('Informe acertos e tentativas juntos; acertos não podem superar as tentativas.')
