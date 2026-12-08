from django.contrib import admin
from .models import Cart, OrderItem, Orders, Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "category", "serving_type", "recipe", "price", "stock", "is_vegan", "status")
    list_filter = ("category", "serving_type", "status", "is_vegan")
    list_editable = ("price", "stock", "status")
    search_fields = ("name",)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Orders)
class OrdersAdmin(admin.ModelAdmin):
    list_display = ("id", "member", "total_price", "status", "ordered_at")
    list_filter = ("status",)
    list_editable = ("status",)
    inlines = [OrderItemInline]


admin.site.register(Cart)
