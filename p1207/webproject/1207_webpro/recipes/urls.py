from django.urls import path
from . import views

app_name = "recipes"
urlpatterns = [
    path("", views.recommend, name="recommend"),
    path("clear/", views.clear, name="clear"),
    path("recipes/", views.index, name="index"),
    path("recipes/new/", views.create, name="create"),
    path("recipes/<int:pk>/", views.detail, name="detail"),
    path("recipes/<int:pk>/bookmark/", views.bookmark, name="bookmark"),
]
