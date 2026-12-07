from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("", include("home.urls")),
    path("recommend/", include("recipes.urls")),
    path("pantry/", include("pantry.urls")),
    path("shop/", include("shop.urls")),
    path("reviews/", include("reviews.urls")),
    path("account/", include("accounts.urls")),
    path("admin/", admin.site.urls),
]
