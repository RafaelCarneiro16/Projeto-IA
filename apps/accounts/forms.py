from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from .models import User, StudentProfile


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(label="Nome", max_length=150)
    email = forms.EmailField(label="E-mail")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("first_name", "last_name", "username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Não foi possível usar este e-mail. Confira os dados ou entre na sua conta.")
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Não foi possível usar este e-mail.")
        return email


class PreferencesForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ("education_level", "study_goal", "preferred_study_minutes", "theme")
        widgets = {"study_goal": forms.Textarea(attrs={"rows": 3})}


class StudyRoutineForm(forms.ModelForm):
    """Preferências de estudo usadas pelo planejador e consentimento opcional."""

    class Meta:
        model = StudentProfile
        fields = (
            "preferred_study_minutes", "max_daily_study_minutes", "weekly_goal_hours",
            "peak_shift", "data_consent",
        )

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.onboarding_completed = True
        if profile.data_consent and profile.data_consent_at is None:
            profile.data_consent_at = timezone.now()
        elif not profile.data_consent:
            profile.data_consent_at = None
        if commit:
            profile.save()
        return profile
