from django.contrib import admin
from django.urls import path
from django.views.generic import TemplateView

from .views import availability, call_types, health

urlpatterns = [
    path("", TemplateView.as_view(template_name="index.html"), name="home"),
    path("api/call-types", call_types, name="call-types"),
    path("api/availability/<str:call_type_id>", availability, name="availability"),
    path("api/health", health, name="health"),
    path("admin/", admin.site.urls),
]
