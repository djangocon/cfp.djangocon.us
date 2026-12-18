from django.conf import settings
from django.http import HttpResponse
from django.views.static import serve
from django.views.generic.base import View

from config import __version__


class VersionView(View):
    """Plain-text version at /version.txt, which the workspace's `just check-versions` reads."""

    def get(self, request):
        return HttpResponse(__version__, content_type="text/plain")


def serve_media(request, path):
    """Serve an upload from MEDIA_ROOT (read per request, so tests can move it)."""
    return serve(request, path, document_root=settings.MEDIA_ROOT)
