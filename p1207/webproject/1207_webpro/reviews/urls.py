from django.urls import path
from . import views

app_name = "reviews"
urlpatterns = [
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/photo/", views.photo, name="photo"),
    path("new/<int:recipe_id>/", views.create, name="create"),
]
