from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from recipe import views as recipe_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", recipe_views.index, name="index"),
    path("recipe/", include("recipe.urls")),
    path("member/", include("member.urls")),
    path("shop/", include("shop.urls")),
    path("planner/", include("planner.urls")),
    path("board/", include("board.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
