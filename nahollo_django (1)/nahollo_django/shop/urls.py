from django.urls import path
from . import views

app_name = "shop"
urlpatterns = [
    path("", views.product_list, name="list"),
    path("kit/<int:pk>/", views.kit_detail, name="kit"),
    path("cart/", views.cart, name="cart"),
    path("cart/add/", views.cart_add, name="cart_add"),
    path("cart/add-many/", views.cart_add_many, name="cart_add_many"),
    path("cart/<int:pk>/", views.cart_update, name="cart_update"),
    path("cart/clear/", views.cart_clear, name="cart_clear"),
    path("order/", views.order, name="order"),
]
