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

    class Meta:
        verbose_name = "perfil do estudante"
        verbose_name_plural = "perfis dos estudantes"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(preferred_study_minutes__gte=5, preferred_study_minutes__lte=180),
                name="accounts_profile_study_minutes_range",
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
