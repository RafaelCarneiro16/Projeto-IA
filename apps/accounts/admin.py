from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.admin import GroupAdmin
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import transaction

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

    def has_add_permission(self, request):
        return request.user.is_superuser and super().has_add_permission(request)

    def get_form(self, request, obj=None, **kwargs):
        base = super().get_form(request, obj, **kwargs)
        class ProtectedUserForm(base):
            def clean(self):
                data = super().clean()
                if obj and obj.is_active and obj.is_superuser and (not data.get('is_active', obj.is_active) or not data.get('is_superuser', obj.is_superuser)):
                    if not User.objects.filter(is_active=True, is_superuser=True).exclude(pk=obj.pk).exists():
                        raise ValidationError('O último superadministrador ativo precisa ser preservado.')
                return data
        return ProtectedUserForm

    def save_model(self, request, obj, form, change):
        from apps.assistant.models import AgentAudit
        super().save_model(request, obj, form, change)
        AgentAudit.objects.create(actor=request.user, action='users.native_admin.update', target=f'User:{obj.pk}')

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj and obj.is_active and obj.is_superuser and not User.objects.filter(is_superuser=True, is_active=True).exclude(pk=obj.pk).exists():
            return False
        return request.user.is_superuser and super().has_delete_permission(request, obj)

    @transaction.atomic
    def delete_queryset(self, request, queryset):
        from apps.assistant.models import AgentPolicy
        AgentPolicy.current(); AgentPolicy.objects.select_for_update().get(pk=1)
        if not User.objects.filter(is_active=True, is_superuser=True).exclude(pk__in=queryset.values('pk')).exists():
            raise ValidationError('O último superadministrador ativo precisa ser preservado.')
        super().delete_queryset(request, queryset)


class RestrictedGroupAdmin(GroupAdmin):
    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def save_model(self, request, obj, form, change):
        from apps.assistant.models import AgentAudit
        super().save_model(request, obj, form, change)
        AgentAudit.objects.create(actor=request.user, action='groups.native_admin.update', target=f'Group:{obj.pk}')


admin.site.unregister(Group)
admin.site.register(Group, RestrictedGroupAdmin)


admin.site.register(StudentProfile)
