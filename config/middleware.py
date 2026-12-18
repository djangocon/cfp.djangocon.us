from django.conf import settings
from django_scopes import scopes_disabled


class AdminScopesDisabledMiddleware:
    """Turn off django-scopes for Django admin requests.

    pretalx scopes most querysets to one event and raises ScopeError on any
    unscoped query. The Django admin works across every event, so its
    requests run with scopes disabled. Access is still limited to staff by the
    admin itself.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith(f"/{settings.ADMIN_URL}"):
            with scopes_disabled():
                return self.get_response(request)
        return self.get_response(request)
