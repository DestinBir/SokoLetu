from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path

from . import views

handler404 = views.custom_404
handler500 = views.custom_500

urlpatterns = [
    path(".well-known/assetlinks.json", lambda r: JsonResponse([], safe=False)),
    path("admin/", admin.site.urls),
    path("", include("catalog.urls")),
    path("__reload__/", include("django_browser_reload.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
