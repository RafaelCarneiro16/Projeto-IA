from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import OwnedModel


class EducationEnrollment(OwnedModel):
    KINDS=[('undergraduate','Graduação'),('technical','Curso técnico'),('vocational','Profissionalizante'),('specialization','Especialização'),('masters','Mestrado'),('doctorate','Doutorado'),('free','Curso livre'),('school','Educação básica'),('other','Outra formação')]
    STATUSES=[('ongoing','Em andamento'),('completed','Concluída'),('paused','Trancada / pausada'),('planned','Pretendo iniciar'),('withdrawn','Interrompida')]
    name=models.CharField('curso ou formação',max_length=180)
    kind=models.CharField('tipo de formação',max_length=20,choices=KINDS,default='undergraduate')
    institution=models.CharField('instituição (opcional)',max_length=180,blank=True)
    status=models.CharField('situação',max_length=20,choices=STATUSES,default='ongoing')
    main=models.BooleanField('minha formação principal',default=False)
    class Meta:
        ordering=['-main','name']
        constraints=[models.UniqueConstraint(fields=['user'],condition=models.Q(main=True),name='one_main_education')]
    def __str__(self):return self.name


class Semester(OwnedModel):
    education=models.ForeignKey(EducationEnrollment,on_delete=models.SET_NULL,null=True,blank=True,related_name='semesters',verbose_name='formação')
    owned_relations=('education',)
    name = models.CharField("nome do período", max_length=120)
    start_date = models.DateField("início", default=timezone.localdate)
    end_date = models.DateField("término")

    class Meta:
        ordering = ("-start_date", "name")
        verbose_name = "período letivo"
        constraints = [models.CheckConstraint(condition=models.Q(end_date__gte=models.F("start_date")), name="academics_semester_valid_dates")]

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "O término deve ser igual ou posterior ao início."})

    def __str__(self):
        return self.name


class Subject(OwnedModel):
    WEEKDAYS = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")

    class Difficulty(models.IntegerChoices):
        VERY_EASY = 1, "1 - Muito fácil"
        EASY = 2, "2 - Fácil"
        MEDIUM = 3, "3 - Média"
        HARD = 4, "4 - Difícil"
        VERY_HARD = 5, "5 - Muito difícil"

    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="subjects", verbose_name="período")
    name = models.CharField("disciplina", max_length=140)
    teacher = models.CharField("professor(a)", max_length=140, blank=True)
    schedule = models.CharField("dias e horários", max_length=200, blank=True)
    class_times = models.JSONField(default=dict, blank=True)
    location = models.CharField("sala ou local", max_length=140, blank=True)
    notes = models.TextField("anotações", max_length=4000, blank=True)
    difficulty = models.PositiveSmallIntegerField(
        "dificuldade percebida",
        choices=Difficulty.choices,
        default=Difficulty.MEDIUM,
        help_text="Quanto esta disciplina costuma ser difícil para você.",
    )
    owned_relations = ("semester",)

    class Meta:
        ordering = ("name",)
        verbose_name = "disciplina"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(difficulty__gte=1, difficulty__lte=5),
                name="academics_subject_valid_difficulty",
            ),
        ]

    @property
    def display_schedule(self):
        return " · ".join(
            f"{day}: {', '.join(f'{start}–{end}' for start, end in self.class_times[str(index)])}"
            for index, day in enumerate(self.WEEKDAYS) if str(index) in self.class_times
        ) or self.schedule

    def __str__(self):
        return self.name
