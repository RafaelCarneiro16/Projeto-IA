from django.urls import reverse
from .themes import theme_registry


def navigation(request):
    match = request.resolver_match
    section = match.namespace if match else "core"
    if section=='accounts' and match.url_name in ('routine_create','routine_edit','routine_delete'):
        section='calendar_app'
    items = [
        ("core", "Início", "home"),
        ("assistant", "Assistente IA", "sparkles"),
        ("calendar_app", "Minha Agenda", "calendar"),
        ("academics", "Meu Semestre", "book"),
        ("study_plans", "Planos de Estudo", "target"),
    ]
    title = next((label for namespace, label, icon in items if namespace == section), "ELEVA")
    if section == "accounts":
        title = {"profile": "Meu perfil", "settings": "Configurações", "password_change": "Alterar senha", "login": "Entrar", "signup": "Criar conta"}.get(match.url_name, "Minha conta")
        if match.url_name in {'profile_section', 'routine', 'routine_create', 'routine_edit', 'routine_assistant', 'routine_delete'}:
            title = 'Meu perfil'
    if section == "planner":
        title = {"style": "Meu ritmo de estudo"}.get(match.url_name, "Minha rotina")
    if section == "administration":
        title = "Administração"
    deadlines=[]
    if request.user.is_authenticated and section=='calendar_app':
        from apps.calendar_app.models import Event
        from django.utils import timezone
        deadlines=list(Event.objects.filter(user=request.user,category__in=['exam','assignment'],start__gte=timezone.now()).order_by('start')[:3])
    return {
        'agenda_deadlines':deadlines,
        "show_administration": request.user.is_authenticated and request.user.is_active and (request.user.is_superuser or (request.user.is_staff and request.user.has_perms(['assistant.view_interaction', 'assistant.view_llmcall']))),
        "navigation_items": [
            {"section": namespace, "label": label, "icon": icon, "url": reverse(f"{namespace}:index"), "active": namespace == section}
            for namespace, label, icon in items
        ],
        "current_page_title": title,
        "appearance_themes": theme_registry(),
    }
