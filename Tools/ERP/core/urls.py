from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("workspaces/<slug:slug>/", views.workspace_detail, name="workspace_detail"),
]
