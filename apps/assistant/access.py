"""Django permissions are the only source of administrative authority."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from .models import AgentAudit, AgentPolicy

ADMIN_GROUP = 'ELEVA — Administradores'


def can_administer(user):
    return user.is_authenticated and user.is_active and (user.is_superuser or (
        user.is_staff and user.has_perms(['assistant.view_interaction', 'assistant.view_llmcall'])))


def administrative(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not can_administer(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped


def require_superuser(user):
    if not user.is_active or not user.is_superuser:
        raise PermissionDenied


def administrator_group():
    group, _ = Group.objects.get_or_create(name=ADMIN_GROUP)
    allowed = ['view_interaction', 'view_llmcall', 'view_agentpolicy', 'view_agentaudit',
               'view_componentrun', 'view_userquota', 'change_userquota', 'manage_eleva_users', 'change_document',
               'view_scientificarticle', 'add_scientificarticle', 'change_scientificarticle',
               'view_scientificevidence', 'change_scientificevidence', 'view_planningrule',
               'add_planningrule', 'change_planningrule', 'view_rulerevision',
               'view_modelprice', 'view_creditpurchase', 'view_budgetalert']
    group.permissions.set(Permission.objects.filter(content_type__app_label='assistant', codename__in=allowed))
    return group


@transaction.atomic
def set_access(actor, target, *, role=None, active=None):
    from django.contrib.auth import get_user_model
    AgentPolicy.current()
    AgentPolicy.objects.select_for_update().get(pk=1)
    # Refresh both actors under the same mutex, including their permissions.
    users = get_user_model().objects
    actor = users.get(pk=actor.pk)
    target = users.select_for_update().get(pk=target.pk)
    if not can_administer(actor):
        raise PermissionDenied
    if role is not None:
        require_superuser(actor)
        if role not in ('user', 'admin', 'superuser'):
            raise ValidationError('Nível de acesso inválido.')
    elif not actor.has_perm('assistant.manage_eleva_users'):
        raise PermissionDenied
    if not actor.is_superuser and (target.is_staff or target.is_superuser or target.groups.filter(name=ADMIN_GROUP).exists()):
        raise PermissionDenied
    new_super = target.is_superuser if role is None else role == 'superuser'
    new_active = target.is_active if active is None else active
    if target.is_active and target.is_superuser and (not new_active or not new_super):
        if not users.filter(is_superuser=True, is_active=True).exclude(pk=target.pk).exists():
            raise ValidationError('O último superadministrador ativo precisa ser preservado.')
    if role is not None:
        group = administrator_group()
        target.is_superuser = new_super
        target.is_staff = role != 'user'
        target.groups.remove(group)
        if role == 'admin':
            target.groups.add(group)
        if role == 'user':
            # Revocation must include custom groups and direct grants.
            target.groups.remove(*target.groups.filter(permissions__content_type__app_label__in=['assistant', 'auth', 'accounts']).distinct())
            target.user_permissions.remove(*target.user_permissions.filter(content_type__app_label__in=['assistant', 'auth', 'accounts']))
    target.is_active = new_active
    target.save(update_fields=['is_staff', 'is_superuser', 'is_active'])
    AgentAudit.objects.create(actor=actor, action=f'users.access.{role or "activation"}.{int(new_active)}', target=f'User:{target.pk}')
    return target
