from django.urls import path
from . import views

app_name = "board"
urlpatterns = [
    path("community/", views.community, name="community"),
    path("review/<int:pk>/delete/", views.review_delete, name="review_delete"),
    path("support/", views.support, name="support"),
]
