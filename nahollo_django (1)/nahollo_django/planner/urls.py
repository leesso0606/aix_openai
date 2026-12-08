from django.urls import path
from . import views

app_name = "planner"
urlpatterns = [
    path("", views.planner, name="planner"),
    path("save/", views.save_plan, name="save"),
    path("set/", views.set_plan, name="set"),
    path("<int:pk>/remove/", views.remove_plan, name="remove"),
]
