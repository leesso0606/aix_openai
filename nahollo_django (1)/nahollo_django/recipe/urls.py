from django.urls import path
from . import views

app_name = "recipe"
urlpatterns = [
    path("recommend/", views.recommend_view, name="recommend"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/missing/", views.add_missing, name="add_missing"),
    path("<int:pk>/wish/", views.wish_toggle, name="wish"),
    path("<int:pk>/plan/", views.to_plan, name="to_plan"),
    path("guide/", views.guide, name="guide"),
    path("photo/", views.photo, name="photo"),
    path("photo/<int:pk>/", views.photo_result, name="photo_result"),
    path("photo/fridge/", views.photo_to_fridge, name="photo_to_fridge"),
]
