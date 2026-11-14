from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import StudentProfile, User
from .forms import SignUpForm


@admin.register(User)
class StudyAgentUserAdmin(UserAdmin):
    add_form = SignUpForm
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": (
            "username", "first_name", "last_name", "email", "password1", "password2",
        )}),
    )


admin.site.register(StudentProfile)
