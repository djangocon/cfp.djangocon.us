"""Register pretalx's models with the Django admin.

pretalx doesn't use django.contrib.admin (its own staff UI lives at
/orga/admin/), so nothing is registered by default. This registers every
pretalx model with a plain ModelAdmin, plus a User admin that never shows the
password hash.

Access is superuser-only: pretalx's ``User.has_perm()`` requires an object
argument, so Django's per-model permission checks can't be used.
"""

from django.apps import apps
from django.contrib import admin
from django.contrib.auth import get_user_model

User = get_user_model()


class SuperuserModelAdmin(admin.ModelAdmin):
    def _is_superuser(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_module_permission(self, request):
        return self._is_superuser(request)

    def has_view_permission(self, request, obj=None):
        return self._is_superuser(request)

    def has_add_permission(self, request):
        return self._is_superuser(request)

    def has_change_permission(self, request, obj=None):
        return self._is_superuser(request)

    def has_delete_permission(self, request, obj=None):
        return self._is_superuser(request)


@admin.register(User)
class UserAdmin(SuperuserModelAdmin):
    list_display = ("email", "name", "is_active", "is_administrator", "is_staff", "is_superuser", "last_login")
    list_filter = ("is_active", "is_administrator", "is_staff", "is_superuser")
    search_fields = ("email", "name", "code")
    exclude = ("password",)
    readonly_fields = ("last_login",)
    filter_horizontal = ("groups", "user_permissions")


for model in apps.get_models():
    if model._meta.app_label in {
        "agenda",
        "api",
        "cfp",
        "common",
        "event",
        "mail",
        "orga",
        "person",
        "schedule",
        "submission",
    } and not admin.site.is_registered(model):
        admin.site.register(model, SuperuserModelAdmin)

# Admins other apps registered (django.contrib.auth's Group, DRF's Token) use
# the default per-model permission checks, which pretalx's User can't answer.
# Rebuild each on top of SuperuserModelAdmin, keeping its own options.
for model, model_admin in list(admin.site._registry.items()):
    if not isinstance(model_admin, SuperuserModelAdmin):
        admin.site.unregister(model)
        admin.site.register(model, type(type(model_admin).__name__, (SuperuserModelAdmin, type(model_admin)), {}))
