"""관리자 페이지(/admin/) 설정 — 레시피 · 상품 · 후기 · 주문을 여기서 추가 · 수정 · 삭제"""
from django.contrib import admin
from .models import Recipe, Product, Review, FridgePhoto, Order, OrderItem,RecommendationHistory
# 관리자 화면에서 저장된 추천 검색 기록을 확인할 수 있도록 등록합니다.
@admin.register(RecommendationHistory)
class RecommendationHistoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'photo', 'selected_ingredients', 'created_at']
    ordering = ['-id']

    @admin.display(description='선택한 재료')
    def selected_ingredients(self, obj):
        return ', '.join(obj.ingredients)




@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'minutes', 'kcal', 'level', 'views']
    list_filter = ['category', 'level']
    search_fields = ['name', 'ingredients']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'kind', 'price', 'unit', 'badge', 'sold']
    list_filter = ['kind']
    search_fields = ['name', 'ingredient']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['nickname', 'rating', 'household', 'recipe', 'product', 'created']
    list_filter = ['rating', 'household']


@admin.register(FridgePhoto)
class FridgePhotoAdmin(admin.ModelAdmin):
    list_display = ['id', 'detected', 'mode', 'created']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'phone', 'total', 'created']
    inlines = [OrderItemInline]
