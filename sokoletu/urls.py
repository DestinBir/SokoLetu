from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from . import views

handler404 = views.custom_404
handler500 = views.custom_500

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("catalog.urls")),
    path("__reload__/", include("django_browser_reload.urls")),
]

# In development, let Django serve media files (user uploads).
# Static files are always served by WhiteNoise middleware (even in DEBUG).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
