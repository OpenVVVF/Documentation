from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.release_list, name="release_list"),
    path("releases/<str:key>/", views.release_detail, name="release_detail"),
    path("releases/<str:key>/publish/", views.publish_release, name="publish_release"),
    path("releases/<str:key>/guide/<str:doc_id>/", views.guide_detail, name="guide_detail"),
    path("releases/<str:key>/assets/<path:path>", views.release_asset, name="release_asset"),
]
