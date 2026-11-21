from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower
from django.core.validators import MaxValueValidator, MinValueValidator


class User(AbstractUser):
    """Account identity; password hashing and username login are managed by Django."""

    email = models.EmailField("e-mail", unique=True)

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
        POSTGRADUATE = "postgraduate", "Pós-graduação"
        INDEPENDENT = "independent", "Estudo independente"

    class Theme(models.TextChoices):
        SYSTEM = "system", "Automático"
        LIGHT = "light", "Claro"
        DARK = "dark", "Escuro"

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
    theme = models.CharField("tema", max_length=10, choices=Theme.choices, default=Theme.SYSTEM)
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
                condition=models.Q(theme__in=["system", "light", "dark"]),
                name="accounts_profile_valid_theme",
            ),
            models.CheckConstraint(
                condition=models.Q(education_level__in=[
                    "unspecified", "primary", "secondary", "higher", "postgraduate", "independent",
                ]),
                name="accounts_profile_valid_education",
            ),
        ]

    def __str__(self):
        return f"Perfil de {self.user.username}"
