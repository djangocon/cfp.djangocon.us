from django.conf import settings
from django.contrib import admin
from django.urls import path, re_path

from config.views import VersionView, serve_media
from pretalx.urls import handler400, handler403, handler404, handler500  # noqa: F401
from pretalx.urls import urlpatterns as pretalx_urlpatterns

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("version.txt", VersionView.as_view()),
]

# pretalx expects a front-end web server (nginx) to serve uploads from
# MEDIA_ROOT and only serves them itself under DEBUG. On Coolify there is no
# nginx in front of the app, so Django serves them. Traffic on a CfP site is
# small; put a CDN or object storage in front if that ever changes.
if not settings.DEBUG:
    urlpatterns += [
        re_path(
            rf"^{settings.MEDIA_URL.lstrip('/')}(?P<path>.*)$",
            serve_media,
        ),
    ]

urlpatterns += pretalx_urlpatterns
