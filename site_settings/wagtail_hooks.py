"""Admin views for the site settings app."""

from django.contrib.auth import get_user_model
from wagtail.permission_policies.base import ModelPermissionPolicy
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet

from site_settings.models import CSSFix


class SuperuserOnlyPermissionPolicy(ModelPermissionPolicy):
    """
    Only superusers, whatever their groups' permissions: a CSS fix applies
    to every page it matches as soon as it's saved.
    """

    def user_has_permission(self, user, action):
        return user.is_active and user.is_superuser

    def user_has_any_permission(self, user, actions):
        return user.is_active and user.is_superuser

    def users_with_any_permission(self, actions):
        return get_user_model().objects.filter(is_active=True, is_superuser=True)

    def users_with_permission(self, action):
        return self.users_with_any_permission([action])


class CSSFixViewSet(SnippetViewSet):
    """CSS fixes, under Settings, for superusers only (review round 4 of #1109)."""

    model = CSSFix
    icon = "code"
    menu_label = "CSS fixes"
    add_to_settings_menu = True
    list_display = ["name", "scope", "enabled", "updated"]
    list_filter = ["enabled", "scope"]

    @property
    def permission_policy(self):
        return SuperuserOnlyPermissionPolicy(self.model)


register_snippet(CSSFixViewSet)
