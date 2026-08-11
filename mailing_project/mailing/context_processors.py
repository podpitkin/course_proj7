from django.contrib.auth.models import Group

MANAGER_GROUP = 'Менеджеры'


def manager_context(request):
    """Добавляет флаг is_manager в контекст шаблонов."""
    is_manager = False
    if request.user.is_authenticated:
        is_manager = (
            request.user.is_superuser
            or request.user.groups.filter(name=MANAGER_GROUP).exists()
        )
    return {'is_manager': is_manager}
