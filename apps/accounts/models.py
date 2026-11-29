from django.contrib.auth.models import AbstractUser
from django.db import models
from apps.core.themes import theme_choices
from django.db.models.functions import Lower
from django.core.validators import MaxValueValidator, MinValueValidator


class User(AbstractUser):
    """Account identity; password hashing and username login are managed by Django."""

    email = models.EmailField("e-mail", unique=True)

    def save(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        from django.db import transaction
        from apps.assistant.models import AgentPolicy
        with transaction.atomic():
            updated = kwargs.get('update_fields')
            changes_access = updated is None or bool({'is_active', 'is_superuser'} & set(updated))
            if self.pk and changes_access and (not self.is_active or not self.is_superuser):
                AgentPolicy.current(); AgentPolicy.objects.select_for_update().get(pk=1)
                previous = type(self).objects.filter(pk=self.pk, is_active=True, is_superuser=True).exists()
                if previous and not type(self).objects.filter(is_active=True, is_superuser=True).exclude(pk=self.pk).exists():
                    raise ValidationError('O último superadministrador ativo precisa ser preservado.')
            return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        from django.db import transaction
        from apps.assistant.models import AgentPolicy
        with transaction.atomic():
            AgentPolicy.current(); AgentPolicy.objects.select_for_update().get(pk=1)
            if type(self).objects.filter(pk=self.pk, is_active=True, is_superuser=True).exists() and not type(self).objects.filter(is_active=True, is_superuser=True).exclude(pk=self.pk).exists():
                raise ValidationError('O último superadministrador ativo precisa ser preservado.')
            return super().delete(*args, **kwargs)

    class Meta(AbstractUser.Meta):
        verbose_name = "usuário"
        verbose_name_plural = "usuários"
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique"),
        ]


class StudentProfile(models.Model):
    class EducationLevel(models.TextChoices):
        UNSPECIFIED = "unspecified", "Não informado"
        PRIMARY = "primary", "Ensino fundamental"
        SECONDARY = "secondary", "Ensino médio"
        HIGHER = "higher", "Ensino superior"
        HIGHER_ONGOING = 'higher_ongoing', 'Graduação em andamento'
        POSTGRADUATE = "postgraduate", "Pós-graduação"
        INDEPENDENT = "independent", "Estudo independente"

    class PeakShift(models.TextChoices):
        NO_PREFERENCE = "no_preference", "Sem preferência"
        MORNING = "morning", "Manhã"
        AFTERNOON = "afternoon", "Tarde"
        EVENING = "evening", "Noite"

    class ProcrastinationLevel(models.IntegerChoices):
        RARELY = 1, "1 - Raramente"
        FEW_TIMES = 2, "2 - Poucas vezes"
        SOMETIMES = 3, "3 - Às vezes"
        OFTEN = 4, "4 - Frequentemente"
        ALMOST_ALWAYS = 5, "5 - Quase sempre"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    education_level = models.CharField(
        "nível de ensino", max_length=20, choices=EducationLevel.choices,
        default=EducationLevel.UNSPECIFIED,
    )
    theme = models.CharField("tema", max_length=32, choices=theme_choices, default="system")
    study_goal = models.CharField("objetivo de aprendizagem", max_length=500, blank=True)
    preferred_study_minutes = models.PositiveSmallIntegerField(
        "duração preferida de estudo", default=25,
        validators=[MinValueValidator(5), MaxValueValidator(180)],
    )
    max_daily_study_minutes = models.PositiveSmallIntegerField(
        "limite diário de estudo (minutos)",
        default=180,
        help_text="Quanto tempo, no máximo, você consegue estudar em um dia.",
        validators=[MinValueValidator(30), MaxValueValidator(720)],
    )
    weekly_goal_hours = models.PositiveSmallIntegerField(
        "meta semanal (horas)",
        default=10,
        help_text="Quantas horas por semana você quer dedicar aos estudos.",
        validators=[MinValueValidator(1), MaxValueValidator(80)],
    )
    peak_shift = models.CharField(
        "turno em que você rende mais",
        max_length=15,
        choices=PeakShift.choices,
        default=PeakShift.NO_PREFERENCE,
    )
    procrastination_level = models.PositiveSmallIntegerField(
        "com que frequência você adia o estudo?",
        choices=ProcrastinationLevel.choices,
        default=ProcrastinationLevel.SOMETIMES,
        help_text="Serve só para ajustar o plano ao seu ritmo. Não é uma avaliação sobre você.",
    )
    onboarding_completed = models.BooleanField("rotina configurada", default=False)
    data_consent = models.BooleanField(
        "autorizo o uso dos meus dados de estudo neste projeto acadêmico",
        default=False,
        help_text="Opcional. Permite usar seus registros, sem identificação pessoal, para treinar e avaliar o modelo do projeto. Você pode desfazer isto aqui a qualquer momento.",
    )
    data_consent_at = models.DateTimeField("consentimento registrado em", blank=True, null=True)
    habits = models.JSONField("hábitos declarados", default=dict, blank=True)
    routine_description = models.TextField("descrição autorizada da rotina", max_length=4000, blank=True)
    routine_context = models.CharField("condições e dificuldades da rotina", max_length=1000, blank=True)
    routine_reviewed_at = models.DateTimeField(null=True, blank=True)
    setup_dismissed_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "perfil do estudante"
        verbose_name_plural = "perfis dos estudantes"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(preferred_study_minutes__gte=5, preferred_study_minutes__lte=180),
                name="accounts_profile_study_minutes_range",
            ),
            models.CheckConstraint(
                condition=models.Q(max_daily_study_minutes__gte=30, max_daily_study_minutes__lte=720),
                name="accounts_profile_daily_minutes_range",
            ),
            models.CheckConstraint(
                condition=models.Q(weekly_goal_hours__gte=1, weekly_goal_hours__lte=80),
                name="accounts_profile_weekly_hours_range",
            ),
            models.CheckConstraint(
                condition=models.Q(procrastination_level__gte=1, procrastination_level__lte=5),
                name="accounts_profile_procrastination_range",
            ),
            models.CheckConstraint(
                condition=models.Q(peak_shift__in=["no_preference", "morning", "afternoon", "evening"]),
                name="accounts_profile_valid_peak_shift",
            ),
            models.CheckConstraint(
                condition=models.Q(education_level__in=[
                    "unspecified", "primary", "secondary", "higher", "higher_ongoing", "postgraduate", "independent",
                ]),
                name="accounts_profile_valid_education",
            ),
        ]

    def __str__(self):
        return f"Perfil de {self.user.username}"


class BehavioralAnswer(models.Model):
    """Original ELEVA items only. Existing scientific-base answers stay in planner."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    question_key = models.CharField(max_length=30)
    value = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    version = models.CharField(max_length=20, default="eleva-profile-v1")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'question_key'], name='profile_behavior_unique'),
                       models.CheckConstraint(condition=models.Q(value__gte=1, value__lte=5), name='profile_behavior_range')]


class ProfileObservation(models.Model):
    """Versioned user declarations; never silently classified as observed behavior."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    section = models.CharField(max_length=30)
    provenance = models.CharField(max_length=20, default="declared")
    version = models.CharField(max_length=30, default="eleva-profile-v1")
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
