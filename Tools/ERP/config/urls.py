from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.http import JsonResponse
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/", include("core.urls")),
    path("catalog/", include("catalog.urls")),
    path("health/", lambda request: JsonResponse({"status": "ok"}), name="health"),
    path("", RedirectView.as_view(pattern_name="catalog:release_list"), name="home"),
]
